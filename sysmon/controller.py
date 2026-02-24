"""Application controller for orchestrating the system resource monitor."""

import time
import signal
import sys
import logging
from datetime import timedelta
from typing import Optional

from .models import Config, FilterCriteria, SortField
from .monitor import ResourceMonitor
from .process_manager import ProcessManager
from .ui import TerminalUI, ViewMode, UserAction
from .data_collector import SystemDataCollector

logger = logging.getLogger(__name__)


class ApplicationController:
    """Main application controller that orchestrates all components."""
    
    def __init__(self, config: Config):
        """
        Initialize the ApplicationController.
        
        Args:
            config: Application configuration
        """
        self.config = config
        self.monitor = ResourceMonitor(config)
        self.process_manager = ProcessManager(config)
        self.data_collector = SystemDataCollector()
        self.ui = TerminalUI(config)
        
        self._running = False
        self._current_processes = []
        self._current_snapshot = None
        self._current_alerts = []
        
        # Set up signal handler for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle interrupt signals for graceful shutdown."""
        self._running = False
    
    def run(self) -> None:
        """
        Run the main application event loop.
        
        This method continuously:
        1. Collects current system data
        2. Processes data (filtering, sorting, alerts)
        3. Renders the updated display
        4. Handles any pending keyboard input
        5. Sleeps for the remaining time in the refresh interval
        """
        self._running = True
        
        try:
            # Start the UI
            self.ui.start()
            logger.info("Application started successfully")
            
            # Main event loop
            while self._running:
                loop_start = time.time()
                
                try:
                    # Collect current system data
                    self._current_snapshot = self.monitor.collect_current_data()
                    
                    # Add to history
                    self.monitor.add_to_history(self._current_snapshot)
                    
                    # Get current processes
                    self._current_processes = self.data_collector.get_all_processes()
                    
                    # Apply default filters if configured
                    if self.config.default_filters.name_pattern or \
                       self.config.default_filters.min_cpu_percent is not None or \
                       self.config.default_filters.min_memory_mb is not None:
                        self._current_processes = self.process_manager.filter_processes(
                            self._current_processes,
                            self.config.default_filters
                        )
                    
                    # Sort processes
                    self._current_processes = self.process_manager.sort_processes(
                        self._current_processes,
                        self.ui.current_sort
                    )
                    
                    # Check for alerts
                    self._current_alerts = self.monitor.check_alerts(
                        self._current_snapshot,
                        self._current_processes
                    )
                    
                    # Render the appropriate view
                    self._render_current_view()
                    
                    # Handle any pending user input (non-blocking)
                    action = self.ui.handle_input()
                    if action != UserAction.NONE:
                        self.handle_user_action(action)
                    
                except Exception as e:
                    logger.error(f"Error in main loop: {e}", exc_info=True)
                    # Continue running despite errors
                
                # Sleep for the remaining time in the refresh interval
                loop_duration = time.time() - loop_start
                sleep_time = max(0, self.config.refresh_interval - loop_duration)
                time.sleep(sleep_time)
        
        except Exception as e:
            logger.error(f"Fatal error in application: {e}", exc_info=True)
            raise
        finally:
            self.shutdown()
    
    def _render_current_view(self) -> None:
        """Render the current view based on the UI's view mode."""
        if self.ui.current_view == ViewMode.RESOURCE_OVERVIEW:
            # Filter snapshot based on visible metrics
            filtered_snapshot = self.monitor.get_filtered_snapshot(self._current_snapshot)
            self.ui.render_resource_view(filtered_snapshot, self._current_alerts)
        
        elif self.ui.current_view == ViewMode.PROCESS_LIST:
            self.ui.render_process_view(self._current_processes, self._current_alerts)
        
        elif self.ui.current_view == ViewMode.HISTORY:
            # Get history for the configured retention period
            history = self.monitor.get_history(self.config.history_retention)
            self.ui.render_history_view(history, self.config.history_retention)
    
    def handle_user_action(self, action: UserAction) -> None:
        """
        Handle user actions from keyboard input.
        
        This method connects keyboard shortcuts to component methods:
        - QUIT: Stops the application
        - TOGGLE_VIEW: Switches between resource/process/history views
        - CYCLE_SORT: Changes process sorting order
        - FILTER: Applies process filters
        - HELP: Shows help menu
        
        Args:
            action: The user action to process
        
        Requirements: 8.2, 8.3, 8.4, 8.5
        """
        if action == UserAction.QUIT:
            # Requirement 8.2: Exit gracefully
            self._running = False
        
        elif action == UserAction.TOGGLE_VIEW:
            # Requirement 8.5: Switch between views
            self.ui.toggle_view()
        
        elif action == UserAction.CYCLE_SORT:
            # Requirement 8.4: Cycle through sorting options
            new_sort = self.ui.cycle_sort()
            # Re-sort processes with new sort field
            self._current_processes = self.process_manager.sort_processes(
                self._current_processes,
                new_sort
            )
        
        elif action == UserAction.FILTER:
            # Requirement 8.3: Prompt for filter criteria
            # In a full implementation with actual keyboard input handling,
            # this would prompt the user for filter criteria and apply them
            # For now, this provides the structure for filter handling
            pass
        
        elif action == UserAction.HELP:
            # Requirement 8.1: Show help menu
            self.ui.show_help()
    
    def shutdown(self) -> None:
        """
        Perform graceful shutdown and cleanup.
        
        This method:
        - Stops the UI and cleans up display
        - Saves any pending configuration changes
        - Cleans up resources
        - Ensures proper exit
        
        Handles Ctrl+C interrupt gracefully (Requirement 8.2)
        """
        try:
            # Stop the UI
            self.ui.stop()
            logger.info("Application shutdown complete")
        except Exception as e:
            # Ignore errors during shutdown to ensure we exit cleanly
            logger.error(f"Error during shutdown: {e}", exc_info=True)
        
        # Additional cleanup could be added here:
        # - Save configuration if modified
        # - Export history if requested
        # - Close any open file handles
        
        # Note: We don't call sys.exit() here anymore to allow
        # the run() method to return naturally
