"""Job worker loop with graceful shutdown, usable as a process (``python -m app.jobs.worker``)
or in-process for development (``InProcessRunner``)."""
from __future__ import annotations

import logging
import threading

from app.jobs import service

logger = logging.getLogger("venturebridge.jobs")


class Worker:
    def __init__(self, session_factory=None, poll_interval: float = 2.0, kinds: tuple[str, ...] | None = None) -> None:
        if session_factory is None:
            from app.database.session import SessionLocal
            session_factory = SessionLocal
        self.session_factory = session_factory
        self.poll_interval = poll_interval
        self.kinds = kinds
        self.stop_event = threading.Event()
        self.processed = 0

    def request_stop(self, *_args) -> None:
        """Graceful: the job currently executing finishes (or times out); no new job is claimed."""
        if not self.stop_event.is_set():
            logger.info("job worker stop requested; finishing current job")
        self.stop_event.set()

    def run(self, max_jobs: int | None = None) -> int:
        logger.info("job worker started kinds=%s", self.kinds or "all")
        while not self.stop_event.is_set():
            try:
                job = service.run_once(self.session_factory, self.kinds)
            except Exception:  # noqa: BLE001 - keep the loop alive (e.g. DB briefly unavailable)
                logger.exception("job worker iteration failed")
                job = None
            if job is not None:
                self.processed += 1
                if max_jobs is not None and self.processed >= max_jobs:
                    break
                continue
            self.stop_event.wait(self.poll_interval)
        logger.info("job worker stopped after %s job(s)", self.processed)
        return self.processed


class InProcessRunner:
    """Background thread running a Worker inside the API process (development only)."""

    def __init__(self, session_factory=None, poll_interval: float = 1.0) -> None:
        self.worker = Worker(session_factory, poll_interval)
        self.thread: threading.Thread | None = None

    def start(self) -> None:
        if self.thread and self.thread.is_alive():
            return
        self.worker.stop_event.clear()
        self.thread = threading.Thread(target=self.worker.run, name="vb-job-runner", daemon=True)
        self.thread.start()

    def stop(self, timeout: float = 30.0) -> None:
        self.worker.request_stop()
        if self.thread:
            self.thread.join(timeout)
