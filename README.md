# System Resource Monitor (sysmon)

A Python-based terminal tool for real-time system resource monitoring. Monitor CPU, memory, disk, and network usage alongside detailed process information with live updates, all from your terminal.

## Features

- **Real-time Monitoring**: Continuous updates of system resources and running processes
- **Process Management**: View, filter, sort, and terminate processes
- **Customizable Alerts**: Set thresholds for CPU, memory, and per-process resource usage
- **Resource History**: Track resource usage over time and export to CSV
- **Process Groups**: Monitor aggregate resource usage for related processes
- **Cross-Platform**: Works on Windows, Linux, and macOS
- **Keyboard Shortcuts**: Efficient navigation and control
- **Configurable Display**: Customize refresh rate, visible metrics, and more

## Installation

### From Source

```bash
# Clone the repository
git clone <repository-url>
cd sysmon

# Install the package
pip install .

# Or install in development mode with dev dependencies
pip install -e ".[dev]"
```

### Requirements

- Python 3.8 or higher
- psutil >= 5.9.0
- rich >= 13.0.0
- platformdirs >= 3.0.0

## Usage

### Basic Usage

Simply run the command to start monitoring with default settings:

```bash
sysmon
```

### Command-Line Options

```bash
# Set custom refresh interval (in seconds)
sysmon --refresh 2.0

# Filter processes by name
sysmon --filter-name python

# Filter processes by CPU usage (show only processes using >50% CPU)
sysmon --filter-cpu 50

# Filter processes by memory usage (show only processes using >500 MB)
sysmon --filter-memory 500

# Show only specific metrics
sysmon --metrics cpu memory

# Set custom sort field
sysmon --sort memory

# Set custom alert thresholds
sysmon --cpu-alert 90 --memory-alert 85

# Set per-process alert thresholds
sysmon --process-cpu-alert 75 --process-memory-alert 2000

# Set history retention period (in minutes)
sysmon --history-retention 120

# Combine multiple options
sysmon --refresh 0.5 --filter-name chrome --cpu-alert 95
```

### Display Help

```bash
sysmon --help
```

## Keyboard Shortcuts

While the application is running, use these keyboard shortcuts:

| Key | Action |
|-----|--------|
| `h` or `?` | Show help menu with all keyboard shortcuts |
| `q` or `Ctrl+C` | Quit the application |
| `v` | Toggle between resource overview and process detail views |
| `s` | Cycle through sort options (PID → Name → CPU → Memory) |
| `f` | Set process filter (prompts for filter criteria) |
| `c` | Clear all active filters |
| `t` | Terminate selected process (prompts for PID) |
| `e` | Export resource history to CSV file |
| `r` | Refresh display immediately |

## Configuration

### Configuration File Location

The configuration file is automatically created on first run at:

- **Linux/macOS**: `~/.config/sysmon/config.json`
- **Windows**: `%APPDATA%\sysmon\config.json`

### Configuration Options

The configuration file supports the following options:

```json
{
  "refresh_interval": 1.0,
  "alert_thresholds": {
    "cpu_percent": 80.0,
    "memory_percent": 80.0,
    "process_cpu_percent": 50.0,
    "process_memory_mb": 1000
  },
  "visible_metrics": ["cpu", "memory", "disk", "network"],
  "process_groups": {
    "browsers": ["chrome", "firefox", "safari", "edge"],
    "development": ["python", "node", "java", "code"]
  },
  "history_retention_seconds": 3600.0,
  "default_sort": "cpu",
  "default_filters": {
    "name_pattern": null,
    "min_cpu_percent": null,
    "min_memory_mb": null
  }
}
```

#### Configuration Parameters

- **refresh_interval**: Time in seconds between display updates (default: 1.0)
- **alert_thresholds**: Threshold values for triggering alerts
  - **cpu_percent**: System CPU usage alert threshold (0-100)
  - **memory_percent**: System memory usage alert threshold (0-100)
  - **process_cpu_percent**: Per-process CPU alert threshold (0-100)
  - **process_memory_mb**: Per-process memory alert threshold in MB
- **visible_metrics**: List of metrics to display (options: "cpu", "memory", "disk", "network")
- **process_groups**: Named groups of processes for aggregate monitoring
- **history_retention_seconds**: How long to keep historical data (in seconds)
- **default_sort**: Default sort field (options: "pid", "name", "cpu", "memory")
- **default_filters**: Default filter criteria applied on startup

### Process Groups

Process groups allow you to monitor aggregate resource usage for related processes. Define groups in the configuration file:

```json
{
  "process_groups": {
    "browsers": ["chrome", "firefox", "safari"],
    "development": ["python", "node", "code", "java"]
  }
}
```

The monitor will automatically categorize processes matching these patterns and show combined resource usage for each group.

## Log Files

Error logs are written to:

- **Linux/macOS**: `~/.local/state/sysmon/sysmon/error.log`
- **Windows**: `%LOCALAPPDATA%\sysmon\sysmon\error.log`

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run unit tests only
pytest tests/unit/

# Run property-based tests only
pytest tests/property/

# Run with coverage
coverage run -m pytest
coverage report

# Run specific test file
pytest tests/unit/test_cli.py
```

### Project Structure

```
sysmon/
├── sysmon/              # Main package
│   ├── cli.py           # Command-line interface
│   ├── config_manager.py # Configuration management
│   ├── controller.py    # Application controller
│   ├── data_collector.py # System data collection
│   ├── models.py        # Data models
│   ├── monitor.py       # Resource monitoring
│   ├── process_manager.py # Process management
│   └── ui.py            # Terminal UI
├── tests/               # Test suite
│   ├── unit/            # Unit tests
│   ├── property/        # Property-based tests
│   └── integration/     # Integration tests
├── setup.py             # Package configuration
└── README.md            # This file
```

## Troubleshooting

### Permission Errors

If you encounter permission errors when accessing process information:

- **Linux/macOS**: Run with `sudo sysmon` for full process access
- **Windows**: Run as Administrator

### Terminal Size

If the display appears corrupted, ensure your terminal window is large enough (minimum 80x24 recommended).

### Missing Metrics

Some metrics may not be available on all platforms. The tool will display "N/A" for unavailable metrics and log a warning.

## Examples

### Monitor Development Environment

```bash
# Show only Python and Node processes using more than 10% CPU
sysmon --filter-name "python|node" --filter-cpu 10
```

### Gaming Performance Monitor

```bash
# High refresh rate with aggressive alerts
sysmon --refresh 0.5 --cpu-alert 95 --memory-alert 90
```

### Server Monitoring

```bash
# Focus on memory usage with longer history
sysmon --sort memory --history-retention 180 --metrics memory disk
```

### Minimal Display

```bash
# Show only CPU and memory with 2-second refresh
sysmon --metrics cpu memory --refresh 2.0
```

## Contributing

Contributions are welcome! Please ensure all tests pass before submitting a pull request:

```bash
pytest
```

## License

TBD
