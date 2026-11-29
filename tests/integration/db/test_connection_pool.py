import psycopg2
import pytest

from db import get_db_cursor, init_pool


def test_terminated_backend_preserves_original_error():
    """Killing a pooled backend should surface the real OperationalError
    rather than masking it with 'connection already closed' during rollback."""
    init_pool()

    with (
        pytest.raises(psycopg2.OperationalError) as exc_info,
        get_db_cursor() as cur,
    ):
        cur.execute("SELECT pg_backend_pid()")
        row = cur.fetchone()
        assert row is not None
        pid = row[0]

        with get_db_cursor() as killer:
            killer.execute("SELECT pg_terminate_backend(%s, 5000)", (pid,))

        cur.execute("SELECT 1")

    assert "connection already closed" not in str(exc_info.value).lower()
