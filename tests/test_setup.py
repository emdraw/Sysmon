"""Test to verify the test infrastructure is working."""

import pytest


def test_imports():
    """Verify all main modules can be imported."""
    import sysmon
    import sysmon.cli
    import sysmon.models
    import sysmon.data_collector
    import sysmon.monitor
    import sysmon.process_manager
    import sysmon.config_manager
    import sysmon.ui
    import sysmon.controller
    
    assert sysmon.__version__ == "0.1.0"


def test_pytest_working():
    """Verify pytest is working correctly."""
    assert True


def test_hypothesis_available():
    """Verify hypothesis is available for property-based testing."""
    import hypothesis
    assert hypothesis is not None
