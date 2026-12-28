"""D003: importing the application from a test can never bind it to the configured database."""
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def test_importing_the_app_from_the_test_package_ignores_the_configured_database(tmp_path):
    env = {k: v for k, v in os.environ.items() if k not in ("VB_TEST_PG_URL", "VB_TEST_ISOLATED")}  # as a fresh shell would be
    env["DATABASE_URL"] = "sqlite:///" + str(tmp_path / "precious.db").replace("\\", "/")
    code = "import tests; from app.core.config import settings; print(settings.database_url)"
    out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True, check=True).stdout
    assert "precious" not in out and "vb-tests-" in out
