"""
Entry point for the movie search console application.

This module configures logging, starts the user interface
and handles any uncaught exceptions.
"""
import logging
import sys

import mysql.connector

from utils.logger_config import setup_logging

setup_logging()
from ui.console import get_user_input
from ui.pagination import clear_screen
from utils.exceptions import ServiceUnavailableError
from database.mongo_connection import (
    close_mongo_connections,
    open_mongo_connections,
)
from config.local_settings import dbconfig


logger = logging.getLogger(__name__)  # Create a logger named "main".


# Get the logger for this module
def main() -> None:
    # Read the database name from the settings dictionary
    db_name = dbconfig.get("database", "unknown")  # The default value is "unknown"
    logger.info(f"=== Starting {db_name} Film Search ===")

    clear_screen()

    try:
        open_mongo_connections()
        get_user_input()

        logger.info("=== All queries completed successfully ===")

    except ServiceUnavailableError as error:
        logger.exception(
            "The application cannot reach service %s",
            error.service,
        )
        print(
            f"{error.service} is unavailable. "
            "Check your network connection and try again."
        )
        sys.exit(1)

    except mysql.connector.ProgrammingError:
        logger.exception(
            "Application stopped due to an SQL query error"
        )
        print("Internal application error.")
        sys.exit(1)

    except mysql.connector.Error:
        logger.exception("Application stopped due to a database error")
        print("Database error.")
        sys.exit(1)

    except (KeyboardInterrupt, EOFError):
        logger.info("Application stopped by the user")
        print("\nThe application has finished running.")

    except Exception:
        logger.critical(
            "Unhandled exception reached main().",
            exc_info=True
        )
        print("A critical error has occurred.")
        sys.exit(1)
    else:
        logger.info("Shutting down")

    finally:
        close_mongo_connections()


if __name__ == "__main__":
    main()
