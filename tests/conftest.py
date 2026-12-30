"""Test configuration: isolate the database and storage before backend import."""

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="clouddrive_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["STORAGE_DIR"] = f"{_TMP}/storage"
os.environ["DEV_AUTH_TOKEN"] = "test-token"
os.environ["DEV_USER_ID"] = "test-user"
