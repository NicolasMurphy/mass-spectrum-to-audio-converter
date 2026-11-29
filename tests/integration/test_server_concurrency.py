import socket
from contextlib import ExitStack

import requests


def test_idle_connections_do_not_block_requests():
    with ExitStack() as stack:
        for _ in range(5):  # more than gunicorn's 4 threads
            stack.enter_context(socket.create_connection(("127.0.0.1", 5000)))

        response = requests.get("http://127.0.0.1:5000/health", timeout=5)

    assert response.status_code == 200
