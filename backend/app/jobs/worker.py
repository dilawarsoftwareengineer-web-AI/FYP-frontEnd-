"""Entry point: ``python -m app.jobs.worker [--once] [--poll 2] [--kinds verification,report]``.

SIGINT/SIGTERM trigger a graceful stop: the running job completes (bounded by its timeout).
"""
from __future__ import annotations

import argparse
import logging
import signal
import sys

from app.jobs import models  # noqa: F401  (register table)
from app.jobs.runner import Worker


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="VentureBridge background job worker")
    p.add_argument("--once", action="store_true", help="process jobs until the queue is empty, then exit")
    p.add_argument("--poll", type=float, default=2.0, help="seconds between polls when idle")
    p.add_argument("--kinds", default="", help="comma-separated job kinds (default: all)")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    from app.database import models as _core  # noqa: F401
    kinds = tuple(k for k in a.kinds.split(",") if k) or None
    w = Worker(poll_interval=a.poll, kinds=kinds, schedule=not a.once)
    signal.signal(signal.SIGINT, w.request_stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, w.request_stop)
    if a.once:
        from app.jobs import service
        n = 0
        while not w.stop_event.is_set() and service.run_once(w.session_factory, kinds) is not None:
            n += 1
        logging.getLogger("venturebridge.jobs").info("processed %s job(s)", n)
        return 0
    w.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
