"""Shared test fixtures and configuration."""

import sys
from pathlib import Path

import pytest

# Add server directory to path for imports
server_dir = Path(__file__).parent.parent
sys.path.insert(0, str(server_dir))


@pytest.fixture(autouse=True)
def reset_settings():
    """Reset settings before each test to avoid cross-test contamination."""
    # Import here to ensure path is set
    import config
    from importlib import reload

    yield

    # Reload config after test to reset singleton
    try:
        reload(config)
    except Exception:
        pass
