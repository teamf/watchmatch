"""
fetcher.py — WatchMatch
Fetches movie data from The Movie Database (TMDb) and saves it to SQLite.
Run directly to do a test fetch: python fetcher.py
"""

import os
import requests
from datetime import datetime

# Import our database helpers
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'data'))
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'data'))
from database import (
    create_tables,
    upsert_movie,
    upsert_genres,
    link_movie_genres,
    get_movie,
)
# ── Config ───────────────────────────────────────────────────────────────────

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "")   # set this in your environment
TMDB_BASE    = "https://api.themoviedb.org/3"
TMDB_IMAGE   = "https://image.tmdb.org/t/p/w500"    # prefix for poster URLs

if not TMDB_API_KEY:
    raise EnvironmentError(
        "TMDB_API_KEY is not set.\n"
        "In your terminal run:  set TMDB_API_KEY=your_key_here  (Windows)\n"
        "Then restart VS Code / your terminal and try again."
    )


# ── Low-level request helper ─────────────────────────────────────────────────

def _get(endpoint: str, params: dict = None) -> dict:
    """
    Make a GET request to the TMDb API.
    Returns the parsed JSON response, or raises an exception on failure.
    """
    url = f"{TMDB_BASE}/{endpoint}"
    defaults = {"api_key": TMDB_API_KEY, "language": "en-US"}
    if params:
        defaults.update(params)

    response = requests.get(url, params=defaults, timeout=10)
    response.raise_for_status()   # raises HTTPError if status >= 400
    return response.json()


# ── Genre list ────────────────────────────────────────────────────────────────

def fetch_and_save_genres():
    """
    Pull the full list of movie genres from TMDb and save them to the DB.
    Call this once (or whenever you want to refresh the list).
    """
    data = _get("genre/movie/list")
    genres = data.get("genres", [])
    upsert_genres(genres)
    print(f"✅ Saved {len(genres)} genres.")
    return genres


# ── Single movie ──────────────────────────────────────────────────────────────

def _parse_movie(raw: dict) -> dict:
    """
    Convert a raw TMDb movie dict into the shape our database expects.
    Works for both /movie/{id} detail responses and list items (search, popular, etc.)
    """
    # Release year — TMDb gives us "2023-11-15", we just want 2023
    release_date = raw.get("release_date") or ""
    release_year = int(release_date[:4]) if len(release_date) >= 4 else None

    return {
        "id":                raw["id"],
        "title":             raw.get("title", ""),
        "original_title":    raw.get("original_title"),
        "overview":          raw.get("overview"),
        "release_year":      release_year,
        "runtime_minutes":   raw.get("runtime"),          # only present in detail responses
        "poster_path":       raw.get("poster_path"),
        "backdrop_path":     raw.get("backdrop_path"),
        "popularity":        raw.get("popularity"),
        "vote_average":      raw.get("vote_average"),
        "vote_count":        raw.get("vote_count"),
        "original_language": raw.get("original_language"),
        "adult":             1 if raw.get("adult") else 0,
        "fetched_at":        datetime.utcnow().isoformat(),
    }


def fetch_movie_details(movie_id: int) -> dict | None:
    """
    Fetch full details for a single movie by its TMDb ID.
    Saves the movie and its genres to the database.
    Returns the parsed movie dict, or None if the fetch fails.
    """
    try:
        raw = _get(f"movie/{movie_id}")
    except requests.HTTPError as e:
        print(f"❌ Could not fetch movie {movie_id}: {e}")
        return None

    movie = _parse_movie(raw)
    upsert_movie(movie)

    # Save genres for this movie
    genres = raw.get("genres", [])           # detail endpoint gives full genre objects
    if genres:
        upsert_genres(genres)
        link_movie_genres(movie_id, [g["id"] for g in genres])

    print(f"✅ Saved: {movie['title']} ({movie['release_year']})")
    return movie


# ── Batch fetchers ────────────────────────────────────────────────────────────

def _fetch_movie_list(endpoint: str, pages: int = 1, extra_params: dict = None) -> list[dict]:
    """
    Internal helper: fetch 1–5 pages from any TMDb list endpoint
    (popular, top_rated, now_playing, etc.) and save every movie.
    Returns a list of parsed movie dicts.
    """
    pages = max(1, min(pages, 5))   # TMDb free tier: keep it sane
    saved = []

    for page in range(1, pages + 1):
        params = {"page": page}
        if extra_params:
            params.update(extra_params)

        data = _get(endpoint, params)
        results = data.get("results", [])

        for raw in results:
            movie = _parse_movie(raw)
            upsert_movie(movie)

            # List endpoints return genre_ids (not full objects) — save the links
            genre_ids = raw.get("genre_ids", [])
            if genre_ids:
                link_movie_genres(movie["id"], genre_ids)

            saved.append(movie)

        print(f"  Page {page}/{pages} — fetched {len(results)} movies")

    print(f"✅ Total saved: {len(saved)} movies from '{endpoint}'")
    return saved


def fetch_popular(pages: int = 1) -> list[dict]:
    """Fetch TMDb's current popular movies (up to 5 pages = 100 movies)."""
    print(f"Fetching popular movies ({pages} page(s))...")
    return _fetch_movie_list("movie/popular", pages)


def fetch_top_rated(pages: int = 1) -> list[dict]:
    """Fetch TMDb's all-time top rated movies."""
    print(f"Fetching top-rated movies ({pages} page(s))...")
    return _fetch_movie_list("movie/top_rated", pages)


def fetch_now_playing(pages: int = 1) -> list[dict]:
    """Fetch movies currently in theatres."""
    print(f"Fetching now-playing movies ({pages} page(s))...")
    return _fetch_movie_list("movie/now_playing", pages)


def fetch_trending(time_window: str = "week") -> list[dict]:
    """
    Fetch trending movies.
    time_window: 'day' or 'week'
    """
    print(f"Fetching trending movies (this {time_window})...")
    return _fetch_movie_list(f"trending/movie/{time_window}")


# ── Search ────────────────────────────────────────────────────────────────────

def search_movies(query: str, pages: int = 1) -> list[dict]:
    """
    Search TMDb for movies matching a text query.
    Results are saved to the database and returned as a list.
    """
    print(f"Searching TMDb for: '{query}'...")
    return _fetch_movie_list("search/movie", pages, extra_params={"query": query})


# ── Poster URL helper ─────────────────────────────────────────────────────────

def poster_url(poster_path: str | None, size: str = "w500") -> str | None:
    """
    Build a full poster image URL from a TMDb poster_path.
    size options: w92, w154, w185, w342, w500, w780, original
    Returns None if no poster is available.
    """
    if not poster_path:
        return None
    return f"https://image.tmdb.org/t/p/{size}{poster_path}"


# ── Entry point (test run) ────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=== WatchMatch — TMDb Fetcher Test ===\n")

    # Make sure the database exists
    create_tables()

    # 1. Pull the genre list first (needed for linking genres to movies)
    print("\n[1/3] Fetching genres...")
    fetch_and_save_genres()

    # 2. Grab 1 page of popular movies (20 movies)
    print("\n[2/3] Fetching popular movies (1 page = 20 movies)...")
    fetch_popular(pages=1)

    # 3. Fetch full details for one specific movie as a detail-endpoint test
    #    (using The Shawshank Redemption, TMDb ID 278, as a reliable test case)
    print("\n[3/3] Fetching details for a single movie (The Shawshank Redemption)...")
    movie = fetch_movie_details(278)
    if movie:
        print(f"\n   Title:    {movie['title']}")
        print(f"   Year:     {movie['release_year']}")
        print(f"   Rating:   {movie['vote_average']}")
        print(f"   Poster:   {poster_url(movie['poster_path'])}")

    print("\n✅ Day 2 complete — database populated and fetcher working!")
