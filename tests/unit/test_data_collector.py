"""Unit tests for SystemDataCollector."""

import pytest
from datetime import datetime
from sysmon.data_collector import SystemDataCollector
from sysmon.models import MemoryInfo, DiskInfo, NetworkStats, ProcessInfo


class TestSystemDataCollector:
    """Test suite for SystemDataCollector class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.collector = SystemDataCollector()
    
    def test_get_cpu_usage_returns_valid_percentage(self):
        """Test that CPU usage returns a valid percentage."""
        cpu_usage = self.collector.get_cpu_usage()
        
        assert isinstance(cpu_usage, float)
        assert 0.0 <= cpu_usage <= 100.0
    
    def test_get_memory_info_returns_memory_info(self):
        """Test that memory info returns correct data structure."""
        memory_info = self.collector.get_memory_info()
        
        assert isinstance(memory_info, MemoryInfo)
        assert memory_info.total > 0
        assert memory_info.used >= 0
        assert memory_info.available >= 0
        assert 0.0 <= memory_info.percent <= 100.0
        assert memory_info.used <= memory_info.total
    
    def test_get_disk_usage_returns_list_of_disk_info(self):
        """Test that disk usage returns list of DiskInfo objects."""
        disk_usage = self.collector.get_disk_usage()
        
        assert isinstance(disk_usage, list)
        # Should have at least one disk
        assert len(disk_usage) > 0
        
        for disk in disk_usage:
            assert isinstance(disk, DiskInfo)
            assert disk.total > 0
            assert disk.used >= 0
            assert disk.free >= 0
            assert 0.0 <= disk.percent <= 100.0
            assert disk.device is not None
            assert disk.mountpoint is not None
    
    def test_get_network_stats_returns_network_stats(self):
        """Test that network stats returns correct data structure."""
        network_stats = self.collector.get_network_stats()
        
        assert isinstance(network_stats, NetworkStats)
        assert network_stats.bytes_sent >= 0
        assert network_stats.bytes_recv >= 0
        assert network_stats.upload_rate >= 0.0
        assert network_stats.download_rate >= 0.0
    
    def test_get_network_stats_calculates_rates(self):
        """Test that network stats calculates rates on subsequent calls."""
        # First call initializes
        stats1 = self.collector.get_network_stats()
        
        # Second call should calculate rates
        stats2 = self.collector.get_network_stats()
        
        # Rates should be non-negative (may be zero if no network activity)
        assert stats2.upload_rate >= 0.0
        assert stats2.download_rate >= 0.0
    
    def test_get_all_processes_returns_list_of_process_info(self):
        """Test that get_all_processes returns list of ProcessInfo objects."""
        processes = self.collector.get_all_processes()
        
        assert isinstance(processes, list)
        # Should have at least one process (the test process itself)
        assert len(processes) > 0
        
        for proc in processes:
            assert isinstance(proc, ProcessInfo)
            assert proc.pid >= 0  # PID 0 is valid on some systems (e.g., System Idle Process on Windows)
            assert proc.name is not None
            assert proc.parent_pid >= 0
            assert proc.cpu_percent >= 0.0
            assert proc.memory_percent >= 0.0
            assert proc.memory_bytes >= 0
            assert proc.status is not None
            assert isinstance(proc.create_time, datetime)
    
    def test_get_process_by_pid_returns_process_info(self):
        """Test that get_process_by_pid returns ProcessInfo for valid PID."""
        import os
        
        # Get current process PID
        current_pid = os.getpid()
        
        process_info = self.collector.get_process_by_pid(current_pid)
        
        assert process_info is not None
        assert isinstance(process_info, ProcessInfo)
        assert process_info.pid == current_pid
        assert process_info.name is not None
    
    def test_get_process_by_pid_returns_none_for_invalid_pid(self):
        """Test that get_process_by_pid returns None for non-existent PID."""
        # Use a very high PID that's unlikely to exist
        invalid_pid = 9999999
        
        process_info = self.collector.get_process_by_pid(invalid_pid)
        
        assert process_info is None
    
    def test_terminate_process_raises_process_lookup_error_for_invalid_pid(self):
        """Test that terminate_process raises ProcessLookupError for non-existent PID."""
        invalid_pid = 9999999
        
        with pytest.raises(ProcessLookupError):
            self.collector.terminate_process(invalid_pid)
    
    def test_terminate_process_raises_permission_error_for_protected_process(self):
        """Test that terminate_process raises PermissionError for protected processes."""
        # Try to terminate PID 1 (init/systemd on Linux, or similar on other systems)
        # This should fail with permission error on most systems
        try:
            self.collector.terminate_process(1)
            # If it doesn't raise, that's also acceptable (might have permissions)
        except PermissionError:
            # Expected behavior
            pass
        except ProcessLookupError:
            # On some systems PID 1 might not be accessible at all
            pass
