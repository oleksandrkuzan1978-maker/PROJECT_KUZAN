"""
Run parameterized SELECT queries in MySQL.

This module provides a function that runs
the supplied query using an open cursor and returns
the rows along with their column names.
"""

from typing import Any
import logging

from mysql.connector.cursor import MySQLCursorAbstract
from utils.logger_config import funclog

logger = logging.getLogger(__name__)  # Create a logger named "executor".


@funclog
def execute_query(
        cursor: MySQLCursorAbstract,
        query: str,
        *params: Any,
) -> tuple[list[tuple[Any, ...]], list[str]]:
    """
        Run a parameterized SELECT query.

        Args:
            cursor:
                Open cursor for MySQL.
            query:
                SQL query with placeholders in the format used by MySQL.
            *params:
                Query parameter values.

        Returns:
            A tuple containing the list of rows and the list of
            column names.

        Raises:
            mysql.connector.Error:
                If the query fails or the results cannot be retrieved.
        """

    logger.debug(
        "Running SQL query: operation=%s, params_count=%d",
        query.lstrip().split(maxsplit=1)[0].upper(),
        len(params), )

    cursor.execute(query, params)  # Run the query and keep the results in the cursor

    rows = cursor.fetchall()  # Fetch all rows from the cursor.
    # List of tuples, one per row
    headers = [col[0] for col in cursor.description or ()]  # - Column headers

    logger.debug(
        "SQL query completed: rows=%d, columns=%d",
        len(rows),
        len(headers),
    )
    return rows, headers
