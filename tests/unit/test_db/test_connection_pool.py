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


@pytest.mark.parametrize(
    "exc_cls",
    [psycopg2.OperationalError, psycopg2.InterfaceError],
)
def test_connection_error_discards_connection(monkeypatch, exc_cls):
    conn, cur = _make_fake_conn(closed=0)
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with pytest.raises(exc_cls, match="server closed"), cp.get_db_cursor():
        raise exc_cls("server closed")

    cur.close.assert_called_once()
    pool.putconn.assert_called_once_with(conn, close=True)


def test_already_closed_connection_skips_rollback_and_discards(monkeypatch):
    conn, cur = _make_fake_conn(closed=1)
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with pytest.raises(RuntimeError, match="boom"), cp.get_db_cursor():
        raise RuntimeError("boom")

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
