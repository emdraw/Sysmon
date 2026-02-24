#!/usr/bin/env python3
"""
Demo script to show System Resource Monitor features
"""

import time
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.layout import Layout
from rich import box

console = Console()

def show_demo():
    """Show a demo of what the System Resource Monitor displays"""
    
    console.clear()
    console.print("\n[bold cyan]System Resource Monitor (sysmon) - Demo[/bold cyan]\n")
    
    # Show installation
    console.print("[bold green]Installation:[/bold green]")
    console.print("  pip install -e .")
    console.print()
    
    # Show basic usage
    console.print("[bold green]Basic Usage:[/bold green]")
    console.print("  sysmon                    # Start with default settings")
    console.print("  sysmon --refresh 0.5      # Fast refresh (0.5 seconds)")
    console.print("  sysmon --filter-cpu 50    # Show only processes using >50% CPU")
    console.print("  sysmon --help             # Show all options")
    console.print()
    
    # Show keyboard shortcuts
    console.print("[bold green]Keyboard Shortcuts:[/bold green]")
    shortcuts_table = Table(show_header=True, header_style="bold magenta", box=box.ROUNDED)
    shortcuts_table.add_column("Key", style="cyan", width=10)
    shortcuts_table.add_column("Action", style="white")
    
    shortcuts_table.add_row("h or ?", "Show help menu")
    shortcuts_table.add_row("q", "Quit application")
    shortcuts_table.add_row("v", "Toggle views (resource/process)")
    shortcuts_table.add_row("s", "Cycle sort options")
    shortcuts_table.add_row("f", "Set process filter")
    shortcuts_table.add_row("c", "Clear filters")
    shortcuts_table.add_row("t", "Terminate process")
    shortcuts_table.add_row("e", "Export history to CSV")
    
    console.print(shortcuts_table)
    console.print()
    
    # Show example display
    console.print("[bold green]Example Display:[/bold green]")
    
    # Create a mock resource overview
    resource_panel = Panel(
        "[cyan]CPU Usage:[/cyan] 45.2% ████████████░░░░░░░░░░░░\n"
        "[cyan]Memory:[/cyan] 8.2 GB / 16.0 GB (51.3%) ████████████░░░░░░░░░░░░\n"
        "[cyan]Disk:[/cyan] 450 GB / 1000 GB (45.0%)\n"
        "[cyan]Network:[/cyan] ↓ 2.5 MB/s  ↑ 0.8 MB/s",
        title="[bold]System Resources[/bold]",
        border_style="green"
    )
    console.print(resource_panel)
    console.print()
    
    # Create a mock process table
    process_table = Table(show_header=True, header_style="bold magenta", box=box.ROUNDED)
    process_table.add_column("PID", style="cyan", width=8)
    process_table.add_column("Name", style="white", width=20)
    process_table.add_column("CPU %", style="yellow", width=8)
    process_table.add_column("Memory", style="green", width=10)
    
    process_table.add_row("1234", "chrome.exe", "25.3", "1.2 GB")
    process_table.add_row("5678", "python.exe", "15.7", "450 MB")
    process_table.add_row("9012", "code.exe", "8.2", "890 MB")
    process_table.add_row("3456", "firefox.exe", "5.1", "780 MB")
    process_table.add_row("7890", "node.exe", "3.4", "320 MB")
    
    process_panel = Panel(
        process_table,
        title="[bold]Top Processes (sorted by CPU)[/bold]",
        border_style="blue"
    )
    console.print(process_panel)
    console.print()
    
    # Show alerts example
    console.print("[bold yellow]⚠ Alerts:[/bold yellow]")
    console.print("  • CPU usage above threshold (45.2% > 40%)")
    console.print("  • Process 'chrome.exe' using high CPU (25.3%)")
    console.print()
    
    # Show command examples
    console.print("[bold green]Try These Commands:[/bold green]")
    console.print("  [cyan]sysmon[/cyan]                              # Basic monitoring")
    console.print("  [cyan]sysmon --refresh 0.5 --cpu-alert 90[/cyan] # Fast refresh with high alert threshold")
    console.print("  [cyan]sysmon --filter-name python[/cyan]         # Monitor only Python processes")
    console.print("  [cyan]sysmon --metrics cpu memory[/cyan]         # Show only CPU and memory")
    console.print()
    
    console.print("[bold green]Configuration File:[/bold green]")
    console.print("  Windows: %APPDATA%\\sysmon\\config.json")
    console.print("  Linux/Mac: ~/.config/sysmon/config.json")
    console.print()
    
    console.print("[dim]Note: The actual interface updates in real-time with live system data![/dim]")
    console.print()

if __name__ == "__main__":
    show_demo()
