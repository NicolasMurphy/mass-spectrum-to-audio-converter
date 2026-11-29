from unittest.mock import MagicMock

import psycopg2
import pytest

from db import connection_pool as cp


def _make_fake_conn(closed: int = 0) -> tuple[MagicMock, MagicMock]:
    cur = MagicMock()
    conn = MagicMock()
    conn.closed = closed
    conn.cursor.return_value = cur
    return conn, cur


def test_healthy_connection_returned_without_closing(monkeypatch):
    conn, cur = _make_fake_conn(closed=0)
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with cp.get_db_cursor(commit=True) as yielded_cur:
        assert yielded_cur is cur

    conn.commit.assert_called_once()
    conn.rollback.assert_not_called()
    cur.close.assert_called_once()
    pool.putconn.assert_called_once_with(conn, close=False)


def test_app_error_rolls_back_and_keeps_healthy_connection(monkeypatch):
    conn, cur = _make_fake_conn(closed=0)
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with pytest.raises(ValueError, match="bad input"), cp.get_db_cursor():
        raise ValueError("bad input")

    conn.rollback.assert_called_once()
    cur.close.assert_called_once()
    pool.putconn.assert_called_once_with(conn, close=False)


def test_operational_error_on_healthy_connection_reuses_connection(monkeypatch):
    """Statement timeouts, deadlocks, etc. subclass OperationalError but leave
    the connection healthy; rollback succeeds and the connection is kept."""
    conn, cur = _make_fake_conn(closed=0)
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with (
        pytest.raises(psycopg2.OperationalError, match="statement timeout"),
        cp.get_db_cursor(),
    ):
        raise psycopg2.OperationalError("statement timeout")

    conn.rollback.assert_called_once()
    cur.close.assert_called_once()
    pool.putconn.assert_called_once_with(conn, close=False)


def test_closed_connection_skips_rollback_and_preserves_error(monkeypatch):
    conn, cur = _make_fake_conn(closed=2)
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with (
        pytest.raises(psycopg2.OperationalError, match="server closed"),
        cp.get_db_cursor(),
    ):
        raise psycopg2.OperationalError("server closed")

    conn.rollback.assert_not_called()
    cur.close.assert_called_once()
    pool.putconn.assert_called_once_with(conn, close=True)


def test_failed_rollback_discards_connection_and_preserves_original_error(monkeypatch):
    conn, cur = _make_fake_conn(closed=0)
    conn.rollback.side_effect = psycopg2.OperationalError("connection lost")
    cur.close.side_effect = psycopg2.InterfaceError("cursor already closed")
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with pytest.raises(ValueError, match="original"), cp.get_db_cursor():
        raise ValueError("original")

    pool.putconn.assert_called_once_with(conn, close=True)


def test_cursor_creation_failure_skips_cursor_close_and_discards(monkeypatch):
    conn, cur = _make_fake_conn(closed=2)
    conn.cursor.side_effect = psycopg2.InterfaceError("connection already closed")
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with (
        pytest.raises(psycopg2.InterfaceError, match="connection already closed"),
        cp.get_db_cursor(),
    ):
        pass

    conn.rollback.assert_not_called()
    cur.close.assert_not_called()
    pool.putconn.assert_called_once_with(conn, close=True)


def test_commit_failure_on_closed_connection_preserves_error(monkeypatch):
    conn, cur = _make_fake_conn(closed=0)

    def fail_commit() -> None:
        conn.closed = 2
        raise psycopg2.OperationalError("server closed during commit")

    conn.commit.side_effect = fail_commit
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with (
        pytest.raises(psycopg2.OperationalError, match="server closed during commit"),
        cp.get_db_cursor(commit=True),
    ):
        pass

    conn.rollback.assert_not_called()
    cur.close.assert_called_once()
    pool.putconn.assert_called_once_with(conn, close=True)


def test_connection_closed_without_exception_still_discarded(monkeypatch):
    conn, cur = _make_fake_conn(closed=0)
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with cp.get_db_cursor():
        conn.closed = 2

    conn.rollback.assert_not_called()
    cur.close.assert_called_once()
    pool.putconn.assert_called_once_with(conn, close=True)
