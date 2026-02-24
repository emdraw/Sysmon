"""Resource monitoring module with history tracking and alert detection."""

import csv
import logging
from collections import deque
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Deque

from .models import (
    SystemSnapshot,
    Alert,
    AlertType,
    Severity,
    Config,
    ProcessInfo,
)
from .data_collector import SystemDataCollector
from .process_manager import ProcessManager

logger = logging.getLogger(__name__)


class ResourceMonitor:
    """Monitors system resources with history tracking and alert detection."""
    
    def __init__(self, config: Config):
        """
        Initialize the ResourceMonitor.
        
        Args:
            config: Application configuration
        """
        self.config = config
        self.data_collector = SystemDataCollector()
        self.process_manager = ProcessManager(config)
        
        # History storage with automatic size limiting based on retention period
        # The deque maxlen ensures automatic pruning of old data
        max_history_items = int(config.history_retention.total_seconds() / config.refresh_interval) + 1
        self._history: Deque[SystemSnapshot] = deque(maxlen=max_history_items)
        
        # Track active alerts
        self._active_alerts: Dict[str, Alert] = {}
    
    def collect_current_data(self) -> SystemSnapshot:
        """
        Collect current system resource data.
        
        Returns:
            SystemSnapshot with current resource metrics
        """
        snapshot = SystemSnapshot(
            timestamp=datetime.now(),
            cpu_usage=self.data_collector.get_cpu_usage(),
            memory_info=self.data_collector.get_memory_info(),
            disk_usage=self.data_collector.get_disk_usage(),
            network_stats=self.data_collector.get_network_stats()
        )
        return snapshot
    
    def add_to_history(self, snapshot: SystemSnapshot) -> None:
        """
        Add a system snapshot to history.
        
        The deque automatically removes oldest items when maxlen is reached.
        
        Args:
            snapshot: SystemSnapshot to add to history
        """
        self._history.append(snapshot)
    
    def get_history(self, duration: Optional[timedelta] = None, reference_time: Optional[datetime] = None) -> List[SystemSnapshot]:
        """
        Get resource usage history, optionally filtered by time window.
        
        Args:
            duration: Time window to retrieve (from reference_time backwards). 
                     If None, returns all history.
            reference_time: Reference time for filtering. If None, uses current time.
        
        Returns:
            List of SystemSnapshot objects in chronological order
        """
        if duration is None:
            return list(self._history)
        
        # Use provided reference time or current time
        if reference_time is None:
            reference_time = datetime.now()
        
        # Filter by time window
        cutoff_time = reference_time - duration
        filtered = [snapshot for snapshot in self._history if snapshot.timestamp >= cutoff_time]
        return filtered
    
    def check_alerts(
        self, 
        snapshot: SystemSnapshot, 
        processes: Optional[List[ProcessInfo]] = None
    ) -> List[Alert]:
        """
        Check for alert conditions and generate alerts.
        
        Args:
            snapshot: Current system snapshot
            processes: Optional list of current processes for process-level alerts
        
        Returns:
            List of new alerts triggered
        """
        new_alerts = []
        current_time = datetime.now()
        
        # Check CPU alert
        cpu_alert_key = "system_cpu"
        if snapshot.cpu_usage >= self.config.alert_thresholds.cpu_percent:
            if cpu_alert_key not in self._active_alerts:
                alert = Alert(
                    alert_type=AlertType.CPU,
                    message=f"CPU usage at {snapshot.cpu_usage:.1f}% (threshold: {self.config.alert_thresholds.cpu_percent}%)",
                    severity=Severity.WARNING if snapshot.cpu_usage < 90 else Severity.CRITICAL,
                    timestamp=current_time
                )
                self._active_alerts[cpu_alert_key] = alert
                new_alerts.append(alert)
        else:
            # Clear alert if it exists
            if cpu_alert_key in self._active_alerts:
                del self._active_alerts[cpu_alert_key]
        
        # Check memory alert
        memory_alert_key = "system_memory"
        if snapshot.memory_info.percent >= self.config.alert_thresholds.memory_percent:
            if memory_alert_key not in self._active_alerts:
                alert = Alert(
                    alert_type=AlertType.MEMORY,
                    message=f"Memory usage at {snapshot.memory_info.percent:.1f}% (threshold: {self.config.alert_thresholds.memory_percent}%)",
                    severity=Severity.WARNING if snapshot.memory_info.percent < 90 else Severity.CRITICAL,
                    timestamp=current_time
                )
                self._active_alerts[memory_alert_key] = alert
                new_alerts.append(alert)
        else:
            # Clear alert if it exists
            if memory_alert_key in self._active_alerts:
                del self._active_alerts[memory_alert_key]
        
        # Check process alerts if processes provided
        if processes:
            for process in processes:
                process_alert_key = f"process_{process.pid}"
                
                # Check if process exceeds thresholds
                exceeds_cpu = process.cpu_percent >= self.config.alert_thresholds.process_cpu_percent
                exceeds_memory = (process.memory_bytes / (1024 * 1024)) >= self.config.alert_thresholds.process_memory_mb
                
                if exceeds_cpu or exceeds_memory:
                    if process_alert_key not in self._active_alerts:
                        reasons = []
                        if exceeds_cpu:
                            reasons.append(f"CPU: {process.cpu_percent:.1f}%")
                        if exceeds_memory:
                            reasons.append(f"Memory: {process.memory_bytes / (1024 * 1024):.0f}MB")
                        
                        alert = Alert(
                            alert_type=AlertType.PROCESS,
                            message=f"Process '{process.name}' (PID {process.pid}) exceeds thresholds - {', '.join(reasons)}",
                            severity=Severity.WARNING,
                            timestamp=current_time
                        )
                        self._active_alerts[process_alert_key] = alert
                        new_alerts.append(alert)
                else:
                    # Clear alert if it exists
                    if process_alert_key in self._active_alerts:
                        del self._active_alerts[process_alert_key]
            
            # Check process group alerts
            for group_name in self.config.process_groups.keys():
                group_usage = self.process_manager.calculate_group_usage(group_name, processes)
                group_alert_key = f"group_{group_name}"
                
                exceeds_cpu = group_usage['cpu_percent'] >= self.config.alert_thresholds.process_cpu_percent
                exceeds_memory = (group_usage['memory_bytes'] / (1024 * 1024)) >= self.config.alert_thresholds.process_memory_mb
                
                if exceeds_cpu or exceeds_memory:
                    if group_alert_key not in self._active_alerts:
                        reasons = []
                        if exceeds_cpu:
                            reasons.append(f"CPU: {group_usage['cpu_percent']:.1f}%")
                        if exceeds_memory:
                            reasons.append(f"Memory: {group_usage['memory_bytes'] / (1024 * 1024):.0f}MB")
                        
                        alert = Alert(
                            alert_type=AlertType.PROCESS,
                            message=f"Process group '{group_name}' exceeds thresholds - {', '.join(reasons)}",
                            severity=Severity.WARNING,
                            timestamp=current_time
                        )
                        self._active_alerts[group_alert_key] = alert
                        new_alerts.append(alert)
                else:
                    # Clear alert if it exists
                    if group_alert_key in self._active_alerts:
                        del self._active_alerts[group_alert_key]
        
        return new_alerts
    
    def export_history(self, filepath: str) -> bool:
        """
        Export resource history to a CSV file.
        
        Args:
            filepath: Path to the CSV file to create
        
        Returns:
            True if export was successful, False otherwise
        """
        try:
            with open(filepath, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                
                # Write header
                writer.writerow([
                    'timestamp',
                    'cpu_usage',
                    'memory_total',
                    'memory_used',
                    'memory_available',
                    'memory_percent',
                    'network_bytes_sent',
                    'network_bytes_recv',
                    'network_upload_rate',
                    'network_download_rate'
                ])
                
                # Write data rows
                for snapshot in self._history:
                    writer.writerow([
                        snapshot.timestamp.isoformat(),
                        snapshot.cpu_usage,
                        snapshot.memory_info.total,
                        snapshot.memory_info.used,
                        snapshot.memory_info.available,
                        snapshot.memory_info.percent,
                        snapshot.network_stats.bytes_sent,
                        snapshot.network_stats.bytes_recv,
                        snapshot.network_stats.upload_rate,
                        snapshot.network_stats.download_rate
                    ])
            
            logger.info(f"Successfully exported history to {filepath}")
            return True
        except (OSError, IOError) as e:
            logger.error(f"Error exporting history to {filepath}: {e}", exc_info=True)
            return False
        except Exception as e:
            logger.error(f"Unexpected error exporting history: {e}", exc_info=True)
            return False
    
    def get_filtered_snapshot(self, snapshot: SystemSnapshot) -> SystemSnapshot:
        """
        Filter snapshot to include only visible metrics from configuration.
        
        Args:
            snapshot: Original system snapshot
        
        Returns:
            Filtered snapshot with only visible metrics
        """
        # Create a copy of the snapshot
        filtered = SystemSnapshot(
            timestamp=snapshot.timestamp,
            cpu_usage=snapshot.cpu_usage if 'cpu' in self.config.visible_metrics else 0.0,
            memory_info=snapshot.memory_info if 'memory' in self.config.visible_metrics else None,
            disk_usage=snapshot.disk_usage if 'disk' in self.config.visible_metrics else [],
            network_stats=snapshot.network_stats if 'network' in self.config.visible_metrics else None
        )
        
        return filtered
