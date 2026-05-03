"""
database.py — WatchMatch
Handles all SQLite database creation and operations.
Run this file directly to initialize your database: python database.py
"""

import sqlite3
import os
from datetime import datetime

# The database file will be created in the same folder as this script
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "watchmatch.db")


# ── Connection helper ────────────────────────────────────────────────────────

def get_connection():
    """Return a connection to the database with foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # lets you access columns by name, e.g. row["title"]
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ── Schema creation ──────────────────────────────────────────────────────────

def create_tables():
    """Create all tables if they don't already exist."""
    conn = get_connection()
    cursor = conn.cursor()

    # ── movies ───────────────────────────────────────────────────────────────
    # Stores raw movie data fetched from TMDb.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            id              INTEGER PRIMARY KEY,   -- TMDb movie ID (not auto-generated)
            title           TEXT    NOT NULL,
            original_title  TEXT,
            overview        TEXT,
            release_year    INTEGER,
            runtime_minutes INTEGER,
            poster_path     TEXT,                  -- relative path, e.g. /abc123.jpg
            backdrop_path   TEXT,
            popularity      REAL,
            vote_average    REAL,
            vote_count      INTEGER,
            original_language TEXT,
            adult           INTEGER DEFAULT 0,     -- 0 = false, 1 = true
            fetched_at      TEXT    NOT NULL       -- ISO timestamp of when we pulled this from TMDb
        )
    """)

    # ── genres ───────────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS genres (
            id   INTEGER PRIMARY KEY,  -- TMDb genre ID
            name TEXT    NOT NULL UNIQUE
        )
    """)

    # ── movie_genres (many-to-many join) ──────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movie_genres (
            movie_id  INTEGER NOT NULL REFERENCES movies(id),
            genre_id  INTEGER NOT NULL REFERENCES genres(id),
            PRIMARY KEY (movie_id, genre_id)
        )
    """)

    # ── watchlist ─────────────────────────────────────────────────────────────
    # Movies you want to watch, have watched, or skipped.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS watchlist (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id    INTEGER NOT NULL UNIQUE REFERENCES movies(id),
            status      TEXT    NOT NULL DEFAULT 'want_to_watch',
                        -- values: 'want_to_watch', 'watched', 'skipped', 'not_interested'
            added_at    TEXT    NOT NULL,
            watched_at  TEXT                       -- NULL until you mark it watched
        )
    """)

    # ── ratings ───────────────────────────────────────────────────────────────
    # Your personal star ratings and notes for movies you've watched.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id    INTEGER NOT NULL UNIQUE REFERENCES movies(id),
            score       REAL    NOT NULL,          -- your rating, e.g. 0.0–10.0 or 1–5 stars
            notes       TEXT,                      -- optional personal notes
            rated_at    TEXT    NOT NULL
        )
    """)

    # ── preferences ───────────────────────────────────────────────────────────
    # Key-value store for user preferences (liked/disliked genres, directors, etc.)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS preferences (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category    TEXT NOT NULL,             -- e.g. 'genre', 'director', 'actor', 'decade'
            value       TEXT NOT NULL,             -- e.g. 'Thriller', 'Christopher Nolan'
            sentiment   TEXT NOT NULL DEFAULT 'like',  -- 'like' or 'dislike'
            strength    REAL NOT NULL DEFAULT 1.0, -- 1.0 = normal, 2.0 = strong preference
            UNIQUE(category, value)
        )
    """)

    # ── users ─────────────────────────────────────────────────────────────────
    # One row per registered user. Username + PIN is the login key.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    NOT NULL UNIQUE COLLATE NOCASE,
            pin_hash    TEXT    NOT NULL,
            created_at  TEXT    NOT NULL,
            last_seen   TEXT    NOT NULL
        )
    """)

    # ── user_profile ──────────────────────────────────────────────────────────
    # Stores the full onboarding result for each user as JSON blobs.
    # One row per user — upserted after onboarding completes.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_profile (
            user_id         INTEGER PRIMARY KEY REFERENCES users(id),
            watcher_type    TEXT,
            cinema_worlds   TEXT,   -- JSON list e.g. ["Korean","Indian"]
            cinema_subs     TEXT,   -- JSON list e.g. ["Tamil","Malayalam"]
            selected_genres TEXT,   -- JSON list
            taste_profile   TEXT,   -- full JSON blob from build_taste_profile()
            onboarded_at    TEXT    NOT NULL,
            updated_at      TEXT    NOT NULL
        )
    """)

    # ── user_ratings ──────────────────────────────────────────────────────────
    # Per-user movie ratings (calibration + post-recommendation feedback).
    # Separate from the generic ratings table so multi-user works correctly.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_ratings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id),
            movie_id    INTEGER NOT NULL REFERENCES movies(id),
            score       REAL    NOT NULL,
            source      TEXT    NOT NULL DEFAULT 'calibration',
                        -- values: 'calibration', 'wildcard', 'feedback'
            notes       TEXT,
            rated_at    TEXT    NOT NULL,
            UNIQUE(user_id, movie_id)
        )
    """)

    # ── user_watchlist ────────────────────────────────────────────────────────
    # Per-user watchlist — want to watch / watched / not interested.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_watchlist (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id),
            movie_id    INTEGER NOT NULL REFERENCES movies(id),
            status      TEXT    NOT NULL DEFAULT 'want_to_watch',
                        -- values: 'want_to_watch', 'watched', 'not_interested'
            added_at    TEXT    NOT NULL,
            watched_at  TEXT,
            UNIQUE(user_id, movie_id)
        )
    """)

    # ── recommendation_cache ──────────────────────────────────────────────────
    # Stores AI-generated recommendation results so we don't call the API repeatedly.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recommendation_cache (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            prompt_hash     TEXT NOT NULL UNIQUE,
            prompt_summary  TEXT,
            result_json     TEXT NOT NULL,
            created_at      TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()
    print(f"✅ Database ready at: {DB_PATH}")


# ── Movie helpers ────────────────────────────────────────────────────────────

def upsert_movie(movie: dict):
    """
    Insert a movie into the database, or update it if it already exists.
    'movie' should be a dict with keys matching the movies table columns.
    """
    conn = get_connection()
    conn.execute("""
        INSERT INTO movies (
            id, title, original_title, overview, release_year, runtime_minutes,
            poster_path, backdrop_path, popularity, vote_average, vote_count,
            original_language, adult, fetched_at
        ) VALUES (
            :id, :title, :original_title, :overview, :release_year, :runtime_minutes,
            :poster_path, :backdrop_path, :popularity, :vote_average, :vote_count,
            :original_language, :adult, :fetched_at
        )
        ON CONFLICT(id) DO UPDATE SET
            title             = excluded.title,
            overview          = excluded.overview,
            popularity        = excluded.popularity,
            vote_average      = excluded.vote_average,
            vote_count        = excluded.vote_count,
            fetched_at        = excluded.fetched_at
    """, movie)
    conn.commit()
    conn.close()


def upsert_genres(genres: list[dict]):
    """
    Insert a list of genre dicts (each with 'id' and 'name') into the genres table.
    Silently ignores duplicates.
    """
    conn = get_connection()
    conn.executemany("""
        INSERT OR IGNORE INTO genres (id, name) VALUES (:id, :name)
    """, genres)
    conn.commit()
    conn.close()


def link_movie_genres(movie_id: int, genre_ids: list[int]):
    """Associate a movie with its genre IDs in the join table."""
    conn = get_connection()
    conn.executemany("""
        INSERT OR IGNORE INTO movie_genres (movie_id, genre_id) VALUES (?, ?)
    """, [(movie_id, gid) for gid in genre_ids])
    conn.commit()
    conn.close()


def get_movie(movie_id: int):
    """Fetch a single movie by its TMDb ID. Returns a Row object or None."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM movies WHERE id = ?", (movie_id,)).fetchone()
    conn.close()
    return row


def get_all_movies(limit: int = 100, offset: int = 0):
    """Fetch a page of movies ordered by popularity."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM movies ORDER BY popularity DESC LIMIT ? OFFSET ?",
        (limit, offset)
    ).fetchall()
    conn.close()
    return rows


# ── Watchlist helpers ────────────────────────────────────────────────────────

def add_to_watchlist(movie_id: int, status: str = "want_to_watch"):
    """Add a movie to your watchlist."""
    conn = get_connection()
    conn.execute("""
        INSERT OR IGNORE INTO watchlist (movie_id, status, added_at)
        VALUES (?, ?, ?)
    """, (movie_id, status, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def mark_watched(movie_id: int):
    """Update a watchlist entry to 'watched'."""
    conn = get_connection()
    conn.execute("""
        UPDATE watchlist
        SET status = 'watched', watched_at = ?
        WHERE movie_id = ?
    """, (datetime.utcnow().isoformat(), movie_id))
    conn.commit()
    conn.close()


def get_watchlist(status: str = None):
    """
    Return watchlist entries, optionally filtered by status.
    Joins with movies so you get the title etc. in the same row.
    """
    conn = get_connection()
    if status:
        rows = conn.execute("""
            SELECT w.*, m.title, m.release_year, m.vote_average, m.poster_path
            FROM watchlist w JOIN movies m ON w.movie_id = m.id
            WHERE w.status = ?
            ORDER BY w.added_at DESC
        """, (status,)).fetchall()
    else:
        rows = conn.execute("""
            SELECT w.*, m.title, m.release_year, m.vote_average, m.poster_path
            FROM watchlist w JOIN movies m ON w.movie_id = m.id
            ORDER BY w.added_at DESC
        """).fetchall()
    conn.close()
    return rows


# ── Rating helpers ────────────────────────────────────────────────────────────

def rate_movie(movie_id: int, score: float, notes: str = None):
    """Save or update your rating for a movie."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO ratings (movie_id, score, notes, rated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(movie_id) DO UPDATE SET
            score    = excluded.score,
            notes    = excluded.notes,
            rated_at = excluded.rated_at
    """, (movie_id, score, notes, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def get_ratings():
    """Return all your ratings joined with movie info."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT r.*, m.title, m.release_year, m.poster_path
        FROM ratings r JOIN movies m ON r.movie_id = m.id
        ORDER BY r.rated_at DESC
    """).fetchall()
    conn.close()
    return rows


# ── Preference helpers ────────────────────────────────────────────────────────

def set_preference(category: str, value: str, sentiment: str = "like", strength: float = 1.0):
    """Save a preference (e.g. category='genre', value='Thriller', sentiment='like')."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO preferences (category, value, sentiment, strength)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(category, value) DO UPDATE SET
            sentiment = excluded.sentiment,
            strength  = excluded.strength
    """, (category, value, sentiment, strength))
    conn.commit()
    conn.close()


def get_preferences(sentiment: str = None):
    """Return all preferences, optionally filtered by 'like' or 'dislike'."""
    conn = get_connection()
    if sentiment:
        rows = conn.execute(
            "SELECT * FROM preferences WHERE sentiment = ? ORDER BY strength DESC",
            (sentiment,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM preferences ORDER BY sentiment, strength DESC"
        ).fetchall()
    conn.close()
    return rows


# ── User auth helpers ─────────────────────────────────────────────────────────

def _hash_pin(pin: str) -> str:
    """Simple hash of a 4-digit PIN. Not cryptographic but enough for this use case."""
    import hashlib
    return hashlib.sha256(pin.strip().encode()).hexdigest()


def username_exists(username: str) -> bool:
    """Check if a username is already taken (case-insensitive)."""
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM users WHERE username = ? COLLATE NOCASE", (username.strip(),)
    ).fetchone()
    conn.close()
    return row is not None


def register_user(username: str, pin: str) -> dict:
    """
    Register a new user with a username and 4-digit PIN.
    Returns dict with id, username.
    Raises ValueError if username already exists.
    """
    if username_exists(username):
        raise ValueError(f"Username '{username}' is already taken.")
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO users (username, pin_hash, created_at, last_seen) VALUES (?,?,?,?)",
        (username.strip(), _hash_pin(pin), now, now)
    )
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    return {"id": user_id, "username": username.strip()}


def login_user(username: str, pin: str) -> dict | None:
    """
    Verify username + PIN. Returns user dict if correct, None if wrong PIN,
    raises ValueError if username doesn't exist.
    """
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username.strip(),)
    ).fetchone()
    conn.close()

    if not row:
        raise ValueError(f"Username '{username}' not found.")

    if row["pin_hash"] != _hash_pin(pin):
        return None  # wrong PIN

    # Update last_seen
    conn = get_connection()
    conn.execute("UPDATE users SET last_seen=? WHERE id=?",
                 (datetime.utcnow().isoformat(), row["id"]))
    conn.commit()
    conn.close()
    return {"id": row["id"], "username": row["username"]}


def save_user_profile(user_id: int, profile_data: dict):
    """Save or update the full taste profile for a user after onboarding."""
    import json
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    conn.execute("""
        INSERT INTO user_profile
            (user_id, watcher_type, cinema_worlds, cinema_subs,
             selected_genres, taste_profile, onboarded_at, updated_at)
        VALUES (?,?,?,?,?,?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET
            watcher_type    = excluded.watcher_type,
            cinema_worlds   = excluded.cinema_worlds,
            cinema_subs     = excluded.cinema_subs,
            selected_genres = excluded.selected_genres,
            taste_profile   = excluded.taste_profile,
            updated_at      = excluded.updated_at
    """, (
        user_id,
        profile_data.get("watcher_type", ""),
        json.dumps(profile_data.get("cinema_worlds", [])),
        json.dumps(profile_data.get("cinema_subs", [])),
        json.dumps(profile_data.get("selected_genres", [])),
        json.dumps(profile_data),
        now, now
    ))
    conn.commit()
    conn.close()


def load_user_profile(user_id: int) -> dict | None:
    """Load a user's saved taste profile. Returns None if not yet onboarded."""
    import json
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM user_profile WHERE user_id=?", (user_id,)
    ).fetchone()
    conn.close()

    if not row:
        return None

    profile = json.loads(row["taste_profile"]) if row["taste_profile"] else {}
    profile["cinema_worlds"]   = json.loads(row["cinema_worlds"] or "[]")
    profile["cinema_subs"]     = json.loads(row["cinema_subs"] or "[]")
    profile["selected_genres"] = json.loads(row["selected_genres"] or "[]")
    profile["watcher_type"]    = row["watcher_type"]
    return profile


def save_user_rating(user_id: int, movie_id: int, score: float,
                     source: str = "calibration", notes: str = None):
    """Save or update a per-user movie rating."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO user_ratings (user_id, movie_id, score, source, notes, rated_at)
        VALUES (?,?,?,?,?,?)
        ON CONFLICT(user_id, movie_id) DO UPDATE SET
            score    = excluded.score,
            source   = excluded.source,
            notes    = excluded.notes,
            rated_at = excluded.rated_at
    """, (user_id, movie_id, score, source, notes, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def get_user_ratings(user_id: int) -> list:
    """Return all ratings for a user joined with movie info."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT ur.*, m.title, m.release_year, m.poster_path
        FROM user_ratings ur
        JOIN movies m ON ur.movie_id = m.id
        WHERE ur.user_id = ?
        ORDER BY ur.rated_at DESC
    """, (user_id,)).fetchall()
    conn.close()
    return rows


def add_to_user_watchlist(user_id: int, movie_id: int, status: str = "want_to_watch"):
    """Add or update a movie in a user's watchlist."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO user_watchlist (user_id, movie_id, status, added_at)
        VALUES (?,?,?,?)
        ON CONFLICT(user_id, movie_id) DO UPDATE SET
            status   = excluded.status,
            added_at = excluded.added_at
    """, (user_id, movie_id, status, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def mark_user_watched(user_id: int, movie_id: int):
    """Mark a watchlist entry as watched for a specific user."""
    conn = get_connection()
    conn.execute("""
        UPDATE user_watchlist SET status='watched', watched_at=?
        WHERE user_id=? AND movie_id=?
    """, (datetime.utcnow().isoformat(), user_id, movie_id))
    conn.commit()
    conn.close()


def get_user_watchlist(user_id: int, status: str = None) -> list:
    """Return a user's watchlist, optionally filtered by status."""
    conn = get_connection()
    if status:
        rows = conn.execute("""
            SELECT uw.*, m.title, m.release_year, m.poster_path, m.vote_average
            FROM user_watchlist uw JOIN movies m ON uw.movie_id = m.id
            WHERE uw.user_id=? AND uw.status=?
            ORDER BY uw.added_at DESC
        """, (user_id, status)).fetchall()
    else:
        rows = conn.execute("""
            SELECT uw.*, m.title, m.release_year, m.poster_path, m.vote_average
            FROM user_watchlist uw JOIN movies m ON uw.movie_id = m.id
            WHERE uw.user_id=?
            ORDER BY uw.added_at DESC
        """, (user_id,)).fetchall()
    conn.close()
    return rows


def save_user_profile(user_id: int, profile_data: dict):
    """
    Save or update the full taste profile for a user after onboarding.
    profile_data should be the dict returned by build_taste_profile() plus
    watcher_type, cinema_worlds, cinema_subs, selected_genres.
    """
    import json
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    conn.execute("""
        INSERT INTO user_profile
            (user_id, watcher_type, cinema_worlds, cinema_subs,
             selected_genres, taste_profile, onboarded_at, updated_at)
        VALUES (?,?,?,?,?,?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET
            watcher_type    = excluded.watcher_type,
            cinema_worlds   = excluded.cinema_worlds,
            cinema_subs     = excluded.cinema_subs,
            selected_genres = excluded.selected_genres,
            taste_profile   = excluded.taste_profile,
            updated_at      = excluded.updated_at
    """, (
        user_id,
        profile_data.get("watcher_type", ""),
        json.dumps(profile_data.get("cinema_worlds", [])),
        json.dumps(profile_data.get("cinema_subs", [])),
        json.dumps(profile_data.get("selected_genres", [])),
        json.dumps(profile_data),
        now, now
    ))
    conn.commit()
    conn.close()


def load_user_profile(user_id: int) -> dict | None:
    """
    Load a user's saved taste profile. Returns the full profile dict,
    or None if the user hasn't completed onboarding yet.
    """
    import json
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM user_profile WHERE user_id=?", (user_id,)
    ).fetchone()
    conn.close()

    if not row:
        return None

    profile = json.loads(row["taste_profile"]) if row["taste_profile"] else {}
    profile["cinema_worlds"]   = json.loads(row["cinema_worlds"] or "[]")
    profile["cinema_subs"]     = json.loads(row["cinema_subs"] or "[]")
    profile["selected_genres"] = json.loads(row["selected_genres"] or "[]")
    profile["watcher_type"]    = row["watcher_type"]
    return profile


def save_user_rating(user_id: int, movie_id: int, score: float,
                     source: str = "calibration", notes: str = None):
    """Save or update a per-user movie rating."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO user_ratings (user_id, movie_id, score, source, notes, rated_at)
        VALUES (?,?,?,?,?,?)
        ON CONFLICT(user_id, movie_id) DO UPDATE SET
            score    = excluded.score,
            source   = excluded.source,
            notes    = excluded.notes,
            rated_at = excluded.rated_at
    """, (user_id, movie_id, score, source, notes, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def get_user_ratings(user_id: int) -> list:
    """Return all ratings for a user joined with movie info."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT ur.*, m.title, m.release_year, m.poster_path
        FROM user_ratings ur
        JOIN movies m ON ur.movie_id = m.id
        WHERE ur.user_id = ?
        ORDER BY ur.rated_at DESC
    """, (user_id,)).fetchall()
    conn.close()
    return rows


def add_to_user_watchlist(user_id: int, movie_id: int, status: str = "want_to_watch"):
    """Add or update a movie in a user's watchlist."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO user_watchlist (user_id, movie_id, status, added_at)
        VALUES (?,?,?,?)
        ON CONFLICT(user_id, movie_id) DO UPDATE SET
            status   = excluded.status,
            added_at = excluded.added_at
    """, (user_id, movie_id, status, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def mark_user_watched(user_id: int, movie_id: int):
    """Mark a watchlist entry as watched for a specific user."""
    conn = get_connection()
    conn.execute("""
        UPDATE user_watchlist SET status='watched', watched_at=?
        WHERE user_id=? AND movie_id=?
    """, (datetime.utcnow().isoformat(), user_id, movie_id))
    conn.commit()
    conn.close()


def get_user_watchlist(user_id: int, status: str = None) -> list:
    """Return a user's watchlist, optionally filtered by status."""
    conn = get_connection()
    if status:
        rows = conn.execute("""
            SELECT uw.*, m.title, m.release_year, m.poster_path, m.vote_average
            FROM user_watchlist uw JOIN movies m ON uw.movie_id = m.id
            WHERE uw.user_id=? AND uw.status=?
            ORDER BY uw.added_at DESC
        """, (user_id, status)).fetchall()
    else:
        rows = conn.execute("""
            SELECT uw.*, m.title, m.release_year, m.poster_path, m.vote_average
            FROM user_watchlist uw JOIN movies m ON uw.movie_id = m.id
            WHERE uw.user_id=?
            ORDER BY uw.added_at DESC
        """, (user_id,)).fetchall()
    conn.close()
    return rows


# ── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    create_tables()
