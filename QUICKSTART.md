# System Resource Monitor - Quick Start Guide

## 🚀 Installation

The package is already installed! You can run it immediately:

```bash
sysmon
```

## 📋 Basic Commands

### Start Monitoring
```bash
# Default settings (1 second refresh)
sysmon

# Fast refresh (0.5 seconds)
sysmon --refresh 0.5

# Slow refresh (5 seconds)
sysmon --refresh 5
```

### Filter Processes
```bash
# Show only Python processes
sysmon --filter-name python

# Show only processes using more than 50% CPU
sysmon --filter-cpu 50

# Show only processes using more than 500 MB memory
sysmon --filter-memory 500

# Combine filters
sysmon --filter-name chrome --filter-cpu 10
```

### Customize Display
```bash
# Show only CPU and memory metrics
sysmon --metrics cpu memory

# Sort by memory usage
sysmon --sort memory

# Sort by process name
sysmon --sort name
```

### Set Alert Thresholds
```bash
# Alert when system CPU exceeds 90%
sysmon --cpu-alert 90

# Alert when system memory exceeds 85%
sysmon --memory-alert 85

# Alert when any process uses more than 75% CPU
sysmon --process-cpu-alert 75

# Alert when any process uses more than 2 GB memory
sysmon --process-memory-alert 2000
```

### Advanced Examples
```bash
# Gaming performance monitor (fast refresh, high alerts)
sysmon --refresh 0.5 --cpu-alert 95 --memory-alert 90

# Development environment monitor
sysmon --filter-name "python|node|code" --sort cpu

# Server monitoring (focus on memory)
sysmon --sort memory --metrics memory disk --refresh 2

# Minimal display
sysmon --metrics cpu memory --refresh 2
```

## ⌨️ Keyboard Shortcuts (While Running)

| Key | Action |
|-----|--------|
| `h` or `?` | Show help menu |
| `q` or `Ctrl+C` | Quit |
| `v` | Toggle between resource overview and process detail views |
| `s` | Cycle through sort options (PID → Name → CPU → Memory) |
| `f` | Set process filter |
| `c` | Clear all filters |
| `t` | Terminate a process (prompts for PID) |
| `e` | Export resource history to CSV |
| `r` | Refresh display immediately |

## 📊 What You'll See

### Resource Overview
- **CPU Usage**: Real-time CPU percentage with visual bar
- **Memory**: Used/Total memory with percentage
- **Disk**: Disk usage for all mounted drives
- **Network**: Upload and download rates

### Process List
- **PID**: Process ID
- **Name**: Process name
- **CPU %**: CPU usage percentage
- **Memory**: Memory usage in MB/GB
- **Parent PID**: Parent process ID

### Alerts
Visual indicators when:
- System CPU exceeds threshold
- System memory exceeds threshold
- Any process exceeds per-process thresholds

## 🔧 Configuration

Configuration file is automatically created at:
- **Windows**: `%APPDATA%\sysmon\config.json`
- **Linux/Mac**: `~/.config/sysmon/config.json`

You can edit this file to set default preferences, define process groups, and more.

### Example Configuration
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
    "development": ["python", "node", "java", "code", "git"]
  },
  "history_retention_seconds": 3600.0,
  "default_sort": "cpu"
}
```

## 🐛 Troubleshooting

### Permission Errors
If you can't see all processes:
- **Windows**: Run as Administrator
- **Linux/Mac**: Run with `sudo sysmon`

### Terminal Too Small
Ensure your terminal is at least 80 columns × 24 rows for proper display.

### Missing Metrics
Some metrics may not be available on all platforms. The tool will show "N/A" for unavailable data.

## 📝 Log Files

Error logs are saved to:
- **Windows**: `%LOCALAPPDATA%\sysmon\sysmon\error.log`
- **Linux/Mac**: `~/.local/state/sysmon/sysmon/error.log`

## 🎯 Common Use Cases

### 1. Monitor During Gaming
```bash
sysmon --refresh 0.5 --cpu-alert 95 --memory-alert 90
```

### 2. Debug Memory Leaks
```bash
sysmon --sort memory --filter-memory 500
```

### 3. Find CPU Hogs
```bash
sysmon --sort cpu --filter-cpu 25
```

### 4. Monitor Specific Application
```bash
sysmon --filter-name "myapp"
```

### 5. Export Performance Data
```bash
# Run sysmon, then press 'e' to export history to CSV
sysmon --history-retention 120
```

## 🎓 Next Steps

1. **Try it now**: Run `sysmon` to start monitoring
2. **Experiment**: Try different filters and sort options
3. **Customize**: Edit the config file to set your preferences
4. **Learn shortcuts**: Press `h` while running to see all keyboard shortcuts
5. **Read the full README**: Check `README.md` for complete documentation

## 💡 Tips

- Use `--refresh 0.5` for real-time monitoring during intensive tasks
- Set up process groups in the config file to monitor related processes together
- Export history to CSV for analysis in spreadsheet applications
- Use filters to focus on specific processes or resource-intensive applications
- Combine multiple options for powerful monitoring scenarios

---

**Ready to start?** Just run:
```bash
sysmon
```

Press `q` to quit when you're done!
