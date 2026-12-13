# Sakila Movie Search

This educational Python application searches the MySQL `sakila` sample database. Two interfaces share the same search logic.

- A console application
- A web application built with FastAPI and Jinja2

MySQL supplies movie data. MongoDB stores search history so users can browse recent and popular searches.

## Docker Desktop quick start

Run these commands in PowerShell from the repository root with Docker Desktop running Linux containers. Docker uses its own MySQL and MongoDB services. The host configuration in `config/local_settings.py` stays outside the image.

1. For a fresh installation, copy `.env.example` to `.env` and set four distinct random passwords. Keep `.env` out of Git. Existing volumes retain their database credentials. Changing the file alone will not rotate them.
2. Run `.\scripts\download_sakila.ps1` if the schema and data files are missing from `docker/mysql/`.
3. Start the stack and check the services.

```powershell
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
```

Open [Movie Search](http://127.0.0.1:8000/) or run `docker compose exec app python main.py` for the console. If the web process restarts, inspect `docker compose logs --tail 50 app`.

### Test the Docker installation

The integration tests write and remove a test document in the configured MongoDB database. Use the local development services.

```powershell
docker compose exec -T -e RUN_MYSQL_TESTS=1 -e RUN_MONGO_TESTS=1 app python -m pytest -q -p no:cacheprovider
```

Search for `academy` and check [Recent searches](http://127.0.0.1:8000/recent). Run `docker compose down` followed by `docker compose up -d --wait` and check that the search remains visible. Keep the named volumes to retain the data.

### Production image

The default Compose build includes the test suite. To build the smaller runtime image separately without replacing any running containers, use `docker build --target production -t kuzan-app:production .`. To select that stage in Compose, set `KUZAN_BUILD_TARGET=production` before rebuilding. Unset the variable and rebuild to restore the development tools.

### GitHub Actions

The workflow checks for tracked credential files, creates temporary passwords, downloads Sakila, runs database tests in the development image and verifies search and history in the production image. The build log reports both image sizes in bytes. It runs on pushes, pull requests and manual dispatch. The credential check runs after checkout, so check staged files locally before pushing.

## Project goals

The project demonstrates how to use Python with two types of databases and multiple user interfaces. It covers modular design, parameterized SQL queries, shared search logic, MySQL and MongoDB connections, pagination, page caching, error handling, logging and automated web route tests.

## Features

- Search by full or partial title or by genre and release year range.
- Validate user input and browse results in pages of 10 movies.
- Cache previously viewed pages in the console.
- Save search history to the primary MongoDB database and optionally to Atlas.
- View the five most popular searches and the five most recent distinct searches.
- Use a color-coded console or responsive HTML pages.
- Display clear messages for MySQL, MongoDB and HTTP errors.
- Log events separately by severity.

## Technology stack

- Python 3.10+
- MySQL with the `sakila` sample database and MySQL Connector/Python
- MongoDB, MongoDB Atlas and PyMongo
- FastAPI, Uvicorn and Jinja2
- Colorama, Colorlog and Tabulate
- Pytest

## Project structure

```text
PROJECT_KUZAN/
├── main.py                       # Console entry point
├── app.py                        # FastAPI application and routes
├── config/
│   └── local_settings.py         # Local connection settings
├── database/
│   ├── connection.py             # MySQL connections
│   ├── executor.py               # SELECT query execution
│   ├── film_service.py           # Movie search operations
│   ├── mongo_connection.py       # MongoDB connections and collections
│   ├── mongo_history_write.py    # MongoDB history reads and writes
│   └── queries.py                # Parameterized SQL queries
├── ui/
│   ├── console.py                # Console menu and searches
│   ├── input_helpers.py          # Input and validation
│   ├── pagination.py             # Pagination and page cache
│   └── history_view.py           # Console history display
├── utils/
│   ├── exceptions.py             # Application exceptions
│   └── logger_config.py          # Logging configuration
├── templates/
│   ├── base.html                 # Shared page layout
│   ├── index.html                # Search form
│   ├── results.html              # Search results
│   ├── popular_queries.html      # Popular searches
│   ├── recent_queries.html       # Recent searches
│   └── error.html                # Error pages
├── tests/
│   ├── test_web.py               # Automated web tests
│   ├── test_connection.py        # Connection checks
│   └── test_mongo.py             # MongoDB diagnostics
└── logs/                          # Local logs
```

### Dependencies

```text
Console: main.py → ui → database → MySQL / MongoDB

Web:     app.py  → database → MySQL / MongoDB
                    ↓
                 templates
```

Both interfaces use the shared `database` layer, which handles all SQL execution.

## How a search works

1. The user enters a title or chooses a genre and a year range.
2. The interface validates the input.
3. `film_service.py` requests the number of matching movies.
4. `executor.py` runs a parameterized SQL query against MySQL.
5. The interface receives one page of results.
6. MongoDB stores the search parameters and result count.
7. The user browses the results and moves between pages.

The application records a search only when loading the first page. Browsing subsequent pages does not inflate popularity counts.

## MySQL

The MySQL `sakila` database is the primary source of movie data.

- `queries.py` defines the SQL queries.
- `connection.py` opens a connection.
- `executor.py` runs queries and returns rows with column headers.
- `film_service.py` exposes operations such as `count_films_by_name()` and `get_films_by_genre()`.

The application passes user input separately from the SQL text to reduce the risk of SQL injection.

## MongoDB

MongoDB stores each search as a document.

```python
{
    "search_type": "by_name",
    "query": {"keyword": "academy"},
    "results_count": 12,
    "created_at": datetime(...),
}
```

The application creates long-lived `MongoClient` instances at startup, reuses their connection pools and closes the clients at shutdown. The console manages this lifecycle with `try/finally` in `main.py`. The web application uses FastAPI's `lifespan`.

`USE_MAIN_MONGODB` and `USE_MONGODB_ATLAS` independently control the primary database and Atlas. The application writes to every enabled database. It reads history from the primary database when enabled and otherwise from Atlas. With both disabled, movie searches still work and history stays empty.

## Web routes

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/` | Search form |
| `GET` | `/search` | Search and paginated results |
| `GET` | `/popular` | Five most popular searches |
| `GET` | `/recent` | Five most recent distinct searches |
| `GET` | `/docs` | Automatically generated FastAPI documentation |

Jinja2 renders HTML pages from Python data. The shared `base.html` template provides navigation, styles and the footer.

## Requirements

1. Python 3.10 or later
2. MySQL with the `sakila` sample database installed
3. MongoDB with read and write access for search history
4. A MongoDB Atlas connection string if writing to Atlas

## Installation

Clone the repository and open the project directory.

```bash
git clone <repository-url>
cd PROJECT_KUZAN
```

Create and activate a virtual environment.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Linux or macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies.

```bash
python -m pip install mysql-connector-python pymongo colorama colorlog tabulate fastapi uvicorn jinja2 pytest httpx
```

## Configuration

Create `config/local_settings.py`.

```python
dbconfig = {
    "host": "localhost",
    "port": 3306,
    "user": "your_mysql_user",
    "password": "your_mysql_password",
    "database": "sakila",
}

MONGODB_URL_WRITE = "mongodb://localhost:27017"
MONGODB_URL_READ = MONGODB_URL_WRITE
MONGODB_URL_ATLAS = "mongodb+srv://user:password@cluster.example.net/"
USE_MAIN_MONGODB = True
USE_MONGODB_ATLAS = True
```

Choose one of four history settings.

```python
# Primary MongoDB and Atlas
USE_MAIN_MONGODB = True
USE_MONGODB_ATLAS = True

# Primary MongoDB only
USE_MAIN_MONGODB = True
USE_MONGODB_ATLAS = False

# Atlas only
USE_MAIN_MONGODB = False
USE_MONGODB_ATLAS = True

# History disabled
USE_MAIN_MONGODB = False
USE_MONGODB_ATLAS = False
```

Restart the application to apply changes. The `DB_NAME` and `COLLECTION_NAME` constants in `database/mongo_connection.py` define the MongoDB database and collection names.

> Keep real passwords and connection strings private. Git ignores `config/` and `logs/`.

## Run the console application

```bash
python main.py
```

The main menu offers movie search and history. Enter `q` to quit and close MongoDB clients.

## Run the web application

```bash
python -m uvicorn app:app --reload
```

Open the following address in a browser.

```text
http://127.0.0.1:8000
```

During development, `--reload` automatically restarts the server after source code changes.

## Testing

Run the main web tests.

```bash
python -m pytest tests/test_web.py -v
```

The tests use FastAPI's `TestClient` and replace external database calls with test doubles. They verify routing, validation, pagination, history records and page rendering independently of MySQL and MongoDB availability.

The tests cover the following scenarios.

- Display genres and year ranges.
- Search by title or by genre and year range.
- Limit years to the available range and reject invalid input.
- Calculate the correct `OFFSET` for each page.
- Show popular and recent searches.
- Open and close MongoDB clients during the web application lifecycle.

`test_connection.py` and `test_mongo.py` include diagnostic checks. Some integration tests require live connections and may modify test data.

## Error handling

- The application converts service outages to `ServiceUnavailableError` and logs MySQL and MongoDB errors.
- The console displays a plain-language message. The web interface renders an HTML error page with the appropriate HTTP status.
- A failed history write leaves the movie search results available.
- The console closes MongoDB clients in `finally` even after an error.

## Logging

The console application creates these logs.

```text
logs/
├── debug.log
├── info.log
└── errors.log
```

Logs provide technical details for troubleshooting while keeping user messages concise.

## Key design decisions

1. **Separation of concerns.** Interfaces handle input and output. The `database` layer manages data access.
2. **Parameterized SQL.** The application binds user values separately from query text.
3. **One MongoClient per address.** Each client reuses its connection pool throughout the session.
4. **Resource cleanup.** The console uses `finally` and the web application uses FastAPI's `lifespan` to close clients.
5. **Independent search and history.** A MongoDB write failure does not block a MySQL search.
6. **Pagination.** The application fetches one page of matching movies at a time.
7. **Console page cache.** Revisiting a cached page requires no additional SQL query.

## Limitations and future work

### Current limitations

- The application assumes the `sakila` schema.
- There is no user registration or authentication.
- All users share search history.
- A local Python file stores configuration.
- The web interface uses synchronous database drivers.

### Possible improvements

- Move configuration to environment variables.
- Add `requirements.txt` or `pyproject.toml`.
- Support user accounts and personal history.
- Expand unit and integration test coverage.
- Add sorting and more movie search filters.
- Move shared history formatting into a dedicated service module.

## Project presentation outline

### 1. Introduce the problem

> Build a console and web application that searches movies in MySQL's `sakila` database and records search statistics in MongoDB.

### 2. Demonstrate the features

1. Search for part of a movie title.
2. Show the result count and move to the next page.
3. Search by genre and year range.
4. Open the popular and recent search pages.
5. Optionally repeat these steps in the console.

### 3. Explain the architecture

> Both interfaces share a database layer that keeps SQL separate from the user interface. MySQL supplies movie data. MongoDB stores search history and statistics.

### 4. Discuss technical decisions

- Bind search parameters in SQL queries.
- Display results one page at a time.
- Reuse MongoClient and its connection pool.
- Manage connections throughout the application lifecycle.
- Explain external service errors in plain language.
- Test web routes automatically.

### 5. Conclude

> The project demonstrates modular Python design, two user interfaces and the use of relational and document databases together. It also shows how to handle errors, log events, test routes and manage resources.

## License

The project has no specified license yet. Add a `LICENSE` file before public distribution.
