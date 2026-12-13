"""Read and validate user input.

This module reads commands, nonempty text, integers
year ranges and genre choices from a previously loaded list.
Enter ``q`` at a command prompt to exit.
"""

from colorama import Fore, Style
from database.film_service import get_release_year_category

def input_any(prompt: str) -> str:
    """Prompt for nonempty text and handle the exit command."""
    while True:
        value = input(prompt).strip().lower()

        if value == "q":
            print(Fore.CYAN + "\nExit the program.\n")
            raise SystemExit()
        elif value:
            return value

        print(Fore.RED + "\nThe value must not be empty.")


def input_number(message: str) -> int:
    """Prompt for an integer."""
    while True:
        value = input_any(message)

        if value.isdigit():
            return int(value)

        print(Fore.RED + "\nEnter a number.")


def input_year_range(genre: str, genre_id: int) -> tuple[int, int] | None:
    """Read and validate a year range."""
    print(Fore.CYAN + "\nGenre:" + Style.RESET_ALL + Fore.WHITE, genre)
    year_min, year_max = get_release_year_category(genre_id)
    print(f"\nYear range for the selected genre: " + Fore.YELLOW +
          f"{year_min}-{year_max}\n"
          + Style.RESET_ALL + Fore.WHITE)

    while True:
        year_from = input_number("\nEnter the start year of the range (4 digits): ")
        if len(str(year_from)) != 4:
            print(Fore.RED + "\n\tInvalid year input")
            continue
        year_to = input_number("Enter the end year of the range (4 digits): ")

        if len(str(year_to)) == 4 and year_from <= year_to:
            return year_from, year_to

        print(Fore.RED + "\n\tInvalid year input")


def select_genre(rows: list[tuple], ) -> tuple[int, str]:
    """
    Prompt for a genre from the previously loaded list.

    Returns:
        Tuple (genre_id, genre_name).
    """

    while True:
        genre_id = input_number(
            Fore.GREEN
            + "\nEnter the genre number: "
            + Style.RESET_ALL
            + Fore.WHITE
        )

        genre_name = next((name for current_id, name in rows
                           if current_id == genre_id), None, )

        if genre_name is not None:
            return genre_id, genre_name

        print(
            Fore.RED
            + "\nThe selected genre is not in the list.\n"
        )
