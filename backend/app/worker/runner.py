"""Background worker: polls DB for queued tasks and runs the pipeline."""

import sys
import time
import signal
import threading
from concurrent.futures import ThreadPoolExecutor, Future
from datetime import datetime, timezone

from ..config import settings
from ..db import SessionLocal, init_db
from ..models import Task
from ..pipeline.orchestrator import run_task

_running = True


def _signal_handler(signum, frame):
    global _running
    _running = False


def _claim_task(worker_id: str) -> Task | None:
    """Atomically claim the next queued task."""
    db = SessionLocal()
    try:
        task = (
            db.query(Task)
            .filter(Task.status == "queued")
            .order_by(Task.priority.desc(), Task.created_at.asc())
            .first()
        )
        if not task:
            return None
        task.status = "processing"
        task.worker_id = worker_id
        task.started_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(task)
        return task
    finally:
        db.close()


def _process_task(worker_id: str, task_id: str):
    """Run the pipeline for a single task in its own DB session."""
    db = SessionLocal()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return
        run_task(db, task)
    except Exception as e:
        print(f"[worker] Unhandled error for task {task_id}: {e}", file=sys.stderr)
    finally:
        db.close()


def main():
    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)
    init_db()

    worker_id = f"worker-{int(time.time())}"
    concurrency = settings.worker_concurrency
    print(f"[worker] {worker_id} started, concurrency={concurrency}")

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        while _running:
            task = _claim_task(worker_id)
            if task:
                print(f"[worker] claimed task {task.id} (type={task.task_type})")
                pool.submit(_process_task, worker_id, task.id)
            else:
                time.sleep(settings.worker_poll_interval)

    print("[worker] shutting down, waiting for active tasks...")
    pool.shutdown(wait=True)
    print("[worker] stopped")


if __name__ == "__main__":
    main()
