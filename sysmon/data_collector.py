"""System data collection module using psutil."""

import logging
import psutil
from datetime import datetime
from typing import List, Optional
from .models import MemoryInfo, DiskInfo, NetworkStats, ProcessInfo

logger = logging.getLogger(__name__)


class SystemDataCollector:
    """Collects system resource and process information using psutil."""
    
    def __init__(self):
        """Initialize the data collector."""
        # Store previous network stats for rate calculation
        self._prev_network_stats = None
        self._prev_network_time = None
    
    def get_cpu_usage(self) -> float:
        """
        Get current CPU usage as a percentage.
        
        Returns:
            CPU usage percentage (0-100)
        """
        try:
            return psutil.cpu_percent(interval=0.1)
        except Exception as e:
            logger.error(f"Error getting CPU usage: {e}", exc_info=True)
            return 0.0
    
    def get_memory_info(self) -> MemoryInfo:
        """
        Get current memory usage information.
        
        Returns:
            MemoryInfo object with memory statistics
        """
        try:
            mem = psutil.virtual_memory()
            return MemoryInfo(
                total=mem.total,
                used=mem.used,
                available=mem.available,
                percent=mem.percent
            )
        except Exception as e:
            logger.error(f"Error getting memory info: {e}", exc_info=True)
            # Return empty memory info
            return MemoryInfo(total=0, used=0, available=0, percent=0.0)
    
    def get_disk_usage(self) -> List[DiskInfo]:
        """
        Get disk usage information for all mounted drives.
        
        Returns:
            List of DiskInfo objects, one per mounted drive
        """
        disk_list = []
        
        try:
            for partition in psutil.disk_partitions(all=False):
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disk_list.append(DiskInfo(
                        device=partition.device,
                        mountpoint=partition.mountpoint,
                        total=usage.total,
                        used=usage.used,
                        free=usage.free,
                        percent=usage.percent
                    ))
                except (PermissionError, OSError) as e:
                    # Skip partitions we can't access
                    logger.warning(f"Cannot access partition {partition.mountpoint}: {e}")
                    continue
        except Exception as e:
            logger.error(f"Error getting disk usage: {e}", exc_info=True)
        
        return disk_list
    
    def get_network_stats(self) -> NetworkStats:
        """
        Get current network usage statistics.
        
        Returns:
            NetworkStats object with network statistics and rates
        """
        try:
            current_stats = psutil.net_io_counters()
            current_time = datetime.now()
            
            # Calculate rates if we have previous data
            upload_rate = 0.0
            download_rate = 0.0
            
            if self._prev_network_stats is not None and self._prev_network_time is not None:
                time_delta = (current_time - self._prev_network_time).total_seconds()
                if time_delta > 0:
                    upload_rate = (current_stats.bytes_sent - self._prev_network_stats.bytes_sent) / time_delta
                    download_rate = (current_stats.bytes_recv - self._prev_network_stats.bytes_recv) / time_delta
            
            # Store current stats for next calculation
            self._prev_network_stats = current_stats
            self._prev_network_time = current_time
            
            return NetworkStats(
                bytes_sent=current_stats.bytes_sent,
                bytes_recv=current_stats.bytes_recv,
                upload_rate=upload_rate,
                download_rate=download_rate
            )
        except Exception as e:
            logger.error(f"Error getting network stats: {e}", exc_info=True)
            # Return empty network stats
            return NetworkStats(
                bytes_sent=0,
                bytes_recv=0,
                upload_rate=0.0,
                download_rate=0.0
            )
    
    def get_all_processes(self) -> List[ProcessInfo]:
        """
        Get information about all running processes.
        
        Returns:
            List of ProcessInfo objects for all accessible processes
        """
        processes = []
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'ppid', 'cpu_percent', 
                                             'memory_percent', 'memory_info', 'status', 
                                             'create_time']):
                try:
                    info = proc.info
                    processes.append(ProcessInfo(
                        pid=info['pid'],
                        name=info['name'] or 'Unknown',
                        parent_pid=info['ppid'] or 0,
                        cpu_percent=info['cpu_percent'] or 0.0,
                        memory_percent=info['memory_percent'] or 0.0,
                        memory_bytes=info['memory_info'].rss if info['memory_info'] else 0,
                        status=info['status'] or 'unknown',
                        create_time=datetime.fromtimestamp(info['create_time']) if info['create_time'] else datetime.now()
                    ))
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as e:
                    # Process terminated or we don't have permission - skip it
                    logger.debug(f"Cannot access process: {e}")
                    continue
        except Exception as e:
            logger.error(f"Error getting process list: {e}", exc_info=True)
        
        return processes
    
    def get_process_by_pid(self, pid: int) -> Optional[ProcessInfo]:
        """
        Get information about a specific process by PID.
        
        Args:
            pid: Process ID to look up
            
        Returns:
            ProcessInfo object if process exists and is accessible, None otherwise
        """
        try:
            proc = psutil.Process(pid)
            return ProcessInfo(
                pid=proc.pid,
                name=proc.name(),
                parent_pid=proc.ppid(),
                cpu_percent=proc.cpu_percent(interval=0.1),
                memory_percent=proc.memory_percent(),
                memory_bytes=proc.memory_info().rss,
                status=proc.status(),
                create_time=datetime.fromtimestamp(proc.create_time())
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as e:
            logger.warning(f"Cannot access process {pid}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error getting process {pid}: {e}", exc_info=True)
            return None
    
    def terminate_process(self, pid: int) -> bool:
        """
        Terminate a process by PID.
        
        Args:
            pid: Process ID to terminate
            
        Returns:
            True if termination was successful, False otherwise
            
        Raises:
            PermissionError: If insufficient permissions to terminate the process
            ProcessLookupError: If the process does not exist
        """
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            # Wait briefly to see if process terminates
            proc.wait(timeout=3)
            logger.info(f"Successfully terminated process {pid}")
            return True
        except psutil.NoSuchProcess:
            logger.warning(f"Process {pid} does not exist")
            raise ProcessLookupError(f"Process with PID {pid} does not exist")
        except psutil.AccessDenied:
            logger.error(f"Access denied when terminating process {pid}")
            raise PermissionError(f"Insufficient permissions to terminate process {pid}")
        except psutil.TimeoutExpired:
            # Process didn't terminate gracefully, try to kill it
            try:
                proc.kill()
                logger.info(f"Forcefully killed process {pid}")
                return True
            except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                logger.error(f"Failed to kill process {pid}: {e}")
                return False
        except Exception as e:
            logger.error(f"Unexpected error terminating process {pid}: {e}", exc_info=True)
            return False
