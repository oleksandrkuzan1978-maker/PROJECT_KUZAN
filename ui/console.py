"""Manage the movie search console interface.

This module displays the main menu, runs searches by title
or by genre and year range, and connects the interface
to MySQL and MongoDB.

Separate modules handle input validation
pagination and search history display
within the package :mod:`ui`.
"""

import logging
from collections.abc import Callable

import mysql.connector
from colorama import Fore, Style, init
from pymongo.errors import PyMongoError
from tabulate import tabulate

from config.local_settings import dbconfig
from database.film_service import (
    count_films_by_genre,
    count_films_by_name,
    get_films_by_genre,
    get_films_by_name,
    get_genres,
    get_release_year_category,
    get_release_year_range,
)
from database.mongo_history_write import save_query
from ui.history_view import output_last_queries, output_top_queries
from ui.input_helpers import (
    input_any,
    input_year_range,
    select_genre,
)
from ui.pagination import clear_screen, show_paginated_results
from utils.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)

db_name = dbconfig.get("database", "unknown")  # The default value is "unknown"

logger.info("Starting console interface")

init(autoreset=True)  # Enable colored input


def get_user_input() -> None:
    """
        Run the main console menu.

        Display available actions, read the user command
        and dispatch to the appropriate search or history
        handler. Report MySQL and MongoDB errors
        in plain language.

        Raises:
            SystemExit:
                If the user enters "q".
        """

    logger.info("Starting user input module")

    print(Fore.YELLOW + f"\n=== Application {db_name.upper()} Film Search ===")
    print(Fore.YELLOW + "___ Find movies for every taste ___")

    actions: dict[str, Callable[[], str | None]] = {
        "1": handle_name_search,
        "2": handle_genre_search,
        "3": output_top_queries,
        "4": output_last_queries,
    }

    while True:

        print(Fore.GREEN + "\n==== MOVIE SEARCH DASHBOARD ====")
        print(
            """1 - 🔍  Search by keyword
2 - 🎭  Search by genre and years
3 - ⭐  Show popular searches
4 - 🕒  Show recent searches
q - 🚪   Exit """
        )
        choice = input_any(
            Fore.GREEN
            + "\tMake a choice: "
            + Style.RESET_ALL
            + Fore.WHITE
        )
        clear_screen()  # Clear the screen
        print()
        action = actions.get(choice) # Look up the action for the user command

        if action is None:
            print(
                Fore.RED
                + "\nYou entered an invalid character for the selection.\n"
            )
            continue

        try:

            result = action() # Call the selected function from actions

            if result == "exit":
                return

        except ServiceUnavailableError as error:
            if error.service != "MongoDB":
                logger.exception(
                    "External service unavailable: %s",
                    error.service,
                )
                print(
                    Fore.RED
                    + f"{error.service} is unavailable. Check the connection "
                      "and try again."
                )

        except mysql.connector.ProgrammingError:
            raise

        except mysql.connector.Error:
            logger.exception("Database error in the console interface")
            print(
                Fore.RED
                + "Error accessing the database. Please try again later."
            )

        except PyMongoError:
            print(
                Fore.RED
                + "Failed to retrieve search history from MongoDB."
            )


def save_query_safely(*args) -> None:
    """Save history without interrupting searches if MongoDB fails."""
    try:

        save_query(*args)

    except ServiceUnavailableError:
        logger.exception("MongoDB unavailable. Search history was not saved")
        print(
            Fore.YELLOW
            + "Warning: MongoDB is unavailable. "
              "Search history was not saved."
        )

    except PyMongoError:
        logger.exception("Could not save search history to MongoDB")
        print(
            Fore.YELLOW
            + "Warning: Could not save search history."
        )


def handle_name_search() -> str | None:
    """Run a movie title search.

        Ask for a movie title, count matches,
        save successful search parameters to MongoDB and display
        the matching movies one page at a time.

        Returns:
            Pagination result:

            - ``"search"`` — change the search query;
            - ``"menu"`` — return to the main menu;
            - ``"exit"`` — exit the application;
            - ``None`` — if no movies match.

        Raises:
            ServiceUnavailableError:
                If MySQL is unavailable.
            mysql.connector.Error:
                If another MySQL error occurs.
        """

    logger.info("User selected title search")
    while True:
        name = input_any("\nEnter the movie title: ")

        total = count_films_by_name(name)

        logger.info(
            "Title search completed: total=%d",
            total,
        )
        by_name = {"keyword": f"{name}"}
        save_query_safely("by_name", by_name, total,)

        if total == 0:
            print("\nNo films were found for this query.")
            return None

        title = (
            f"\n========= Displaying movies from DB '{db_name}' by name =========="
        )
        result = show_paginated_results(
            get_films_by_name,
            (name,),
            total=total,
            title=title,
        )
        if result == "search":
            # Repeat the loop and ask for another title
            continue
        if result == "exit":
            return "exit"
        return None # Command "menu"



def display_genres(
        rows: list[tuple],
        headers: list[str],
        min_year: int,
        max_year: int,
) -> None:
    """Display available genres in a table.

    Args:
        rows:
            Rows containing genre IDs and names.
        headers:
            Table column names.
        min_year, max_year:
            Year limits in the database.
    """
    print(Fore.YELLOW + "\n====== List of genres =====")
    print(tabulate(rows, headers=headers, tablefmt="psql"))

    print(
        "\nAvailable year range: "
        + Fore.YELLOW
        + f"{min_year}–{max_year}"
        + Style.RESET_ALL
        + Fore.WHITE
    )


def handle_genre_search() -> str | None:
    """Manage searches by genre and year range.

        Load the genre list from MySQL once and reuse
        it throughout the session. Users can change the years,
        the genre or both without reloading the list.

        For each set of parameters, count the
        matches, save successful searches and display
        the results one page at a time.

        Returns:
            ``"exit"``, if the user exits the application, or
            ``None`` when returning to the main menu.

        Raises:
            ServiceUnavailableError:
                If MySQL is unavailable.
            mysql.connector.Error:
                If another MySQL error occurs.
        """
    logger.info("User selected genre and year search")

    # Load the genre list only once for this menu
    rows, headers = get_genres()

    min_year, max_year = get_release_year_range()

    display_genres(
        rows,
        headers,
        min_year,
        max_year,
    )

    genre_id, genre = select_genre(rows)
    year_from, year_to = input_year_range(genre, genre_id)

    while True:
        genre_min_year, genre_max_year = (
            get_release_year_category(genre_id)
        )

        years_overlap = not (
            year_to < genre_min_year
            or year_from > genre_max_year
        )

        if years_overlap:
            search_year_from = max(year_from, genre_min_year)
            search_year_to = min(year_to, genre_max_year)

            total = count_films_by_genre(
                genre_id,
                search_year_from,
                search_year_to,
            )
        else:
            search_year_from = year_from
            search_year_to = year_to
            total = 0

        logger.info(
            "Genre and year search completed: "
            "genre_id=%d, years=%d-%d, total=%d",
            genre_id,
            year_from,
            year_to,
            total,
        )

        if year_from == year_to:
            history_query = {"genre": f"{genre}", "years": f"{year_from}"}
        else:
            history_query = {"genre": f"{genre}", "years": f"{year_from}-{year_to}"}

        save_query_safely(
            "by_genre_years",
            history_query, total,
        )

        if total == 0:
            print(
                Fore.RED
                + "\nNo films were found matching the specified parameters."
            )
        else:
            title = (
                f"\n========= Movies from DB '{db_name}' "
                f"by genre and year ========="
            )

            result = show_paginated_results(
                get_films_by_genre,
                (
                    genre_id,
                    search_year_from,
                    search_year_to,
                ),
                total=total,
                title=title,
                genre=genre,
            )

            if result == "exit":
                return "exit"

            if result == "menu":
                return None

        while True:
            command = input_any(
                Fore.GREEN
                + "\n[y] — change the years, "
                  "[g] — change genre, "
                  "[a] — change genre and years, "
                  "[m] — main menu, "
                  "[q] — exit: "
                + Style.RESET_ALL
                + Fore.WHITE
            )

            if command == "y":
                year_from, year_to = input_year_range(genre, genre_id)
                break

            if command == "g":
                display_genres(
                    rows,
                    headers,
                    min_year,
                    max_year,
                )

                genre_id, genre = select_genre(rows)
                break

            if command == "a":
                display_genres(
                    rows,
                    headers,
                    min_year,
                    max_year,
                )

                genre_id, genre = select_genre(rows)
                year_from, year_to = input_year_range(genre, genre_id)
                break

            if command == "m":
                return None

            print(
                Fore.RED
                + "\nUnknown command."
            )
