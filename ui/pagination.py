"""Display paginated search results in the console.

This module loads pages using the supplied fetch function
caches previously viewed pages and displays results
in a table. It also handles page navigation,
returning to search or the main menu and exiting.
"""

import logging
from typing import Any, TypeAlias
from textwrap import shorten
from collections.abc import Callable

from colorama import Fore, Style
from tabulate import tabulate

from ui.input_helpers import input_any
from utils.logger_config import funclog

QueryResult: TypeAlias = tuple[
    list[tuple[Any, ...]],
    list[str],
]

PageFetcher: TypeAlias = Callable[..., QueryResult]

logger = logging.getLogger(__name__)

PAGE_SIZE = 10


def clear_screen() -> None:
    """Clear the terminal screen."""

    print("\033[2J\033[3J\033[H", end="", flush=True)


@funclog
def get_navigation(pages: int) -> tuple[str, None | int] | None:
    """
       Prompt for a navigation command.

       Move forward or back, open a page by
       number, start another search or quit.
       Prompt again after invalid input.

       Args:
           pages: Total number of available pages.

       Returns:
           Tuple (action, value), where action is one of:

           - "next" — next page;
           - "prev" — previous page;
           - "goto" — open page value;
           - "search" — start a new search;
           - "menu", None — return to the main menu;
           - "exit" — exit the application.

           For all actions except "goto", value is None.
       """
    while True:

        print(
            "\nPress "
            + Fore.YELLOW + "[n]"
            + Style.RESET_ALL + Fore.WHITE + " — next, "
            + Fore.YELLOW + "[p]"
            + Style.RESET_ALL + Fore.WHITE + " — back, "
            + Fore.YELLOW + "[f]"
            + Style.RESET_ALL + Fore.WHITE + " — change search, "
            + Fore.YELLOW + "[m]"
            + Style.RESET_ALL + Fore.WHITE + " — main menu, "
            + Fore.YELLOW + "[q]"
            + Style.RESET_ALL + Fore.WHITE
            + " — Exit or enter page number: ",
            end="",
        )

        command = input_any("")

        clear_screen()

        if command == "n":
            return "next", None

        if command == "p":
            return "prev", None

        if command == "f":
            return "search", None

        if command == "m":
            return "menu", None

        if command == "q":
            return "exit", None

        if command.isdigit():
            page = int(command)

            if 1 <= page <= pages:
                return "goto", page

            print(Fore.RED + f"\n\tPage {page} not found.")
            continue

        print(Fore.RED + "\n\tInvalid value entered.")


@funclog
def show_paginated_results(
        fetch_function: PageFetcher,
        fetch_args: tuple[str | int, ...],
        *,
        total: int,
        title: str,
        genre: str | None = None,
) -> str:
    """Display search results with page navigation.

        Calculate the offset for each new page and call the fetch
        function with fixed arguments, page size and offset.
        Cache results locally so revisiting a page
        does not trigger another query.

        Moving forward from the last page opens the first
        Moving back from the first page opens the last.

        Args:
            fetch_function:
                Function that fetches one page of results. After
                the arguments in ``fetch_args``, it must accept
                ``limit`` and ``offset``.
            fetch_args:
                Fixed positional arguments for the fetch function
                excluding ``limit`` and ``offset``.
            total:
                Total number of matching movies.
            title:
                Heading displayed above the results table.
            genre:
                Name of the selected genre. For title searches
                this is ``None``.

        Returns:
            String identifying the selected action:

            - ``"search"`` — change search parameters;
            - ``"menu"`` — return to the main menu;
            - ``"exit"`` — exit the application.
        """

    page_cache = {}  # Cache viewed pages (reduce SQL queries during pagination)

    pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    page = 1

    while True:

        clear_screen()

        print(Fore.YELLOW + title)
        offset = (page - 1) * PAGE_SIZE
        if page not in page_cache:
            # Cache result pages
            page_cache[page] = fetch_function(*fetch_args, PAGE_SIZE, offset)
        rows, headers = page_cache[page]

        print(tabulate(rows, headers=headers, tablefmt="psql"))
        print()
        if genre is not None:
            print(Fore.CYAN + "Genre:" + Style.RESET_ALL + Fore.WHITE, genre)
        print(f"\nMovie(s) found: {total} ")
        print(f"Page {page} of {pages}")

        logger.debug(
            "Displayed results page: "
            "page=%d, pages=%d, rows=%d, offset=%d",
            page,
            pages,
            len(rows),
            offset,
        )

        action, value = get_navigation(pages)

        logger.debug(
            "Received navigation command: action=%s, value=%s",
            action,
            value,
        )

        if action == "next":
            page = page + 1 if page < pages else 1

        elif action == "prev":
            page = page - 1 if page > 1 else pages

        elif action == "goto":
            page = value

        elif action == "search":
            return "search"

        elif action == "menu":
            return "menu"

        elif action == "exit":
            print(
                Fore.CYAN
                + "\nThank you for using the program!\n"
            )
            return "exit"

