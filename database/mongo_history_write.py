"""
Store and retrieve search history in MongoDB.

This module saves search parameters and returns
the most popular and most recent searches.
MongoDB errors propagate to the caller.
"""

import logging
from datetime import datetime

from database.mongo_connection import (
    get_read_collection,
    get_write_collections,
    mongo_errors,
)

logger = logging.getLogger(__name__)


# Save SQL search results to MongoDB
@mongo_errors
def save_query(*args) -> None:
    """
    Save a search to MongoDB.
  Args:
        search_type:
            Search type, such as ``by_name`` or
            ``by_genre_years``.
        query:
            Search parameters as a dictionary.
        total:
            Number of matching movies.
    """

    search_type, query, total = args

    document = {
        "search_type": search_type,
        "query": query,
        "results_count": total,
        "created_at": datetime.now(),
    }

    collections = get_write_collections()

    for collection in collections:
        collection.insert_one(document)

    if collections:
        logger.info("Search saved to MongoDB")
    else:
        logger.info("Search history disabled in settings")


"""************************ Retrieve searches ***************************"""


@mongo_errors
def get_top_queries(limit: int = 5):
    """Return the most popular searches."""

    collection = get_read_collection()

    if collection is None:
        return []

    return list(
        collection.aggregate([
            {"$group": {"_id": {"search_type": "$search_type",
                                "query": "$query"},
                        "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": limit},
            {
                "$project": {
                    "_id": 0,
                    "search_type": "$_id.search_type",
                    "query": "$_id.query",
                    "count": 1,
                }
            }
        ]))


@mongo_errors
def get_last_queries(limit: int = 5):
    """Return the most recent distinct searches."""

    collection = get_read_collection()

    if collection is None:
        return []

    return list(
        collection.aggregate([
            # Newest searches first
            {
                "$sort": {
                    "created_at": -1,
                }
            },

            # Group identical searches
            {
                "$group": {
                    "_id": "$query",
                    "search_type": {"$first": "$search_type"},
                    "query": {"$first": "$query"},
                    "created_at": {"$first": "$created_at"},
                }
            },

            # Grouping can change the order,
            # so sort again
            {
                "$sort": {
                    "created_at": -1,
                }
            },

            # Take the five most recent distinct searches
            {
                "$limit": limit,
            },

            # Exclude the internal field _id
            {
                "$project": {
                    "_id": 0,
                    "search_type": 1,
                    "query": 1,
                    "created_at": 1,
                }
            },
        ])
    )
