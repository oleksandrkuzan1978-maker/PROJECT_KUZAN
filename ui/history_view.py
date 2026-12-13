"""Display search history in the console.

This module retrieves popular and recent searches from MongoDB,
formats the documents and displays them. It logs
document structure errors and presents them
in plain language.
"""
import logging
from colorama import Fore, Style

from utils.logger_config import funclog
from database.mongo_history_write import (get_top_queries, get_last_queries)

logger = logging.getLogger(__name__)


def _format_query(index: int, query_data: dict) -> str:
    """Format a search for display."""
    if query_data["search_type"] == "by_name":
        return (
            f"{index}. Search keyword: "
            f"{query_data['query']['keyword']}"
        )

    return (
        f"{index}. Genre: {query_data['query']['genre']}, "
        f"years: {query_data['query']['years']}"
    )


def _handle_invalid_history_data() -> None:
    logger.exception("Invalid history document format in MongoDB")
    print(Fore.RED + "The search history contains incorrect data.")


@funclog
def output_top_queries() -> None:
    """Display the most popular searches."""

    queries = get_top_queries()

    print(Fore.YELLOW + "========== Top queries ==========" + Style.RESET_ALL + Fore.WHITE)

    try:
        for i, q in enumerate(queries, start=1):
            print(_format_query(i, q))
            print(f"   Number of requests: {q['count']}\n")

    except (KeyError, TypeError):
        _handle_invalid_history_data()


@funclog
def output_last_queries() -> None:
    """Display the most recent searches."""

    queries = get_last_queries()

    print(Fore.YELLOW + "========== Recent queries ==========" + Style.RESET_ALL + Fore.WHITE)

    try:

        for i, q in enumerate(queries, start=1):
            print(_format_query(i, q))
            print(
                "   Request date: "
                f"{q['created_at'].strftime('%Y-%m-%d %H:%M:%S')}\n"
            )

    except (KeyError, TypeError, AttributeError):
        _handle_invalid_history_data()
