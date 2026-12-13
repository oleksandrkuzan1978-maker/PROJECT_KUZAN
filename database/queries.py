"""
SQL queries for the movie search application.

This module defines parameterized queries for retrieving movies,
counting results and listing genres. The database layer runs these
queries. Never build them using
string concatenation.
"""

# database/queries.py

# Count title matches
NAME_TOTAL = """
              SELECT COUNT(*)
              FROM film
              WHERE title LIKE %s """

# Search by title
GET_BY_NAME = """
              SELECT title, description, release_year
              FROM film
              WHERE title LIKE %s
              ORDER BY title, film_id
                  LIMIT %s
                  OFFSET %s """


# Count matches by genre and year range
GENRES_TOTAL = """
                          SELECT COUNT(*)
                          FROM film AS f
                                   JOIN film_category AS fc USING (film_id)
                          WHERE category_id = %s
                            AND release_year BETWEEN %s AND %s """

# Search by genre and year range
GET_BY_GENRES_AND_YEARS = """
                          SELECT title, description, release_year
                          FROM film AS f
                                   JOIN film_category AS fc USING (film_id)
                          WHERE category_id = %s
                            AND release_year BETWEEN %s AND %s 
                              ORDER BY f.title, f.film_id
                              LIMIT %s
                              OFFSET %s """

# List genres in 'sakila'
GET_GENRES = """
              SELECT category_id as number, name as name_genre
              FROM category
              ORDER BY category_id"""

GET_RELEASE_YEAR_RANGE = """
    SELECT MIN(release_year), MAX(release_year)
    FROM film
"""

GET_RELEASE_YEAR_CATEGORY = """
    SELECT MIN(release_year), MAX(release_year)
    FROM film AS f
    JOIN film_category AS fc
    ON f.film_id = fc.film_id
    WHERE fc.category_id = %s"""