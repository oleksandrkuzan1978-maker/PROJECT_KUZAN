"""
Create connections to MySQL.

Connection settings are loaded from config.local_settings.
This module does not run SQL queries or handle errors
in the user interface.
"""

import logging

import mysql.connector
from mysql.connector.connection import MySQLConnectionAbstract
from mysql.connector.errors import InterfaceError, OperationalError

from config.local_settings import dbconfig  # Import the connection settings dictionary
from utils.logger_config import funclog
from utils.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)

@funclog
def get_connection() -> MySQLConnectionAbstract: # None | PooledMySQLConnection | MySQLConnectionAbstract
    """Create a connection to MySQL.

       Raises:
           ServiceUnavailableError:
               If the MySQL server is unavailable.
       """

    logger.debug("Connecting to database '%s'.\n"
                 "Using connection settings from local_settings.py."
                 , dbconfig.get("database"))
    try:

        conn = mysql.connector.connect(
            **dbconfig) # Connect to the MySQL server using mysql.connector.

    except (InterfaceError, OperationalError) as error:
        logger.debug(
            "Could not connect to MySQL: %s",
            error,
        )
        raise ServiceUnavailableError("MySQL") from error

    logger.debug("Connected to database '%s'", dbconfig.get("database"))
    return conn  # Connection object (MySQLConnection)
