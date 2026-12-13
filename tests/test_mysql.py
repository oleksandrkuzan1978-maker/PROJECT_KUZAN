"""Optional live connection test for MySQL.

To enable it, set ``RUN_MYSQL_TESTS=1`` and run:

    python -m pytest tests/test_mysql.py -v
"""

import os

import pytest

from database.connection import get_connection


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_MYSQL_TESTS") != "1",
    reason="Requires RUN_MYSQL_TESTS=1",
)


def test_mysql_connection() -> None:
    """Open and close a connection to MySQL."""

    connection = get_connection()

    try:
        assert connection.is_connected()
    finally:
        connection.close()
