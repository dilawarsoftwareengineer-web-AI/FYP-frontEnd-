"""Container health check for the worker: exit 0 if this host's heartbeat is recent."""
from __future__ import annotations

import socket
import sys

from app.database import models as _core  # noqa: F401
from app.database.session import SessionLocal
from app.jobs import scheduler


def main() -> int:
    with SessionLocal() as db:
        alive = any(w["alive"] and w["worker_id"].startswith(socket.gethostname() + ":") for w in scheduler.workers(db))
    return 0 if alive else 1


if __name__ == "__main__":
    sys.exit(main())
