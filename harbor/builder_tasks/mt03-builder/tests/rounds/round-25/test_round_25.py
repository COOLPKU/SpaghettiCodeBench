import asyncio

import pytest


def test_semaphore_rejects_invalid_initial_permits():
    from waiters import Semaphore

    with pytest.raises(ValueError):
        Semaphore(-1)
    with pytest.raises(ValueError):
        Semaphore(True)
