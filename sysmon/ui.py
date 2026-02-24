"""Terminal UI module using Rich library."""

import sys
import logging
from datetime import timedelta
from enum import Enum
from typing import List, Optional, Dict
from rich.console import Console
from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.progress import BarColumn, Progress, TextColumn

from .models import (
    SystemSnapshot,
    ProcessInfo,
    Alert,
    Config,
    SortField,
    AlertType,
    Severity,
)

logger = logging.getLogger(__name__)


class ViewMode(Enum):
    """Available view modes for the UI."""
    RESOURCE_OVERVIEW = "resource"
    PROCESS_LIST = "process"
    HISTORY = "history"


class UserAction(Enum):
    """User actions that can be triggered by keyboard input."""
    QUIT = "quit"
    TOGGLE_VIEW = "toggle_view"
    CYCLE_SORT = "cycle_sort"
    FILTER = "filter"
    HELP = "help"
    NONE = "none"


class TerminalUI:
    """Terminal user interface using Rich library for real-time display."""
    
    def __init__(self, config: Config):
        """
        Initialize the TerminalUI.
        
        Args:
            config: Application configuration
        """
        self.config = config
        self.console = Console()
        self.current_view = ViewMode.RESOURCE_OVERVIEW
        self.current_sort = config.default_sort
        self._live: Optional[Live] = None
        self._layout: Optional[Layout] = None
        
        # Sort cycle order
        self._sort_cycle = [SortField.CPU, SortField.MEMORY, SortField.PID, SortField.NAME]
        
        # Error message tracking
        self._error_message: Optional[str] = None
        self._error_timestamp: Optional[float] = None
    
    def start(self) -> None:
        """Start the live display context."""
        try:
            self._layout = Layout()
            self._live = Live(
                self._layout,
                console=self.console,
                refresh_per_second=4,
                screen=True
            )
            self._live.start()
        except Exception as e:
            logger.error(f"Error starting UI: {e}", exc_info=True)
            self.show_error("Failed to start terminal UI. Check terminal compatibility.")
            raise
    
    def stop(self) -> None:
        """Stop the live display context and clean up."""
        try:
            if self._live:
                self._live.stop()
                self._live = None
            self._layout = None
        except Exception as e:
            logger.error(f"Error stopping UI: {e}", exc_info=True)
    
    def show_error(self, message: str) -> None:
        """
        Display an error message to the user.
        
        Args:
            message: Error message to display
        
        Requirements: 5.5, 7.4, 7.5
        """
        import time
        self._error_message = message
        self._error_timestamp = time.time()
        logger.error(f"UI Error displayed: {message}")
        
        # If UI is not running, print to console
        if not self._live:
            self.console.print(f"[bold red]Error:[/bold red] {message}", style="red")
    
    def show_permission_error(self, operation: str) -> None:
        """
        Display a permission error message.
        
        Args:
            operation: The operation that failed due to permissions
        
        Requirements: 7.5
        """
        message = f"Permission denied: {operation}. Try running with elevated privileges."
        self.show_error(message)
    
    def show_config_error(self, details: str) -> None:
        """
        Display a configuration error message.
        
        Args:
            details: Details about the configuration error
        
        Requirements: 5.5
        """
        message = f"Configuration error: {details}. Using default values."
        self.show_error(message)
    
    def show_process_error(self, pid: int, error_type: str) -> None:
        """
        Display a process-related error message.
        
        Args:
            pid: Process ID that caused the error
            error_type: Type of error (e.g., "not found", "access denied")
        
        Requirements: 7.4
        """
        message = f"Process {pid} error: {error_type}"
        self.show_error(message)
    
    def _get_error_panel(self) -> Optional[Panel]:
        """
        Get an error panel if there's an active error message.
        
        Returns:
            Panel with error message, or None if no error or error expired
        """
        import time
        
        if not self._error_message or not self._error_timestamp:
            return None
        
        # Clear error after 10 seconds
        if time.time() - self._error_timestamp > 10:
            self._error_message = None
            self._error_timestamp = None
            return None
        
        error_text = Text(self._error_message, style="bold red")
        return Panel(error_text, title="[bold red]Error[/bold red]", border_style="red")


    
    def render_resource_view(
        self, 
        snapshot: SystemSnapshot, 
        alerts: List[Alert]
    ) -> None:
        """
        Render the resource overview display.
        
        Args:
            snapshot: Current system snapshot
            alerts: List of active alerts
        """
        if not self._layout:
            return
        
        try:
            # Create main layout
            layout = Layout()
            
            # Check if there's an error to display
            error_panel = self._get_error_panel()
            if error_panel:
                layout.split_column(
                    Layout(name="error", size=5),
                    Layout(name="header", size=3),
                    Layout(name="body"),
                    Layout(name="footer", size=3)
                )
                layout["error"].update(error_panel)
            else:
                layout.split_column(
                    Layout(name="header", size=3),
                    Layout(name="body"),
                    Layout(name="footer", size=3)
                )
            
            # Header
            header_text = Text("System Resource Monitor", style="bold cyan", justify="center")
            layout["header"].update(Panel(header_text, style="cyan"))
            
            # Body - split into sections
            body_layout = Layout()
            sections = []
            
            if 'cpu' in self.config.visible_metrics:
                sections.append(Layout(name="cpu"))
            if 'memory' in self.config.visible_metrics:
                sections.append(Layout(name="memory"))
            if 'disk' in self.config.visible_metrics:
                sections.append(Layout(name="disk"))
            if 'network' in self.config.visible_metrics:
                sections.append(Layout(name="network"))
            
            if sections:
                body_layout.split_column(*sections)
            
            # CPU Section
            if 'cpu' in self.config.visible_metrics:
                cpu_panel = self._create_cpu_panel(snapshot, alerts)
                body_layout["cpu"].update(cpu_panel)
            
            # Memory Section
            if 'memory' in self.config.visible_metrics:
                memory_panel = self._create_memory_panel(snapshot, alerts)
                body_layout["memory"].update(memory_panel)
            
            # Disk Section
            if 'disk' in self.config.visible_metrics:
                disk_panel = self._create_disk_panel(snapshot)
                body_layout["disk"].update(disk_panel)
            
            # Network Section
            if 'network' in self.config.visible_metrics:
                network_panel = self._create_network_panel(snapshot)
                body_layout["network"].update(network_panel)
            
            layout["body"].update(body_layout)
            
            # Footer with alerts
            footer_content = self._create_alert_footer(alerts)
            layout["footer"].update(Panel(footer_content, style="yellow" if alerts else "green"))
            
            self._layout.update(layout)
        
        except Exception as e:
            logger.error(f"Error rendering resource view: {e}", exc_info=True)
            self.show_error("Error rendering display")
    
    def _create_cpu_panel(self, snapshot: SystemSnapshot, alerts: List[Alert]) -> Panel:
        """Create CPU usage panel with progress bar."""
        cpu_usage = snapshot.cpu_usage
        
        # Check if there's a CPU alert
        has_alert = any(a.alert_type == AlertType.CPU for a in alerts)
        style = "red" if has_alert else ("yellow" if cpu_usage > 70 else "green")
        
        # Create progress bar
        progress = Progress(
            TextColumn("[bold]{task.description}"),
            BarColumn(bar_width=40),
            TextColumn("[bold]{task.percentage:>3.1f}%"),
        )
        progress.add_task("CPU Usage", completed=cpu_usage, total=100)
        
        alert_indicator = " ⚠️ ALERT" if has_alert else ""
        return Panel(
            progress,
            title=f"[bold]CPU{alert_indicator}[/bold]",
            border_style=style
        )
    
    def _create_memory_panel(self, snapshot: SystemSnapshot, alerts: List[Alert]) -> Panel:
        """Create memory usage panel with progress bar."""
        memory = snapshot.memory_info
        
        # Check if there's a memory alert
        has_alert = any(a.alert_type == AlertType.MEMORY for a in alerts)
        style = "red" if has_alert else ("yellow" if memory.percent > 70 else "green")
        
        # Create progress bar
        progress = Progress(
            TextColumn("[bold]{task.description}"),
            BarColumn(bar_width=40),
            TextColumn("[bold]{task.percentage:>3.1f}%"),
        )
        progress.add_task(
            f"Memory ({self._format_bytes(memory.used)} / {self._format_bytes(memory.total)})",
            completed=memory.percent,
            total=100
        )
        
        alert_indicator = " ⚠️ ALERT" if has_alert else ""
        return Panel(
            progress,
            title=f"[bold]Memory{alert_indicator}[/bold]",
            border_style=style
        )
    
    def _create_disk_panel(self, snapshot: SystemSnapshot) -> Panel:
        """Create disk usage panel."""
        table = Table(show_header=True, header_style="bold magenta", box=None)
        table.add_column("Device", style="cyan")
        table.add_column("Mount", style="cyan")
        table.add_column("Used", justify="right")
        table.add_column("Total", justify="right")
        table.add_column("Usage", justify="right")
        
        for disk in snapshot.disk_usage:
            usage_style = "red" if disk.percent > 90 else ("yellow" if disk.percent > 70 else "green")
            table.add_row(
                disk.device,
                disk.mountpoint,
                self._format_bytes(disk.used),
                self._format_bytes(disk.total),
                f"[{usage_style}]{disk.percent:.1f}%[/{usage_style}]"
            )
        
        return Panel(table, title="[bold]Disk Usage[/bold]", border_style="blue")
    
    def _create_network_panel(self, snapshot: SystemSnapshot) -> Panel:
        """Create network statistics panel."""
        net = snapshot.network_stats
        
        content = Text()
        content.append("Upload Rate:   ", style="bold")
        content.append(f"{self._format_bytes(net.upload_rate)}/s\n", style="green")
        content.append("Download Rate: ", style="bold")
        content.append(f"{self._format_bytes(net.download_rate)}/s\n", style="cyan")
        content.append("Total Sent:    ", style="bold")
        content.append(f"{self._format_bytes(net.bytes_sent)}\n", style="dim")
        content.append("Total Received:", style="bold")
        content.append(f"{self._format_bytes(net.bytes_recv)}", style="dim")
        
        return Panel(content, title="[bold]Network[/bold]", border_style="blue")
    
    def _create_alert_footer(self, alerts: List[Alert]) -> Text:
        """Create footer with alert information."""
        if not alerts:
            return Text("No active alerts | Press 'h' for help | 'q' to quit", style="green")
        
        footer = Text()
        footer.append(f"{len(alerts)} Active Alert(s): ", style="bold yellow")
        
        # Show first 2 alerts
        for i, alert in enumerate(alerts[:2]):
            if i > 0:
                footer.append(" | ", style="dim")
            footer.append(alert.message, style="yellow")
        
        if len(alerts) > 2:
            footer.append(f" ... and {len(alerts) - 2} more", style="dim")
        
        return footer
    
    def _format_bytes(self, bytes_value: float) -> str:
        """Format bytes into human-readable string."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.1f} PB"

    
    def render_process_view(
        self, 
        processes: List[ProcessInfo],
        alerts: List[Alert]
    ) -> None:
        """
        Render the process list display.
        
        Args:
            processes: List of processes to display
            alerts: List of active alerts for highlighting
        """
        if not self._layout:
            return
        
        try:
            # Create main layout
            layout = Layout()
            
            # Check if there's an error to display
            error_panel = self._get_error_panel()
            if error_panel:
                layout.split_column(
                    Layout(name="error", size=5),
                    Layout(name="header", size=3),
                    Layout(name="body"),
                    Layout(name="footer", size=3)
                )
                layout["error"].update(error_panel)
            else:
                layout.split_column(
                    Layout(name="header", size=3),
                    Layout(name="body"),
                    Layout(name="footer", size=3)
                )
            
            # Header
            sort_name = self.current_sort.value.upper()
            header_text = Text(
                f"Process List (Sorted by {sort_name})",
                style="bold cyan",
                justify="center"
            )
            layout["header"].update(Panel(header_text, style="cyan"))
            
            # Body - process table
            table = Table(show_header=True, header_style="bold magenta", box=None)
            table.add_column("PID", justify="right", style="cyan")
            table.add_column("Name", style="white")
            table.add_column("PPID", justify="right", style="dim")
            table.add_column("CPU %", justify="right")
            table.add_column("Memory", justify="right")
            table.add_column("Status", style="dim")
            
            # Get process alert PIDs
            alert_pids = set()
            for alert in alerts:
                if alert.alert_type == AlertType.PROCESS:
                    # Extract PID from message
                    import re
                    match = re.search(r'PID (\d+)', alert.message)
                    if match:
                        alert_pids.add(int(match.group(1)))
            
            # Add process rows (limit to top 50 for display)
            for process in processes[:50]:
                # Determine if this process has an alert
                has_alert = process.pid in alert_pids
                
                # Determine CPU threshold highlighting
                cpu_style = "red bold" if has_alert or process.cpu_percent >= self.config.alert_thresholds.process_cpu_percent else "green"
                
                # Determine memory threshold highlighting
                memory_mb = process.memory_bytes / (1024 * 1024)
                memory_style = "red bold" if has_alert or memory_mb >= self.config.alert_thresholds.process_memory_mb else "blue"
                
                # Row style
                row_style = "on red" if has_alert else None
                
                table.add_row(
                    str(process.pid),
                    process.name[:40],  # Truncate long names
                    str(process.parent_pid),
                    f"[{cpu_style}]{process.cpu_percent:.1f}[/{cpu_style}]",
                    f"[{memory_style}]{self._format_bytes(process.memory_bytes)}[/{memory_style}]",
                    process.status,
                    style=row_style
                )
            
            if len(processes) > 50:
                table.caption = f"Showing 50 of {len(processes)} processes"
            
            layout["body"].update(Panel(table, border_style="blue"))
            
            # Footer
            footer_text = Text(
                f"Press 's' to cycle sort | 'f' to filter | 'v' to toggle view | 'h' for help | 'q' to quit",
                style="green"
            )
            layout["footer"].update(Panel(footer_text, style="green"))
            
            self._layout.update(layout)
        
        except Exception as e:
            logger.error(f"Error rendering process view: {e}", exc_info=True)
            self.show_error("Error rendering process list")
    
    def render_history_view(
        self, 
        history: List[SystemSnapshot],
        duration: timedelta
    ) -> None:
        """
        Render the history view with time-series data.
        
        Args:
            history: List of historical snapshots
            duration: Time window being displayed
        """
        if not self._layout:
            return
        
        try:
            # Create main layout
            layout = Layout()
            
            # Check if there's an error to display
            error_panel = self._get_error_panel()
            if error_panel:
                layout.split_column(
                    Layout(name="error", size=5),
                    Layout(name="header", size=3),
                    Layout(name="body"),
                    Layout(name="footer", size=3)
                )
                layout["error"].update(error_panel)
            else:
                layout.split_column(
                    Layout(name="header", size=3),
                    Layout(name="body"),
                    Layout(name="footer", size=3)
                )
            
            # Header
            header_text = Text(
                f"Resource History (Last {duration.total_seconds() / 60:.0f} minutes)",
                style="bold cyan",
                justify="center"
            )
            layout["header"].update(Panel(header_text, style="cyan"))
            
            # Body - history table
            table = Table(show_header=True, header_style="bold magenta", box=None)
            table.add_column("Time", style="cyan")
            table.add_column("CPU %", justify="right")
            table.add_column("Memory %", justify="right")
            table.add_column("Network ↑", justify="right")
            table.add_column("Network ↓", justify="right")
            
            # Show last 20 snapshots
            for snapshot in history[-20:]:
                time_str = snapshot.timestamp.strftime("%H:%M:%S")
                
                cpu_style = "red" if snapshot.cpu_usage > 80 else ("yellow" if snapshot.cpu_usage > 60 else "green")
                mem_style = "red" if snapshot.memory_info.percent > 80 else ("yellow" if snapshot.memory_info.percent > 60 else "green")
                
                table.add_row(
                    time_str,
                    f"[{cpu_style}]{snapshot.cpu_usage:.1f}[/{cpu_style}]",
                    f"[{mem_style}]{snapshot.memory_info.percent:.1f}[/{mem_style}]",
                    self._format_bytes(snapshot.network_stats.upload_rate) + "/s",
                    self._format_bytes(snapshot.network_stats.download_rate) + "/s"
                )
            
            if len(history) > 20:
                table.caption = f"Showing last 20 of {len(history)} snapshots"
            
            layout["body"].update(Panel(table, border_style="blue"))
            
            # Footer
            footer_text = Text(
                "Press 'v' to toggle view | 'h' for help | 'q' to quit",
                style="green"
            )
            layout["footer"].update(Panel(footer_text, style="green"))
            
            self._layout.update(layout)
        
        except Exception as e:
            logger.error(f"Error rendering history view: {e}", exc_info=True)
            self.show_error("Error rendering history")
    
    def handle_input(self) -> UserAction:
        """
        Handle keyboard input (non-blocking).
        
        Returns:
            UserAction representing the user's command
        """
        # Note: This is a simplified implementation
        # In a real implementation, we'd use a non-blocking input method
        # For now, this returns NONE and actual input handling would be
        # done by the controller using a separate thread or async approach
        return UserAction.NONE
    
    def show_help(self) -> None:
        """Display help menu with keyboard shortcuts."""
        if not self._layout:
            return
        
        help_table = Table(show_header=True, header_style="bold cyan", box=None)
        help_table.add_column("Key", style="bold yellow", justify="center")
        help_table.add_column("Action", style="white")
        
        shortcuts = [
            ("q", "Quit the application"),
            ("h", "Show this help menu"),
            ("v", "Toggle between views (Resource/Process/History)"),
            ("s", "Cycle sort order (CPU/Memory/PID/Name)"),
            ("f", "Apply process filters"),
            ("c", "Clear filters"),
            ("e", "Export history to CSV"),
        ]
        
        for key, action in shortcuts:
            help_table.add_row(key, action)
        
        help_panel = Panel(
            help_table,
            title="[bold cyan]Keyboard Shortcuts[/bold cyan]",
            border_style="cyan"
        )
        
        # Display help in a temporary layout
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=3)
        )
        
        layout["header"].update(Panel(
            Text("System Resource Monitor - Help", style="bold cyan", justify="center"),
            style="cyan"
        ))
        layout["body"].update(help_panel)
        layout["footer"].update(Panel(
            Text("Press any key to return...", style="green", justify="center"),
            style="green"
        ))
        
        self._layout.update(layout)
    
    def cycle_sort(self) -> SortField:
        """
        Cycle to the next sort field.
        
        Returns:
            The new sort field
        """
        current_index = self._sort_cycle.index(self.current_sort)
        next_index = (current_index + 1) % len(self._sort_cycle)
        self.current_sort = self._sort_cycle[next_index]
        return self.current_sort
    
    def toggle_view(self) -> ViewMode:
        """
        Toggle to the next view mode.
        
        Returns:
            The new view mode
        """
        views = [ViewMode.RESOURCE_OVERVIEW, ViewMode.PROCESS_LIST, ViewMode.HISTORY]
        current_index = views.index(self.current_view)
        next_index = (current_index + 1) % len(views)
        self.current_view = views[next_index]
        return self.current_view
