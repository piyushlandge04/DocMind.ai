import os
import sys
import pytest

# Guarantee root directory is in sys.path for all tests
ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


@pytest.fixture
def anyio_backend():
    """Specify asyncio as the default backend for anyio async tests."""
    return "asyncio"
