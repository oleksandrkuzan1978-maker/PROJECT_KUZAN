"""FastAPI web interface for movie search."""
# Run in development: python -m uvicorn app:app --reload
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import mysql.connector
from fastapi.exceptions import RequestValidationError
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pymongo.errors import PyMongoError

from database.film_service import (
    count_films_by_genre,
    count_films_by_name,
    get_films_by_genre,
    get_films_by_name,
    get_genres,
    get_release_year_category,
    get_release_year_range,
)
from database.mongo_connection import (
    close_mongo_connections,
    open_mongo_connections,
)
from database.mongo_history_write import (
    get_last_queries,
    get_top_queries,
    save_query,
)
from utils.exceptions import ServiceUnavailableError

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"

PAGE_SIZE = 10

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Manage MongoDB clients for the lifetime of the web application."""

    try:
        open_mongo_connections()
        yield
    finally:
        close_mongo_connections()


app = FastAPI(
    title="Sakila Movie Search",
    description="Searching for films in the Sakila database",
    lifespan=lifespan,
)

templates = Jinja2Templates(directory=TEMPLATES_DIR)


def render_error_page(
    request: Request,
    *,
    status_code: int,
    title: str,
    message: str,
):
    """Render an HTML error page."""

    return templates.TemplateResponse(
        request=request,
        name="error.html",
        context={
            "status_code": status_code,
            "error_title": title,
            "error_message": message,
        },
        status_code=status_code,
    )


@app.exception_handler(HTTPException)
def handle_http_exception(
    request: Request,
    exception: HTTPException,
):
    """Display HTTP request errors."""

    return render_error_page(
        request,
        status_code=exception.status_code,
        title="Request error",
        message=str(exception.detail),
    )


@app.exception_handler(RequestValidationError)
def handle_validation_error(
    request: Request,
    exception: RequestValidationError,
):
    """Handle invalid parameter types and values."""

    logger.warning(
        "Invalid web request parameters: %s",
        exception.errors(),
    )

    return render_error_page(
        request,
        status_code=422,
        title="Invalid parameters",
        message=(
            "Check your entries and try again."
        ),
    )


@app.exception_handler(ServiceUnavailableError)
def handle_service_unavailable(
    request: Request,
    exception: ServiceUnavailableError,
):
    """Handle outages of MySQL or MongoDB."""

    logger.error(
        "External service unavailable: %s",
        exception.service,
    )

    return render_error_page(
        request,
        status_code=503,
        title="Service temporarily unavailable",
        message=(
            f"Could not reach "
            f"{exception.service}. Please try again later."
        ),
    )


@app.exception_handler(mysql.connector.Error)
def handle_mysql_error(
    request: Request,
    exception: mysql.connector.Error,
):
    """Handle errors during MySQL operations."""

    logger.error(
        "MySQL error in the web application: %s",
        exception,
    )

    return render_error_page(
        request,
        status_code=500,
        title="Database error",
        message=(
            "Could not query the movie database."
        ),
    )


@app.exception_handler(PyMongoError)
def handle_mongodb_error(
    request: Request,
    exception: PyMongoError,
):
    """Handle history read errors from MongoDB."""

    logger.error(
        "MongoDB error in the web application: %s",
        exception,
    )

    return render_error_page(
        request,
        status_code=503,
        title="Search history temporarily unavailable",
        message=(
            "Could not retrieve search history."
        ),
    )


def save_query_safely(*args) -> None:
    """Save history and allow searches to continue if MongoDB fails."""

    try:
        save_query(*args)
    except (ServiceUnavailableError, PyMongoError):
        logger.exception("Could not save search history")


def format_genre_history_query(
        genre: str,
        year_from: int,
        year_to: int,
) -> dict[str, str]:
    """Describe a genre and year search for the search history.

        Use a single year if both endpoints match.
        Otherwise include both the start and end years.

        Args:
            genre:
                Selected genre name.
            year_from:
                Start year.
            year_to:
                End year.

        Returns:
            Dictionary containing the genre name and selected period.
        """

    if year_from == year_to:
        years = str(year_from)
    else:
        years = f"{year_from}-{year_to}"

    return {
        "genre": genre,
        "years": years,
    }


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Render the home page with search options."""

    genre_rows, _ = get_genres()
    min_year, max_year = get_release_year_range()

    genres = [
        {
            "id": genre_id,
            "name": genre_name,
        }
        for genre_id, genre_name in genre_rows
    ]

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "genres": genres,
            "min_year": min_year,
            "max_year": max_year,
        },
    )


@app.get("/genres/{genre_id}/year-range")
def genre_year_range(
    genre_id: int,
) -> dict[str, int]:
    """Return the available year range for the selected genre."""

    min_year, max_year = get_release_year_category(genre_id)

    if min_year is None or max_year is None:
        raise HTTPException(
            status_code=404,
            detail="No movies found for the selected genre.",
        )

    return {
        "min_year": min_year,
        "max_year": max_year,
    }


@app.get("/search", response_class=HTMLResponse)
def search(
    request: Request,
    search_type: Literal["name", "genre_years"],
    title: str = "",
    genre_id: int | None = Query(default=None, ge=1),
    year_from: str | None = None,
    year_to: str | None = None,
    page: int = Query(default=1, ge=1),
):
    """Run a search and display a page of results."""

    if search_type == "name":
        title = title.strip()

        if not title:
            raise HTTPException(
                status_code=400,
                detail="Enter a movie title.",
            )

        total = count_films_by_name(title)
        offset = (page - 1) * PAGE_SIZE

        rows, headers = get_films_by_name(
            title,
            PAGE_SIZE,
            offset,
        )

        search_description = f"By title: {title}"
        pagination_params = {
            "search_type": search_type,
            "title": title,
        }

        if page == 1:
            history_query = {
                "keyword": title,
            }
            save_query_safely(
                "by_name",
                history_query,
                total,
            )

    elif search_type == "genre_years":
        if (
                genre_id is None
                or year_from is None
                or year_to is None
        ):
            raise HTTPException(
                status_code=400,
                detail="Select a genre and enter a year range.",
            )

        year_from = year_from.strip()
        year_to = year_to.strip()

        if not (
                year_from.isdigit()
                and year_to.isdigit()
                and len(year_from) == 4
                and len(year_to) == 4
        ):
            raise HTTPException(
                status_code=400,
                detail="Each year must contain exactly four digits.",
            )

        requested_year_from = int(year_from)
        requested_year_to = int(year_to)

        if requested_year_from > requested_year_to:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Start year must be less than or equal to end year."
                ),
            )

        min_year, max_year = get_release_year_category(genre_id)

        if min_year is None or max_year is None:
            raise HTTPException(
                status_code=400,
                detail="No movies found for the selected genre.",
            )

        years_overlap = not (
            requested_year_to < min_year
            or requested_year_from > max_year
        )

        if years_overlap:
            search_year_from = max(requested_year_from, min_year)
            search_year_to = min(requested_year_to, max_year)

        genre_rows, _ = get_genres()
        genres = dict(genre_rows)
        genre = genres.get(genre_id)

        if genre is None:
            raise HTTPException(
                status_code=400,
                detail="The selected genre does not exist.",
            )

        if years_overlap:
            total = count_films_by_genre(
                genre_id,
                search_year_from,
                search_year_to,
            )

            offset = (page - 1) * PAGE_SIZE

            rows, headers = get_films_by_genre(
                genre_id,
                search_year_from,
                search_year_to,
                PAGE_SIZE,
                offset,
            )
        else:
            total = 0
            rows = []
            headers = []

        history_query = format_genre_history_query(
            genre,
            requested_year_from,
            requested_year_to,
        )

        search_description = (
            f"Genre: {history_query['genre']}, "
            f"years: {history_query['years']}"
        )
        pagination_params = {
            "search_type": search_type,
            "genre_id": genre_id,
            "year_from": requested_year_from,
            "year_to": requested_year_to,
        }

        if page == 1:
            save_query_safely(
                "by_genre_years",
                history_query,
                total,
            )

    total_pages = max(
        1,
        (total + PAGE_SIZE - 1) // PAGE_SIZE,
    )

    if page > total_pages:
        raise HTTPException(
            status_code=404,
            detail="Results page not found.",
        )

    previous_url = None
    next_url = None

    if page > 1:
        previous_url = request.url.include_query_params(
            page=page - 1
        )

    if page < total_pages:
        next_url = request.url.include_query_params(
            page=page + 1
        )

    return templates.TemplateResponse(
        request=request,
        name="results.html",
        context={
            "rows": rows,
            "headers": headers,
            "search_description": search_description,
            "total": total,
            "page": page,
            "total_pages": total_pages,
            "previous_url": previous_url,
            "next_url": next_url,
            "pagination_params": pagination_params,
        },
    )


@app.get("/popular", response_class=HTMLResponse)
def popular_queries(request: Request):
    """Show the five most popular searches."""

    queries = get_top_queries(limit=5)

    popular = [
        {
            "search_type": document["search_type"],
            "query": document["query"],
            "count": document["count"],
        }
        for document in queries
    ]

    return templates.TemplateResponse(
        request=request,
        name="popular_queries.html",
        context={
            "queries": popular,
        },
    )


@app.get("/recent", response_class=HTMLResponse)
def recent_queries(request: Request):
    """Show the five most recent searches."""

    queries = get_last_queries(limit=5)

    recent = [
        {
            "search_type": document["search_type"],
            "query": document["query"],
            "created_at": document["created_at"].strftime(
                "%d.%m.%Y %H:%M:%S"
            ),
        }
        for document in queries
    ]

    return templates.TemplateResponse(
        request=request,
        name="recent_queries.html",
        context={
            "queries": recent,
        },
    )
