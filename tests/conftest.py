import os
import shutil
import tempfile
from pathlib import Path

import pytest

_TMP = Path(tempfile.mkdtemp(prefix="marketmind-tests-"))
os.environ["DATA_DIR"] = str(_TMP)
os.environ["MARKETMIND_SKIP_CONNECTION_CHECK"] = "1"
os.environ["MARKETMIND_SKIP_WARMUP"] = "1"
os.environ["MARKETMIND_SKIP_SEMANTIC_GUARD"] = "1"


def _close_vector_stores():
    from marketmind.retrieval import _VECTOR_STORE_LOCK, _VECTOR_STORES

    with _VECTOR_STORE_LOCK:
        for _, client in _VECTOR_STORES.values():
            client.close()
        _VECTOR_STORES.clear()


@pytest.fixture(autouse=True)
def clean_data():
    _close_vector_stores()
    for item in _TMP.iterdir():
        item.unlink() if item.is_file() else shutil.rmtree(item)
    yield
    _close_vector_stores()


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(_TMP, ignore_errors=True)
