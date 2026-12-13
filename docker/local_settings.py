"""
Database configuration for Docker environments.
"""
import os
from urllib.parse import quote_plus

from config.local_settings import dbconfig, MONGODB_URL_WRITE

# ==========================================
# MySQL configuration
# ==========================================

dbconfig = {
    "host": os.environ["MYSQL_HOST"],
    "port": int(os.environ["MYSQL_PORT"]),
    "user": os.environ["MYSQL_USER"],
    "password": os.environ["MYSQL_PASSWORD"],
    "database": os.environ["MYSQL_DATABASE"],
}

# ==========================================
# MongoDB configuration
# ==========================================

MONGO_USER = quote_plus(os.environ["MONGO_USER"])
MONGO_PASSWORD = quote_plus(os.environ["MONGO_PASSWORD"])

MONGO_HOST = os.environ["MONGO_HOST"]
MONGO_PORT = os.environ["MONGO_PORT"]

MONGO_DATABASE = os.environ["MONGO_DATABASE"]
MONGO_COLLECTION = os.environ["MONGO_COLLECTION"]

MONGODB_URL_WRITE = (f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}"
                     f"@{MONGO_HOST}:{MONGO_PORT}/"
                     f"{MONGO_DATABASE}"
                     f"?authSource={MONGO_DATABASE}")

MONGODB_URL_READ = MONGODB_URL_WRITE

MONGODB_URL_ATLAS = None

# ==========================================
# MongoDB connection switches
# ==========================================

USE_MAIN_MONGODB = True
USE_MONGODB_ATLAS = False