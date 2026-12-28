"""Every test run gets a throwaway database, whatever the machine is configured with.

Test fixtures drop and recreate all tables. Without this, a test module that imported the application before its
suite's conftest would bind to the configured DATABASE_URL (or a .env file) and empty it.
Set VB_TEST_PG_URL and load `-p tests.data.pg_plugin` to run against a PostgreSQL test database instead.
"""
import os
import tempfile

# A test's own child process (the live websocket server) imports this package too; it must keep the throwaway
# database its parent passed in, so the marker stops a second override.
if not os.environ.get("VB_TEST_PG_URL") and not os.environ.get("VB_TEST_ISOLATED"):
    os.environ["VB_TEST_ISOLATED"] = "1"
    _scratch = tempfile.mkdtemp(prefix="vb-tests-")
    os.environ["DATABASE_URL"] = f"sqlite:///{_scratch}/test.db".replace("\\", "/")
    os.environ["STORAGE_DIR"] = os.path.join(_scratch, "storage")
    os.environ["ENVIRONMENT"] = "test"
    os.environ.setdefault("BCRYPT_ROUNDS", "4")
    os.environ.setdefault("SMTP_HOST", "")
    os.environ.setdefault("AUTH_RATE_LIMIT_PER_MINUTE", "1000")
