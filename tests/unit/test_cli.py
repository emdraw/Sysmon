"""Unit tests for CLI entry point."""

import sys
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import timedelta

from sysmon.cli import main, parse_arguments, create_config_from_args, setup_logging
from sysmon.models import Config, SortField, FilterCriteria


class TestParseArguments:
    """Test argument parsing functionality."""
    
    def test_parse_arguments_with_refresh_interval(self):
        """Test parsing refresh interval argument."""
        with patch.object(sys, 'argv', ['sysmon', '--refresh', '2.5']):
            args = parse_arguments()
            assert args.refresh == 2.5
    
    def test_parse_arguments_with_filter_name(self):
        """Test parsing filter name argument."""
        with patch.object(sys, 'argv', ['sysmon', '--filter-name', 'python']):
            args = parse_arguments()
            assert args.filter_name == 'python'
    
    def test_parse_arguments_with_filter_cpu(self):
        """Test parsing filter CPU argument."""
        with patch.object(sys, 'argv', ['sysmon', '--filter-cpu', '50.0']):
            args = parse_arguments()
            assert args.filter_cpu == 50.0
    
    def test_parse_arguments_with_filter_memory(self):
        """Test parsing filter memory argument."""
        with patch.object(sys, 'argv', ['sysmon', '--filter-memory', '1000']):
            args = parse_arguments()
            assert args.filter_memory == 1000
    
    def test_parse_arguments_with_metrics(self):
        """Test parsing metrics argument."""
        with patch.object(sys, 'argv', ['sysmon', '--metrics', 'cpu', 'memory']):
            args = parse_arguments()
            assert args.metrics == ['cpu', 'memory']
    
    def test_parse_arguments_with_sort(self):
        """Test parsing sort argument."""
        with patch.object(sys, 'argv', ['sysmon', '--sort', 'memory']):
            args = parse_arguments()
            assert args.sort == 'memory'
    
    def test_parse_arguments_with_alert_thresholds(self):
        """Test parsing alert threshold arguments."""
        with patch.object(sys, 'argv', [
            'sysmon',
            '--cpu-alert', '90',
            '--memory-alert', '85',
            '--process-cpu-alert', '60',
            '--process-memory-alert', '2000'
        ]):
            args = parse_arguments()
            assert args.cpu_alert == 90.0
            assert args.memory_alert == 85.0
            assert args.process_cpu_alert == 60.0
            assert args.process_memory_alert == 2000
    
    def test_parse_arguments_with_history_retention(self):
        """Test parsing history retention argument."""
        with patch.object(sys, 'argv', ['sysmon', '--history-retention', '120']):
            args = parse_arguments()
            assert args.history_retention == 120
    
    def test_parse_arguments_with_no_arguments(self):
        """Test parsing with no arguments (defaults)."""
        with patch.object(sys, 'argv', ['sysmon']):
            args = parse_arguments()
            assert args.refresh is None
            assert args.filter_name is None
            assert args.filter_cpu is None
            assert args.filter_memory is None
            assert args.metrics is None
            assert args.sort is None


class TestCreateConfigFromArgs:
    """Test configuration creation from arguments."""
    
    @patch('sysmon.cli.ConfigManager')
    def test_create_config_with_refresh_override(self, mock_config_manager_class):
        """Test that refresh interval is overridden from arguments."""
        # Create a mock config manager instance
        mock_config_manager = Mock()
        mock_config_manager_class.return_value = mock_config_manager
        
        # Create a default config
        default_config = Config(
            refresh_interval=1.0,
            alert_thresholds=Mock(),
            visible_metrics=['cpu', 'memory'],
            process_groups={},
            history_retention=timedelta(hours=1),
            default_sort=SortField.CPU,
            default_filters=FilterCriteria()
        )
        mock_config_manager.load_config.return_value = default_config
        mock_config_manager.validate_config.side_effect = lambda c: c
        
        # Create args with refresh override
        args = Mock()
        args.refresh = 2.5
        args.filter_name = None
        args.filter_cpu = None
        args.filter_memory = None
        args.metrics = None
        args.sort = None
        args.cpu_alert = None
        args.memory_alert = None
        args.process_cpu_alert = None
        args.process_memory_alert = None
        args.history_retention = None
        
        config = create_config_from_args(args)
        
        assert config.refresh_interval == 2.5
    
    @patch('sysmon.cli.ConfigManager')
    def test_create_config_with_filter_overrides(self, mock_config_manager_class):
        """Test that filter criteria are overridden from arguments."""
        mock_config_manager = Mock()
        mock_config_manager_class.return_value = mock_config_manager
        
        default_config = Config(
            refresh_interval=1.0,
            alert_thresholds=Mock(),
            visible_metrics=['cpu', 'memory'],
            process_groups={},
            history_retention=timedelta(hours=1),
            default_sort=SortField.CPU,
            default_filters=FilterCriteria()
        )
        mock_config_manager.load_config.return_value = default_config
        mock_config_manager.validate_config.side_effect = lambda c: c
        
        args = Mock()
        args.refresh = None
        args.filter_name = 'python'
        args.filter_cpu = 50.0
        args.filter_memory = 1000
        args.metrics = None
        args.sort = None
        args.cpu_alert = None
        args.memory_alert = None
        args.process_cpu_alert = None
        args.process_memory_alert = None
        args.history_retention = None
        
        config = create_config_from_args(args)
        
        assert config.default_filters.name_pattern == 'python'
        assert config.default_filters.min_cpu_percent == 50.0
        assert config.default_filters.min_memory_mb == 1000
    
    @patch('sysmon.cli.ConfigManager')
    def test_create_config_with_metrics_override(self, mock_config_manager_class):
        """Test that visible metrics are overridden from arguments."""
        mock_config_manager = Mock()
        mock_config_manager_class.return_value = mock_config_manager
        
        default_config = Config(
            refresh_interval=1.0,
            alert_thresholds=Mock(),
            visible_metrics=['cpu', 'memory', 'disk', 'network'],
            process_groups={},
            history_retention=timedelta(hours=1),
            default_sort=SortField.CPU,
            default_filters=FilterCriteria()
        )
        mock_config_manager.load_config.return_value = default_config
        mock_config_manager.validate_config.side_effect = lambda c: c
        
        args = Mock()
        args.refresh = None
        args.filter_name = None
        args.filter_cpu = None
        args.filter_memory = None
        args.metrics = ['cpu', 'memory']
        args.sort = None
        args.cpu_alert = None
        args.memory_alert = None
        args.process_cpu_alert = None
        args.process_memory_alert = None
        args.history_retention = None
        
        config = create_config_from_args(args)
        
        assert config.visible_metrics == ['cpu', 'memory']


class TestMainEntryPoint:
    """Test main entry point functionality."""
    
    @patch('sysmon.cli.ApplicationController')
    @patch('sysmon.cli.create_config_from_args')
    @patch('sysmon.cli.parse_arguments')
    @patch('sysmon.cli.setup_logging')
    def test_main_initializes_correctly(
        self,
        mock_setup_logging,
        mock_parse_arguments,
        mock_create_config,
        mock_controller_class
    ):
        """
        Test that main() initializes correctly with various arguments.
        
        Requirements: 11.2, 11.3
        """
        # Set up mocks
        mock_args = Mock()
        mock_parse_arguments.return_value = mock_args
        
        mock_config = Mock()
        mock_create_config.return_value = mock_config
        
        mock_controller = Mock()
        mock_controller_class.return_value = mock_controller
        
        # Call main
        main()
        
        # Verify setup_logging was called
        mock_setup_logging.assert_called_once()
        
        # Verify parse_arguments was called
        mock_parse_arguments.assert_called_once()
        
        # Verify create_config_from_args was called with parsed args
        mock_create_config.assert_called_once_with(mock_args)
        
        # Verify ApplicationController was initialized with config
        mock_controller_class.assert_called_once_with(mock_config)
        
        # Verify controller.run() was called
        mock_controller.run.assert_called_once()
    
    @patch('sysmon.cli.ApplicationController')
    @patch('sysmon.cli.create_config_from_args')
    @patch('sysmon.cli.parse_arguments')
    @patch('sysmon.cli.setup_logging')
    def test_main_handles_keyboard_interrupt(
        self,
        mock_setup_logging,
        mock_parse_arguments,
        mock_create_config,
        mock_controller_class
    ):
        """Test that main() handles KeyboardInterrupt gracefully."""
        mock_controller = Mock()
        mock_controller.run.side_effect = KeyboardInterrupt()
        mock_controller_class.return_value = mock_controller
        
        mock_parse_arguments.return_value = Mock()
        mock_create_config.return_value = Mock()
        
        # Should exit with code 0
        with pytest.raises(SystemExit) as exc_info:
            main()
        
        assert exc_info.value.code == 0
    
    @patch('sysmon.cli.ApplicationController')
    @patch('sysmon.cli.create_config_from_args')
    @patch('sysmon.cli.parse_arguments')
    @patch('sysmon.cli.setup_logging')
    @patch('sysmon.cli.logging.getLogger')
    def test_main_handles_unexpected_errors(
        self,
        mock_get_logger,
        mock_setup_logging,
        mock_parse_arguments,
        mock_create_config,
        mock_controller_class
    ):
        """Test that main() handles unexpected errors gracefully."""
        # Set up mock logger
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        mock_controller = Mock()
        mock_controller.run.side_effect = RuntimeError("Test error")
        mock_controller_class.return_value = mock_controller
        
        mock_parse_arguments.return_value = Mock()
        mock_create_config.return_value = Mock()
        
        # Should exit with code 1
        with pytest.raises(SystemExit) as exc_info:
            main()
        
        assert exc_info.value.code == 1
        
        # Verify error was logged
        mock_logger.error.assert_called()


class TestSetupLogging:
    """Test logging setup functionality."""
    
    @patch('sysmon.cli.logging.FileHandler')
    @patch('sysmon.cli.logging.basicConfig')
    @patch('sysmon.cli.user_log_dir')
    def test_setup_logging_creates_log_directory(
        self,
        mock_user_log_dir,
        mock_basic_config,
        mock_file_handler
    ):
        """Test that setup_logging creates the log directory."""
        # Create a temporary directory for testing
        import tempfile
        import os
        tmpdir = tempfile.mkdtemp()
        try:
            mock_user_log_dir.return_value = tmpdir
            
            setup_logging()
            
            # Verify logging was configured
            mock_basic_config.assert_called_once()
            
            # Verify the log directory was created
            assert os.path.exists(tmpdir)
        finally:
            # Clean up
            import shutil
            if os.path.exists(tmpdir):
                shutil.rmtree(tmpdir, ignore_errors=True)
