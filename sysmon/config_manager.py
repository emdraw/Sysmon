"""Configuration management for system resource monitor."""

import json
import logging
from pathlib import Path
from datetime import timedelta
from typing import Optional

from platformdirs import user_config_dir

from sysmon.models import (
    Config,
    AlertThresholds,
    FilterCriteria,
    SortField,
)

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages loading, saving, and validating application configuration."""
    
    def __init__(self):
        """Initialize the ConfigManager with the platform-specific config path."""
        self.config_dir = Path(user_config_dir("sysmon", "sysmon"))
        self.config_file = self.config_dir / "config.json"
    
    def get_default_config(self) -> Config:
        """
        Get the default configuration.
        
        Returns:
            Config: Default configuration object
        """
        return Config(
            refresh_interval=1.0,
            alert_thresholds=AlertThresholds(
                cpu_percent=80.0,
                memory_percent=80.0,
                process_cpu_percent=50.0,
                process_memory_mb=1000
            ),
            visible_metrics=["cpu", "memory", "disk", "network"],
            process_groups={},
            history_retention=timedelta(hours=1),
            default_sort=SortField.CPU,
            default_filters=FilterCriteria()
        )
    
    def load_config(self) -> Config:
        """
        Load configuration from file.
        
        If the config file doesn't exist or is invalid, returns default config.
        
        Returns:
            Config: Loaded or default configuration
        """
        if not self.config_file.exists():
            logger.info("Config file not found, using default configuration")
            return self.get_default_config()
        
        try:
            with open(self.config_file, 'r') as f:
                data = json.load(f)
            
            # Parse the configuration from JSON
            config = self._parse_config_from_dict(data)
            
            # Validate and fix any invalid values
            config = self.validate_config(config)
            
            logger.info(f"Successfully loaded configuration from {self.config_file}")
            return config
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file: {e}", exc_info=True)
            return self.get_default_config()
        except (KeyError, ValueError, TypeError) as e:
            logger.error(f"Error parsing config file: {e}", exc_info=True)
            return self.get_default_config()
        except Exception as e:
            logger.error(f"Unexpected error loading config: {e}", exc_info=True)
            return self.get_default_config()
    
    def save_config(self, config: Config) -> bool:
        """
        Save configuration to file.
        
        Args:
            config: Configuration object to save
            
        Returns:
            bool: True if save was successful, False otherwise
        """
        try:
            # Ensure config directory exists
            self.config_dir.mkdir(parents=True, exist_ok=True)
            
            # Convert config to dictionary
            data = self._config_to_dict(config)
            
            # Write to file
            with open(self.config_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Successfully saved configuration to {self.config_file}")
            return True
        except (OSError, TypeError, ValueError) as e:
            logger.error(f"Error saving config: {e}", exc_info=True)
            return False
        except Exception as e:
            logger.error(f"Unexpected error saving config: {e}", exc_info=True)
            return False
    
    def validate_config(self, config: Config) -> Config:
        """
        Validate configuration and replace invalid values with defaults.
        
        Args:
            config: Configuration to validate
            
        Returns:
            Config: Validated configuration with invalid values replaced
        """
        default = self.get_default_config()
        
        # Validate refresh_interval (must be positive)
        if config.refresh_interval <= 0:
            config.refresh_interval = default.refresh_interval
        
        # Validate alert thresholds
        if config.alert_thresholds.cpu_percent < 0 or config.alert_thresholds.cpu_percent > 100:
            config.alert_thresholds.cpu_percent = default.alert_thresholds.cpu_percent
        
        if config.alert_thresholds.memory_percent < 0 or config.alert_thresholds.memory_percent > 100:
            config.alert_thresholds.memory_percent = default.alert_thresholds.memory_percent
        
        if config.alert_thresholds.process_cpu_percent < 0 or config.alert_thresholds.process_cpu_percent > 100:
            config.alert_thresholds.process_cpu_percent = default.alert_thresholds.process_cpu_percent
        
        if config.alert_thresholds.process_memory_mb < 0:
            config.alert_thresholds.process_memory_mb = default.alert_thresholds.process_memory_mb
        
        # Validate history_retention (must be positive)
        if config.history_retention.total_seconds() <= 0:
            config.history_retention = default.history_retention
        
        # Validate visible_metrics (must be non-empty list)
        if not config.visible_metrics or not isinstance(config.visible_metrics, list):
            config.visible_metrics = default.visible_metrics
        
        # Validate process_groups (must be a dict)
        if not isinstance(config.process_groups, dict):
            config.process_groups = default.process_groups
        
        # Validate default_sort (must be a valid SortField)
        if not isinstance(config.default_sort, SortField):
            config.default_sort = default.default_sort
        
        # Validate default_filters
        if not isinstance(config.default_filters, FilterCriteria):
            config.default_filters = default.default_filters
        else:
            # Validate filter criteria values
            if config.default_filters.min_cpu_percent is not None and config.default_filters.min_cpu_percent < 0:
                config.default_filters.min_cpu_percent = None
            
            if config.default_filters.min_memory_mb is not None and config.default_filters.min_memory_mb < 0:
                config.default_filters.min_memory_mb = None
        
        return config
    
    def _config_to_dict(self, config: Config) -> dict:
        """Convert Config object to dictionary for JSON serialization."""
        return {
            "refresh_interval": config.refresh_interval,
            "alert_thresholds": {
                "cpu_percent": config.alert_thresholds.cpu_percent,
                "memory_percent": config.alert_thresholds.memory_percent,
                "process_cpu_percent": config.alert_thresholds.process_cpu_percent,
                "process_memory_mb": config.alert_thresholds.process_memory_mb
            },
            "visible_metrics": config.visible_metrics,
            "process_groups": config.process_groups,
            "history_retention_seconds": config.history_retention.total_seconds(),
            "default_sort": config.default_sort.value,
            "default_filters": {
                "name_pattern": config.default_filters.name_pattern,
                "min_cpu_percent": config.default_filters.min_cpu_percent,
                "min_memory_mb": config.default_filters.min_memory_mb
            }
        }
    
    def _parse_config_from_dict(self, data: dict) -> Config:
        """Parse Config object from dictionary."""
        return Config(
            refresh_interval=data["refresh_interval"],
            alert_thresholds=AlertThresholds(
                cpu_percent=data["alert_thresholds"]["cpu_percent"],
                memory_percent=data["alert_thresholds"]["memory_percent"],
                process_cpu_percent=data["alert_thresholds"]["process_cpu_percent"],
                process_memory_mb=data["alert_thresholds"]["process_memory_mb"]
            ),
            visible_metrics=data["visible_metrics"],
            process_groups=data["process_groups"],
            history_retention=timedelta(seconds=data["history_retention_seconds"]),
            default_sort=SortField(data["default_sort"]),
            default_filters=FilterCriteria(
                name_pattern=data["default_filters"]["name_pattern"],
                min_cpu_percent=data["default_filters"]["min_cpu_percent"],
                min_memory_mb=data["default_filters"]["min_memory_mb"]
            )
        )
