"""Command-line interface and entry point."""

import argparse
import sys
import logging
from pathlib import Path
from datetime import timedelta

from platformdirs import user_log_dir

from .models import Config, AlertThresholds, FilterCriteria, SortField
from .config_manager import ConfigManager
from .controller import ApplicationController


def parse_arguments() -> argparse.Namespace:
    """
    Parse command-line arguments.
    
    Supports flags for:
    - Refresh interval
    - Filters (name pattern, CPU threshold, memory threshold)
    - Display options (visible metrics)
    - Alert thresholds
    - Help
    
    Returns:
        argparse.Namespace: Parsed command-line arguments
    
    Requirements: 11.3, 11.4
    """
    parser = argparse.ArgumentParser(
        prog="sysmon",
        description="Real-time system resource monitor for terminal",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  sysmon                                    # Run with default settings
  sysmon --refresh 2.0                      # Update every 2 seconds
  sysmon --filter-name python               # Show only Python processes
  sysmon --filter-cpu 50                    # Show processes using >50% CPU
  sysmon --cpu-alert 90 --memory-alert 85   # Set custom alert thresholds
  sysmon --metrics cpu memory               # Show only CPU and memory metrics
        """
    )
    
    # Refresh interval
    parser.add_argument(
        "-r", "--refresh",
        type=float,
        metavar="SECONDS",
        help="refresh interval in seconds (default: 1.0)"
    )
    
    # Filter options
    filter_group = parser.add_argument_group("filter options")
    filter_group.add_argument(
        "--filter-name",
        type=str,
        metavar="PATTERN",
        help="filter processes by name pattern (case-insensitive)"
    )
    filter_group.add_argument(
        "--filter-cpu",
        type=float,
        metavar="PERCENT",
        help="filter processes by minimum CPU usage percentage"
    )
    filter_group.add_argument(
        "--filter-memory",
        type=int,
        metavar="MB",
        help="filter processes by minimum memory usage in MB"
    )
    
    # Display options
    display_group = parser.add_argument_group("display options")
    display_group.add_argument(
        "--metrics",
        nargs="+",
        choices=["cpu", "memory", "disk", "network"],
        metavar="METRIC",
        help="visible metrics to display (choices: cpu, memory, disk, network)"
    )
    display_group.add_argument(
        "--sort",
        type=str,
        choices=["pid", "name", "cpu", "memory"],
        metavar="FIELD",
        help="default sort field (choices: pid, name, cpu, memory)"
    )
    
    # Alert thresholds
    alert_group = parser.add_argument_group("alert thresholds")
    alert_group.add_argument(
        "--cpu-alert",
        type=float,
        metavar="PERCENT",
        help="CPU usage alert threshold percentage (0-100)"
    )
    alert_group.add_argument(
        "--memory-alert",
        type=float,
        metavar="PERCENT",
        help="memory usage alert threshold percentage (0-100)"
    )
    alert_group.add_argument(
        "--process-cpu-alert",
        type=float,
        metavar="PERCENT",
        help="per-process CPU alert threshold percentage (0-100)"
    )
    alert_group.add_argument(
        "--process-memory-alert",
        type=int,
        metavar="MB",
        help="per-process memory alert threshold in MB"
    )
    
    # History options
    history_group = parser.add_argument_group("history options")
    history_group.add_argument(
        "--history-retention",
        type=int,
        metavar="MINUTES",
        help="history retention period in minutes (default: 60)"
    )
    
    # Version
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0"
    )
    
    return parser.parse_args()


def create_config_from_args(args: argparse.Namespace) -> Config:
    """
    Create a Config object from parsed command-line arguments.
    
    Loads the base configuration from file (or defaults), then overrides
    with any command-line arguments provided.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        Config: Configuration object with CLI overrides applied
    """
    # Load base configuration from file or defaults
    config_manager = ConfigManager()
    config = config_manager.load_config()
    
    # Override with command-line arguments
    if args.refresh is not None:
        config.refresh_interval = args.refresh
    
    # Apply filter options
    if args.filter_name is not None or args.filter_cpu is not None or args.filter_memory is not None:
        config.default_filters = FilterCriteria(
            name_pattern=args.filter_name,
            min_cpu_percent=args.filter_cpu,
            min_memory_mb=args.filter_memory
        )
    
    # Apply display options
    if args.metrics is not None:
        config.visible_metrics = args.metrics
    
    if args.sort is not None:
        config.default_sort = SortField(args.sort)
    
    # Apply alert thresholds
    if args.cpu_alert is not None:
        config.alert_thresholds.cpu_percent = args.cpu_alert
    
    if args.memory_alert is not None:
        config.alert_thresholds.memory_percent = args.memory_alert
    
    if args.process_cpu_alert is not None:
        config.alert_thresholds.process_cpu_percent = args.process_cpu_alert
    
    if args.process_memory_alert is not None:
        config.alert_thresholds.process_memory_mb = args.process_memory_alert
    
    # Apply history retention
    if args.history_retention is not None:
        config.history_retention = timedelta(minutes=args.history_retention)
    
    # Validate the final configuration
    config = config_manager.validate_config(config)
    
    return config


def setup_logging() -> None:
    """
    Set up logging to file.
    
    Logs are written to ~/.sysmon/error.log (or platform-specific equivalent).
    Creates the log directory if it doesn't exist.
    
    Requirements: 7.4, 7.5, 10.4
    """
    try:
        log_dir = Path(user_log_dir("sysmon", "sysmon"))
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "error.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(log_file),
            ]
        )
        
        logger = logging.getLogger(__name__)
        logger.info(f"Logging initialized. Log file: {log_file}")
    except Exception as e:
        # If we can't set up logging, print to stderr and continue
        print(f"Warning: Could not set up logging: {e}", file=sys.stderr)


def main():
    """
    Main entry point for the sysmon command.
    
    This function:
    1. Parses command-line arguments
    2. Creates configuration from arguments
    3. Sets up logging
    4. Initializes and runs the application
    5. Handles errors gracefully
    
    Requirements: 11.2, 7.4, 7.5, 5.4
    """
    logger = None
    
    try:
        # Set up logging first
        setup_logging()
        logger = logging.getLogger(__name__)
        
        # Initialize config manager
        config_manager = ConfigManager()
        
        # Create default config file on first run if it doesn't exist
        if not config_manager.config_file.exists():
            logger.info("First run detected, creating default configuration file")
            default_config = config_manager.get_default_config()
            if config_manager.save_config(default_config):
                logger.info(f"Default configuration saved to {config_manager.config_file}")
            else:
                logger.warning("Failed to save default configuration file")
        
        # Parse command-line arguments
        args = parse_arguments()
        
        # Create configuration from arguments
        config = create_config_from_args(args)
        
        # Initialize and run the application
        controller = ApplicationController(config)
        controller.run()
        
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        if logger:
            logger.info("Application interrupted by user")
        sys.exit(0)
    
    except PermissionError as e:
        # Handle permission errors specifically
        if logger:
            logger.error(f"Permission error: {e}", exc_info=True)
        print(f"Error: Insufficient permissions - {e}", file=sys.stderr)
        print("Try running with elevated privileges (sudo/administrator)", file=sys.stderr)
        sys.exit(1)
    
    except FileNotFoundError as e:
        # Handle file not found errors
        if logger:
            logger.error(f"File not found: {e}", exc_info=True)
        print(f"Error: Required file not found - {e}", file=sys.stderr)
        sys.exit(1)
    
    except ValueError as e:
        # Handle invalid configuration values
        if logger:
            logger.error(f"Invalid configuration: {e}", exc_info=True)
        print(f"Error: Invalid configuration - {e}", file=sys.stderr)
        print("Check your configuration file or command-line arguments", file=sys.stderr)
        sys.exit(1)
    
    except Exception as e:
        # Log unexpected errors and display user-friendly message
        if logger:
            logger.error(f"Unexpected error: {e}", exc_info=True)
        else:
            # If logging wasn't set up, at least try to log to stderr
            print(f"Error: An unexpected error occurred: {e}", file=sys.stderr)
        
        # Get log directory for user reference
        try:
            log_dir = Path(user_log_dir("sysmon", "sysmon"))
            log_file = log_dir / "error.log"
            print(f"Check the log file for details: {log_file}", file=sys.stderr)
        except:
            pass
        
        sys.exit(1)


if __name__ == "__main__":
    main()
