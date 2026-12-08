from contextlib import contextmanager

from psycopg import OperationalError

import webhook_worker


@contextmanager
def _unavailable_database():
    raise OperationalError("connection refused")
    yield  # pragma: no cover


@contextmanager
def _database():
    yield object()


def test_database_failure_backs_off_instead_of_crashing(monkeypatch):
    monkeypatch.setattr(webhook_worker, "db_context", _unavailable_database)

    delay, failures = webhook_worker.run_iteration("worker", 0)
    assert (delay, failures) == (2.0, 1)

    delay, failures = webhook_worker.run_iteration("worker", 7)
    assert failures == 8
    assert delay == webhook_worker.MAX_BACKOFF_SECONDS


def test_success_resets_failures_and_continues_immediately(monkeypatch):
    monkeypatch.setattr(webhook_worker, "db_context", _database)
    monkeypatch.setattr(webhook_worker, "run_once", lambda client, worker_id: {"status": "delivered"})

    assert webhook_worker.run_iteration("worker", 3) == (0.0, 0)


def test_empty_queue_waits_before_polling_again(monkeypatch):
    monkeypatch.setattr(webhook_worker, "db_context", _database)
    monkeypatch.setattr(webhook_worker, "run_once", lambda client, worker_id: None)

    assert webhook_worker.run_iteration("worker", 0) == (webhook_worker.IDLE_SECONDS, 0)
