"""Optional integration tests against a live instance of MongoDB.

These tests are skipped by default. To enable them, set the environment
variable ``RUN_MONGO_TESTS=1`` and run:

    python -m pytest tests/test_mongo.py -v
"""

import os

import pytest
from pymongo import MongoClient

from config.local_settings import MONGODB_URL_WRITE
from database.mongo_connection import DB_NAME


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_MONGO_TESTS") != "1",
    reason="Requires RUN_MONGO_TESTS=1",
)

TEST_COLLECTION_NAME = "connection_test"

def test_mongodb_connection() -> None:
    """Check availability of the configured server for MongoDB."""

    with MongoClient(
        MONGODB_URL_WRITE,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
    ) as client:
        result = client.admin.command("ping")

    assert result["ok"] == 1.0


def test_mongodb_write_access() -> None:
    """Test writes and remove the test document."""

    document = {
        "test": "connection",
    }

    with MongoClient(
        MONGODB_URL_WRITE,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
    ) as client:
        collection = client[DB_NAME][TEST_COLLECTION_NAME]
        inserted_id = None

        try:
            result = collection.insert_one(document)
            inserted_id = result.inserted_id
            saved_document = collection.find_one({"_id": inserted_id})

            assert saved_document is not None
            assert saved_document["test"] == "connection"
        finally:
            if inserted_id is not None:
                collection.delete_one({"_id": inserted_id})
