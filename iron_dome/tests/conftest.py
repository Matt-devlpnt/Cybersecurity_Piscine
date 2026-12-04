import pytest
import threading

from queue import Queue
from unittest.mock import MagicMock

from src.monitors.entropy_monitor import EntropyMonitor


@pytest.fixture
def entropy_monitor():
    return EntropyMonitor(
        Queue(),
        Queue(),
        MagicMock(),
        threading.Event()
    )
