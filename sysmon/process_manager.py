"""Process management module for filtering, sorting, and grouping processes."""

import re
from typing import List, Dict, Optional
from .models import ProcessInfo, FilterCriteria, SortField, Config


class ProcessManager:
    """Manages process filtering, sorting, and grouping operations."""
    
    def __init__(self, config: Config):
        """
        Initialize the ProcessManager with configuration.
        
        Args:
            config: Application configuration containing process groups and defaults
        """
        self.config = config
        self._original_processes: Optional[List[ProcessInfo]] = None
        self._active_filters: Optional[FilterCriteria] = None
    
    def filter_processes(
        self, 
        processes: List[ProcessInfo], 
        filters: FilterCriteria
    ) -> List[ProcessInfo]:
        """
        Filter processes based on specified criteria.
        
        Args:
            processes: List of processes to filter
            filters: Criteria for filtering (name pattern, CPU threshold, memory threshold)
            
        Returns:
            List of processes matching all specified filter criteria
        """
        # Store original list for potential filter clearing
        if self._original_processes is None:
            self._original_processes = processes.copy()
        
        self._active_filters = filters
        filtered = processes.copy()
        
        # Apply name pattern filter
        if filters.name_pattern is not None and filters.name_pattern:
            pattern = re.compile(filters.name_pattern, re.IGNORECASE)
            filtered = [p for p in filtered if pattern.search(p.name)]
        
        # Apply CPU threshold filter
        if filters.min_cpu_percent is not None:
            filtered = [p for p in filtered if p.cpu_percent >= filters.min_cpu_percent]
        
        # Apply memory threshold filter (convert MB to bytes)
        if filters.min_memory_mb is not None:
            min_memory_bytes = filters.min_memory_mb * 1024 * 1024
            filtered = [p for p in filtered if p.memory_bytes >= min_memory_bytes]
        
        return filtered
    
    def clear_filters(self) -> List[ProcessInfo]:
        """
        Clear all active filters and return the original process list.
        
        Returns:
            Original unfiltered process list
        """
        self._active_filters = None
        original = self._original_processes if self._original_processes is not None else []
        self._original_processes = None
        return original
    
    def sort_processes(
        self, 
        processes: List[ProcessInfo], 
        sort_by: SortField,
        descending: bool = True
    ) -> List[ProcessInfo]:
        """
        Sort processes by the specified field.
        
        Args:
            processes: List of processes to sort
            sort_by: Field to sort by (PID, NAME, CPU, MEMORY)
            descending: If True, sort in descending order; otherwise ascending
            
        Returns:
            Sorted list of processes
        """
        if sort_by == SortField.PID:
            return sorted(processes, key=lambda p: p.pid, reverse=descending)
        elif sort_by == SortField.NAME:
            return sorted(processes, key=lambda p: p.name.lower(), reverse=descending)
        elif sort_by == SortField.CPU:
            return sorted(processes, key=lambda p: p.cpu_percent, reverse=descending)
        elif sort_by == SortField.MEMORY:
            return sorted(processes, key=lambda p: p.memory_bytes, reverse=descending)
        else:
            # Default to CPU descending
            return sorted(processes, key=lambda p: p.cpu_percent, reverse=True)
    
    def get_process_groups(self) -> Dict[str, List[ProcessInfo]]:
        """
        Get all defined process groups with their current processes.
        
        Returns:
            Dictionary mapping group names to lists of processes in that group
        """
        # This method needs the current process list to categorize
        # It will be called with the current processes from the caller
        return {}
    
    def categorize_processes(
        self, 
        processes: List[ProcessInfo]
    ) -> Dict[str, List[ProcessInfo]]:
        """
        Categorize processes into groups based on name patterns.
        
        Args:
            processes: List of processes to categorize
            
        Returns:
            Dictionary mapping group names to lists of processes matching that group
        """
        groups: Dict[str, List[ProcessInfo]] = {
            group_name: [] for group_name in self.config.process_groups.keys()
        }
        
        for process in processes:
            for group_name, patterns in self.config.process_groups.items():
                for pattern in patterns:
                    if re.search(pattern, process.name, re.IGNORECASE):
                        groups[group_name].append(process)
                        break  # Only add to group once even if multiple patterns match
        
        return groups
    
    def calculate_group_usage(
        self, 
        group_name: str, 
        processes: List[ProcessInfo]
    ) -> Dict[str, float]:
        """
        Calculate aggregate resource usage for a process group.
        
        Args:
            group_name: Name of the process group
            processes: List of all current processes
            
        Returns:
            Dictionary with 'cpu_percent' and 'memory_bytes' totals for the group
        """
        if group_name not in self.config.process_groups:
            return {'cpu_percent': 0.0, 'memory_bytes': 0}
        
        patterns = self.config.process_groups[group_name]
        group_processes = []
        
        for process in processes:
            for pattern in patterns:
                if re.search(pattern, process.name, re.IGNORECASE):
                    group_processes.append(process)
                    break
        
        total_cpu = sum(p.cpu_percent for p in group_processes)
        total_memory = sum(p.memory_bytes for p in group_processes)
        
        return {
            'cpu_percent': total_cpu,
            'memory_bytes': total_memory
        }
