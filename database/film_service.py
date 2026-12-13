"""
Movie search services.

This module exposes search functions to the user interface
and handles SQL queries, connection management
and fetching results from the cursor.
"""

from typing import Any, TypeAlias

from database.connection import get_connection
from database.executor import execute_query
from utils.logger_config import funclog
from database.queries import (
    GENRES_TOTAL,
    GET_BY_GENRES_AND_YEARS,
    GET_BY_NAME,
    GET_GENRES,
    GET_RELEASE_YEAR_RANGE,
    GET_RELEASE_YEAR_CATEGORY,
    NAME_TOTAL,
)

QueryResult: TypeAlias = tuple[
    list[tuple[Any, ...]],
    list[str],
]


# Private connection helper
@funclog
def _execute(query: str, *params: Any) -> QueryResult:
    """Run a SELECT query and return rows with column headers."""

    with get_connection() as connection:
        with connection.cursor() as  cursor:

            return execute_query(
                                cursor,
                                query,
                                *params)


def _get_count(
    query: str,
    *params: Any,
) -> int:
    """Return COUNT(*) from the supplied query."""

    rows, _ = _execute(query, *params)

    return rows[0][0]


def get_genres() -> QueryResult:
    """Return the list of genres."""

    return _execute(GET_GENRES)


def count_films_by_name(name: str) -> int:
    """Count movies matching the title."""

    name_pattern = f"%{name}%"

    return _get_count(NAME_TOTAL, name_pattern)

@funclog
def get_films_by_name(
    name: str,
    limit: int,
    offset: int,
) -> QueryResult:
    """Return a page of movies matching the title."""

    name_pattern = f"%{name}%"

    return _execute(
        GET_BY_NAME,
        name_pattern,
        limit,
        offset,
    )


def count_films_by_genre(
    genre_id: int,
    year_from: int,
    year_to: int,
) -> int:
    """Count movies by genre and year range."""

    return _get_count(
        GENRES_TOTAL,
        genre_id,
        year_from,
        year_to,
    )

@funclog
def get_films_by_genre(
    genre_id: int,
    year_from: int,
    year_to: int,
    limit: int,
    offset: int,
) -> QueryResult:
    """Return a page of movies by genre and year range."""

    return _execute(
        GET_BY_GENRES_AND_YEARS,
        genre_id,
        year_from,
        year_to,
        limit,
        offset,
    )

def get_release_year_range() -> tuple[int, int]:
    """Return the earliest and latest release years."""

    rows, _ = _execute(GET_RELEASE_YEAR_RANGE)
    min_year, max_year = rows[0]

    return min_year, max_year


def get_release_year_category(genre_id: int) -> tuple[int, int]:
    """Return the earliest and latest release years for a genre."""

    rows, _ = _execute(GET_RELEASE_YEAR_CATEGORY, genre_id)
    year_min, year_max = rows[0]

    return year_min, year_max

