from unittest.mock import MagicMock

import psycopg2
import pytest

from db import connection_pool as cp


@pytest.mark.parametrize(
    "rollback_error", [None, psycopg2.OperationalError("connection lost")]
)
def test_error_is_preserved_and_connection_returned(monkeypatch, rollback_error):
    conn = MagicMock()
    conn.rollback.side_effect = rollback_error
    pool = MagicMock()
    pool.getconn.return_value = conn
    monkeypatch.setattr(cp, "connection_pool", pool)

    with pytest.raises(ValueError, match="original"), cp.get_db_cursor():
        raise ValueError("original")

    conn.rollback.assert_called_once()
    pool.putconn.assert_called_once_with(conn)
