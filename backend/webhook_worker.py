from __future__ import annotations

import logging
import signal
import time
from uuid import uuid4

from config import get_settings
from database import db_context
from services.webhook_delivery_service import run_once

logger = logging.getLogger("webhook_worker")
IDLE_SECONDS = 1.0
MAX_BACKOFF_SECONDS = 30.0


def run_iteration(worker_id: str, failures: int) -> tuple[float, int]:
    """Deliver at most one queued webhook.

    Returns how long to wait before the next attempt and the new count of consecutive failures. A failure (for
    example the database being unreachable) is logged and backed off instead of crashing the worker; a claimed
    delivery is rolled back and its lease expires, so another attempt picks it up.
    """
    try:
        with db_context() as client:
            processed = run_once(client, worker_id)
    except Exception:
        failures += 1
        delay = min(MAX_BACKOFF_SECONDS, float(2 ** min(failures, 5)))
        logger.exception("Webhook delivery iteration failed (%s in a row); retrying in %.0fs.", failures, delay)
        return delay, failures
    return (0.0 if processed else IDLE_SECONDS), 0


def run_forever() -> None:
    stopping = False

    def stop(_signum, _frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    worker_id = str(uuid4())
    failures = 0
    logger.info("Webhook worker %s started.", worker_id)
    while not stopping:
        delay, failures = run_iteration(worker_id, failures)
        # Sleep in short steps so a shutdown signal is honoured promptly, even during a long back-off.
        deadline = time.monotonic() + delay
        while not stopping and time.monotonic() < deadline:
            time.sleep(min(0.5, deadline - time.monotonic()))
    logger.info("Webhook worker %s stopped.", worker_id)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    get_settings()
    run_forever()
