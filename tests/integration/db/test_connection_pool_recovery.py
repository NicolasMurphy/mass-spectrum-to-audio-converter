import psycopg2
import pytest

from db import get_db_cursor, init_pool


def test_terminated_backend_preserves_error_and_pool_recovers():
    init_pool()

    # Keep killer checked out so it can't be reused for the recovery query
    with get_db_cursor() as killer:
        with pytest.raises(psycopg2.OperationalError), get_db_cursor() as cur:
            pid = cur.connection.info.backend_pid
            killer.execute("SELECT pg_terminate_backend(%s, 5000)", (pid,))
            cur.execute("SELECT 1")

        with get_db_cursor() as cur:
            cur.execute("SELECT 1")
            assert cur.fetchone() == (1,)
