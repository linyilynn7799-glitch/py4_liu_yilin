"""Test configuration: keep tests away from the working database."""

import os
import tempfile
from pathlib import Path

TEST_DB = Path(tempfile.gettempdir()) / "py4_library_test.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["LIBRARY_DB_PATH"] = str(TEST_DB)
