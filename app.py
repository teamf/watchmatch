"""
app.py — WatchMatch
Main Streamlit application. Run with: streamlit run app.py
Place this file in your WatchMatch root folder.
"""

import streamlit as st
import sys
import os
import json
import anthropic

# ── Path setup so we can import from subfolders ──────────────────────────────
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'data'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'engine'))

from database import (
    create_tables, upsert_movie, upsert_genres, link_movie_genres,
    add_to_watchlist, rate_movie, set_preference, get_preferences,
    get_connection,
    username_exists, register_user, login_user,
    save_user_profile, load_user_profile,
    save_user_rating, get_user_ratings,
    add_to_user_watchlist, mark_user_watched, get_user_watchlist,
)
from fetcher import fetch_movie_details, fetch_and_save_genres, search_movies, poster_url, _get

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="WatchMatch",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Global styles ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Raleway:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Raleway', sans-serif !important;
    color: #272757;
}
.stApp { background-color: #F2F0FA; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 2rem !important; padding-bottom: 3rem !important; max-width: 1100px !important; }

/* Film icon tiled background */
.stApp::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cg fill='none' stroke='%237B52B8' stroke-width='1.4' stroke-linecap='round' stroke-linejoin='round' opacity='0.07'%3E%3Cg transform='translate(22,22) rotate(-15) translate(-12,-12)'%3E%3Crect x='2' y='2' width='20' height='20' rx='2'/%3E%3Ccircle cx='12' cy='12' r='4'/%3E%3Ccircle cx='12' cy='12' r='1.5' fill='%237B52B8' stroke='none'/%3E%3Crect x='5' y='2' width='2' height='4'/%3E%3Crect x='11' y='2' width='2' height='4'/%3E%3Crect x='17' y='2' width='2' height='4'/%3E%3Crect x='5' y='18' width='2' height='4'/%3E%3Crect x='11' y='18' width='2' height='4'/%3E%3Crect x='17' y='18' width='2' height='4'/%3E%3C/g%3E%3Cg transform='translate(105,35) rotate(12) translate(-12,-12)'%3E%3Crect x='2' y='7' width='14' height='10' rx='2'/%3E%3Ccircle cx='19' cy='12' r='3'/%3E%3Cline x1='16' y1='12' x2='22' y2='12'/%3E%3Cline x1='7' y1='17' x2='5' y2='22'/%3E%3Cline x1='11' y1='17' x2='13' y2='22'/%3E%3C/g%3E%3Cg transform='translate(70,95) rotate(20) translate(-12,-12)'%3E%3Cpath d='M2 9a2 2 0 0 1 0 4v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a2 2 0 0 1 0-4V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2z'/%3E%3C/g%3E%3Cg transform='translate(25,100) rotate(-10) translate(-12,-12)'%3E%3Cpath d='M7 10 L5 21 h14 L17 10 z'/%3E%3Cpath d='M5 10 Q7 6 9.5 8 Q10 5 12 5 Q14 5 14.5 8 Q17 6 19 10'/%3E%3Cline x1='5' y1='10' x2='19' y2='10'/%3E%3C/g%3E%3Cg transform='translate(105,100) rotate(-8) translate(-12,-12)'%3E%3Crect x='2' y='7' width='20' height='14' rx='2'/%3E%3Cpath d='M9 7 L10.5 4 h3 L15 7'/%3E%3Ccircle cx='12' cy='14' r='4'/%3E%3Ccircle cx='17.5' cy='10' r='1' fill='%237B52B8' stroke='none'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
    background-repeat: repeat;
    background-size: 140px 140px;
    pointer-events: none;
    z-index: 0;
}
.stApp > * { position: relative; z-index: 1; }

/* Logo */
.wm-logo { font-family: 'Raleway', sans-serif; font-size: 2rem; font-weight: 700; color: #0F0E47; letter-spacing: -1px; line-height: 1; margin-bottom: 0.25rem; }
.wm-logo span { font-weight: 400; color: #7B52B8; }

/* Cards */
.wm-card { background: rgba(236,234,247,0.92); border: 0.5px solid #D8D4EF; border-radius: 14px; padding: 1.5rem; margin-bottom: 1rem; }

/* Typography */
.wm-eyebrow { font-family: 'Raleway', sans-serif; font-size: 0.72rem; font-weight: 600; color: #7B52B8; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 4px; }
.wm-title { font-family: 'Raleway', sans-serif; font-size: 1.85rem; font-weight: 700; color: #0F0E47; line-height: 1.2; margin-bottom: 4px; }
.wm-sub { font-family: 'Raleway', sans-serif; font-size: 1rem; color: #505081; margin-bottom: 1.2rem; line-height: 1.6; }
.wm-tag { display: inline-block; background: rgba(123,82,184,0.1); border: 0.5px solid rgba(123,82,184,0.25); border-radius: 100px; padding: 0.2rem 0.7rem; font-size: 0.78rem; color: #6B4F9E; margin-right: 0.35rem; margin-top: 0.35rem; font-weight: 500; }

/* Progress */
.wm-progress-wrap { background: #D8D4EF; border-radius: 100px; height: 4px; margin: 0.5rem 0 1.5rem 0; overflow: hidden; }
.wm-progress-fill { height: 100%; border-radius: 100px; background: #7B52B8; transition: width 0.4s ease; }

/* Buttons */
.stButton > button { font-family: 'Raleway', sans-serif !important; font-weight: 600 !important; font-size: 0.95rem !important; border-radius: 100px !important; padding: 0.6rem 1.75rem !important; background: #7B52B8 !important; color: #fff !important; border: none !important; transition: all 0.15s !important; }
.stButton > button:hover { background: #6B4F9E !important; transform: translateY(-1px) !important; }
.stButton > button[kind="secondary"] { background: #ECEAF7 !important; color: #505081 !important; border: 0.5px solid #D8D4EF !important; }
.stButton > button[kind="secondary"]:hover { background: #D8D4EF !important; }

/* Movie cards */
.movie-title { font-family: 'Raleway', sans-serif; font-size: 0.82rem; font-weight: 700; color: #0F0E47; margin-top: 6px; }
.movie-meta  { font-size: 0.7rem; color: #8686AC; margin-top: 2px; }

/* Recommendation cards */
.rec-card { background: rgba(236,234,247,0.92); border: 0.5px solid #D8D4EF; border-left: 3px solid #7B52B8; border-radius: 14px; padding: 1.25rem 1.5rem; margin-bottom: 0.75rem; }
.rec-title { font-family: 'Raleway', sans-serif; font-size: 1.1rem; font-weight: 700; color: #0F0E47; }
.rec-meta  { font-size: 0.78rem; color: #8686AC; margin: 3px 0; }
.rec-reason { font-size: 0.88rem; color: #505081; font-style: italic; line-height: 1.6; margin-top: 6px; }

/* Inputs */
.stTextInput > div > div > input { background: rgba(255,255,255,0.9) !important; border: 0.5px solid #D8D4EF !important; color: #272757 !important; border-radius: 10px !important; padding: 0.7rem 1rem !important; font-family: 'Raleway', sans-serif !important; font-size: 0.95rem !important; }
.stSelectbox > div > div { background: rgba(255,255,255,0.9) !important; border: 0.5px solid #D8D4EF !important; color: #272757 !important; border-radius: 10px !important; font-family: 'Raleway', sans-serif !important; }
label { font-family: 'Raleway', sans-serif !important; font-weight: 600 !important; color: #505081 !important; font-size: 0.85rem !important; }
hr { border-color: #D8D4EF !important; }

/* Hide ghost empty element Streamlit renders above first widget in a column */
div[data-testid="stVerticalBlock"] > div:has(> div:empty):first-child { display: none !important; }
section[data-testid="stSidebar"] { display: none !important; }
/* Remove phantom element above username input on welcome screen */
.stTextInput { margin-top: 0 !important; }
div[data-baseweb="block"] > div:empty { display: none !important; }
</style>
""", unsafe_allow_html=True)

# ── Constants ─────────────────────────────────────────────────────────────────

GENRES = [
    "Action", "Adventure", "Animation", "Comedy", "Crime",
    "Documentary", "Drama", "Fantasy", "Horror", "Mystery",
    "Romance", "Science Fiction", "Thriller", "War", "Western"
]

# TMDb genre name → TMDb genre ID mapping
GENRE_IDS = {
    "Action": 28, "Adventure": 12, "Animation": 16, "Comedy": 35,
    "Crime": 80, "Documentary": 99, "Drama": 18, "Fantasy": 14,
    "Horror": 27, "Mystery": 9648, "Romance": 10749,
    "Science Fiction": 878, "Thriller": 53, "War": 10752, "Western": 37
}

# ── Cinema World definitions ──────────────────────────────────────────────────

CINEMA_WORLDS = [
    "Hollywood", "Korean", "Japanese", "Indian",
    "European", "Chinese", "Latin American", "Middle Eastern", "Any"
]

CINEMA_SUBS = {
    "Indian":   ["Hindi", "Telugu", "Tamil", "Malayalam", "Kannada", "Bengali"],
    "European": ["French", "Spanish", "Italian", "German", "Scandinavian"],
    "Chinese":  ["Mainland", "Hong Kong", "Taiwanese"],
}

# ── Globally diverse calibration movies ───────────────────────────────────────
# Each genre has a pool of movies tagged by cinema world.
# At runtime we pick 5 for the user drawn from their selected worlds.
# tones: what the film feels like. world: which cinema tradition it belongs to.

CALIBRATION_POOL = {
    "Action": [
        {"id": 27205,   "title": "Inception",              "year": 2010, "world": "Hollywood",      "tones": ["Mind-bending", "Tense", "Action-packed"]},
        {"id": 155,     "title": "The Dark Knight",         "year": 2008, "world": "Hollywood",      "tones": ["Dark", "Tense", "Action-packed"]},
        {"id": 361743,  "title": "Top Gun: Maverick",       "year": 2022, "world": "Hollywood",      "tones": ["Action-packed", "Feel-good", "Inspirational"]},
        {"id": 19995,   "title": "Avatar",                  "year": 2009, "world": "Hollywood",      "tones": ["Action-packed", "Feel-good", "Mind-bending"]},
        {"id": 324857,  "title": "Spider-Man: Into the Spider-Verse", "year": 2018, "world": "Hollywood", "tones": ["Action-packed", "Funny", "Emotional"]},
        {"id": 619803,  "title": "The Roundup",             "year": 2022, "world": "Korean",         "tones": ["Action-packed", "Funny", "Tense"]},
        {"id": 51608,   "title": "The Man from Nowhere",    "year": 2010, "world": "Korean",         "tones": ["Dark", "Tense", "Action-packed"]},
        {"id": 14756,   "title": "Ip Man",                  "year": 2008, "world": "Chinese",        "tones": ["Inspirational", "Action-packed", "Emotional"]},
        {"id": 146,   "title": "Crouching Tiger Hidden Dragon", "year": 2000, "world": "Chinese",  "tones": ["Action-packed", "Romantic", "Emotional"]},
        {"id": 7913,   "title": "Rang De Basanti",         "year": 2006, "world": "Indian",         "tones": ["Inspirational", "Emotional", "Action-packed"]},
        {"id": 256040,  "title": "Baahubali: The Beginning","year": 2015, "world": "Indian",         "tones": ["Action-packed", "Inspirational", "Feel-good"]},
        {"id": 579974,  "title": "RRR",                     "year": 2022, "world": "Indian",         "tones": ["Action-packed", "Emotional", "Feel-good"]},
        {"id": 194,     "title": "Amélie",                  "year": 2001, "world": "European",       "tones": ["Feel-good", "Romantic", "Nostalgic"]},
        {"id": 17654,   "title": "District 9",              "year": 2009, "world": "Hollywood",      "tones": ["Action-packed", "Dark", "Mind-bending"]},
        {"id": 7347,  "title": "Elite Squad",             "year": 2007, "world": "Latin American", "tones": ["Dark", "Tense", "Action-packed"]},
    ],
    "Adventure": [
        {"id": 120,     "title": "The Lord of the Rings: Fellowship", "year": 2001, "world": "Hollywood",      "tones": ["Inspirational", "Emotional", "Action-packed"]},
        {"id": 8587,    "title": "The Lion King",                     "year": 1994, "world": "Hollywood",      "tones": ["Emotional", "Feel-good", "Nostalgic"]},
        {"id": 89,    "title": "Indiana Jones and the Last Crusade","year": 1989, "world": "Hollywood",      "tones": ["Action-packed", "Funny", "Nostalgic"]},
        {"id": 557,     "title": "Spider-Man",                        "year": 2002, "world": "Hollywood",      "tones": ["Feel-good", "Action-packed", "Nostalgic"]},
        {"id": 129,     "title": "Spirited Away",                     "year": 2001, "world": "Japanese",       "tones": ["Mind-bending", "Emotional", "Nostalgic"]},
        {"id": 149870,  "title": "The Wind Rises",                    "year": 2013, "world": "Japanese",       "tones": ["Emotional", "Nostalgic", "Inspirational"]},
        {"id": 579974,  "title": "RRR",                               "year": 2022, "world": "Indian",         "tones": ["Action-packed", "Emotional", "Feel-good"]},
        {"id": 25376,  "title": "The Secret in Their Eyes",          "year": 2009, "world": "Latin American", "tones": ["Tense", "Romantic", "Mind-bending"]},
        {"id": 146,   "title": "Crouching Tiger Hidden Dragon",     "year": 2000, "world": "Chinese",        "tones": ["Action-packed", "Romantic", "Emotional"]},
        {"id": 637,     "title": "Life is Beautiful",                 "year": 1997, "world": "European",       "tones": ["Emotional", "Feel-good", "Dark"]},
    ],
    "Animation": [
        {"id": 129,     "title": "Spirited Away",        "year": 2001, "world": "Japanese",  "tones": ["Mind-bending", "Emotional", "Nostalgic"]},
        {"id": 128,     "title": "Princess Mononoke",    "year": 1997, "world": "Japanese",  "tones": ["Dark", "Action-packed", "Emotional"]},
        {"id": 149870,  "title": "The Wind Rises",       "year": 2013, "world": "Japanese",  "tones": ["Emotional", "Nostalgic", "Inspirational"]},
        {"id": 508442,  "title": "Soul",                 "year": 2020, "world": "Hollywood", "tones": ["Emotional", "Inspirational", "Feel-good"]},
        {"id": 862,     "title": "Toy Story",            "year": 1995, "world": "Hollywood", "tones": ["Feel-good", "Funny", "Nostalgic"]},
        {"id": 150540,  "title": "Inside Out",           "year": 2015, "world": "Hollywood", "tones": ["Emotional", "Feel-good", "Mind-bending"]},
        {"id": 10681,   "title": "WALL·E",               "year": 2008, "world": "Hollywood", "tones": ["Feel-good", "Emotional", "Nostalgic"]},
        {"id": 324857,  "title": "Spider-Man: Into the Spider-Verse", "year": 2018, "world": "Hollywood", "tones": ["Action-packed", "Funny", "Emotional"]},
        {"id": 712454,  "title": "The Summit of the Gods","year": 2021, "world": "European", "tones": ["Tense", "Inspirational", "Dark"]},
    ],
    "Comedy": [
        {"id": 13,      "title": "Forrest Gump",             "year": 1994, "world": "Hollywood",      "tones": ["Feel-good", "Emotional", "Nostalgic"]},
        {"id": 64688,   "title": "21 Jump Street",           "year": 2012, "world": "Hollywood",      "tones": ["Funny", "Action-packed", "Feel-good"]},
        {"id": 120467,  "title": "The Grand Budapest Hotel", "year": 2014, "world": "Hollywood",      "tones": ["Funny", "Nostalgic", "Feel-good"]},
        {"id": 8363,   "title": "Superbad",                 "year": 2007, "world": "Hollywood",      "tones": ["Funny", "Feel-good", "Nostalgic"]},
        {"id": 77338,   "title": "The Intouchables",         "year": 2011, "world": "European",       "tones": ["Feel-good", "Funny", "Emotional"]},
        {"id": 120467,  "title": "The Grand Budapest Hotel", "year": 2014, "world": "European",       "tones": ["Funny", "Nostalgic", "Feel-good"]},
        {"id": 20453,   "title": "3 Idiots",                 "year": 2009, "world": "Indian",         "tones": ["Funny", "Inspirational", "Feel-good"]},
        {"id": 534780,  "title": "Andhadhun",                "year": 2018, "world": "Indian",         "tones": ["Funny", "Dark", "Tense"]},
        {"id": 496243,  "title": "Parasite",                 "year": 2019, "world": "Korean",         "tones": ["Dark", "Funny", "Tense"]},
        {"id": 545611,  "title": "Everything Everywhere All at Once", "year": 2022, "world": "Hollywood", "tones": ["Mind-bending", "Funny", "Emotional"]},
        {"id": 637,     "title": "Life is Beautiful",        "year": 1997, "world": "European",       "tones": ["Funny", "Emotional", "Dark"]},
        {"id": 194,     "title": "Amelie",                   "year": 2001, "world": "European",       "tones": ["Funny", "Romantic", "Feel-good"]},
    ],
    "Crime": [
        {"id": 238,     "title": "The Godfather",         "year": 1972, "world": "Hollywood",      "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 769,     "title": "Goodfellas",             "year": 1990, "world": "Hollywood",      "tones": ["Dark", "Action-packed", "Tense"]},
        {"id": 680,     "title": "Pulp Fiction",           "year": 1994, "world": "Hollywood",      "tones": ["Dark", "Funny", "Tense"]},
        {"id": 101,     "title": "Se7en",                  "year": 1995, "world": "Hollywood",      "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 496243,  "title": "Parasite",               "year": 2019, "world": "Korean",         "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 11344,    "title": "A Bittersweet Life",     "year": 2005, "world": "Korean",         "tones": ["Dark", "Tense", "Action-packed"]},
        {"id": 598,  "title": "City of God",            "year": 2002, "world": "Latin American", "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 194,     "title": "Amélie",                 "year": 2001, "world": "European",       "tones": ["Feel-good", "Romantic", "Nostalgic"]},
        {"id": 534780,  "title": "Andhadhun",              "year": 2018, "world": "Indian",         "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 146,   "title": "Infernal Affairs",       "year": 2002, "world": "Chinese",        "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 60243,  "title": "A Separation",           "year": 2011, "world": "Middle Eastern", "tones": ["Dark", "Tense", "Emotional"]},
    ],
    "Documentary": [
        {"id": 1667,   "title": "March of the Penguins",   "year": 2005, "world": "Hollywood",      "tones": ["Inspirational", "Feel-good", "Emotional"]},
        {"id": 80767,   "title": "Jiro Dreams of Sushi",   "year": 2011, "world": "Japanese",       "tones": ["Inspirational", "Feel-good", "Nostalgic"]},
        {"id": 407806,  "title": "13th",                   "year": 2016, "world": "Hollywood",      "tones": ["Dark", "Tense", "Inspirational"]},
        {"id": 515042,  "title": "Free Solo",              "year": 2018, "world": "Hollywood",      "tones": ["Tense", "Inspirational", "Action-packed"]},
        {"id": 158999,  "title": "Blackfish",              "year": 2013, "world": "Hollywood",      "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 913823,  "title": "Fire of Love",           "year": 2022, "world": "Hollywood",      "tones": ["Romantic", "Inspirational", "Emotional"]},
        {"id": 84334,   "title": "Searching for Sugarman", "year": 2012, "world": "European",       "tones": ["Inspirational", "Nostalgic", "Emotional"]},
        {"id": 267480,  "title": "The Look of Silence",    "year": 2014, "world": "European",       "tones": ["Dark", "Emotional", "Tense"]},
    ],
    "Drama": [
        {"id": 278,     "title": "The Shawshank Redemption","year": 1994, "world": "Hollywood",      "tones": ["Inspirational", "Emotional", "Feel-good"]},
        {"id": 244786,  "title": "Whiplash",                "year": 2014, "world": "Hollywood",      "tones": ["Tense", "Dark", "Inspirational"]},
        {"id": 376867,  "title": "Moonlight",               "year": 2016, "world": "Hollywood",      "tones": ["Emotional", "Dark", "Nostalgic"]},
        {"id": 496243,  "title": "Parasite",                "year": 2019, "world": "Korean",         "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 26955,   "title": "Oasis",                   "year": 2002, "world": "Korean",         "tones": ["Emotional", "Dark", "Inspirational"]},
        {"id": 77338,   "title": "The Intouchables",        "year": 2011, "world": "European",       "tones": ["Feel-good", "Funny", "Emotional"]},
        {"id": 637,     "title": "Life is Beautiful",       "year": 1997, "world": "European",       "tones": ["Emotional", "Feel-good", "Dark"]},
        {"id": 60243,  "title": "A Separation",            "year": 2011, "world": "Middle Eastern", "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 20453,   "title": "3 Idiots",                "year": 2009, "world": "Indian",         "tones": ["Feel-good", "Inspirational", "Funny"]},
        {"id": 244049,   "title": "Drishyam",                "year": 2013, "world": "Indian",         "tones": ["Tense", "Emotional", "Mind-bending"]},
        {"id": 598,  "title": "City of God",             "year": 2002, "world": "Latin American", "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 265195,  "title": "Wild Tales",              "year": 2014, "world": "Latin American", "tones": ["Dark", "Funny", "Tense"]},
    ],
    "Fantasy": [
        {"id": 120,     "title": "Lord of the Rings: Fellowship",            "year": 2001, "world": "Hollywood",  "tones": ["Inspirational", "Emotional", "Action-packed"]},
        {"id": 671,     "title": "Harry Potter and the Philosopher's Stone", "year": 2001, "world": "Hollywood",  "tones": ["Feel-good", "Nostalgic", "Action-packed"]},
        {"id": 118340,  "title": "Guardians of the Galaxy",                  "year": 2014, "world": "Hollywood",  "tones": ["Funny", "Feel-good", "Action-packed"]},
        {"id": 399055,  "title": "The Shape of Water",                       "year": 2017, "world": "Hollywood",  "tones": ["Romantic", "Dark", "Emotional"]},
        {"id": 129,     "title": "Spirited Away",                            "year": 2001, "world": "Japanese",   "tones": ["Mind-bending", "Emotional", "Nostalgic"]},
        {"id": 128,     "title": "Princess Mononoke",                        "year": 1997, "world": "Japanese",   "tones": ["Dark", "Action-packed", "Emotional"]},
        {"id": 146,   "title": "Crouching Tiger Hidden Dragon",            "year": 2000, "world": "Chinese",    "tones": ["Action-packed", "Romantic", "Emotional"]},
        {"id": 256040,  "title": "Baahubali: The Beginning",                 "year": 2015, "world": "Indian",     "tones": ["Action-packed", "Inspirational", "Feel-good"]},
    ],
    "Horror": [
        {"id": 419430,  "title": "Get Out",          "year": 2017, "world": "Hollywood", "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 694,     "title": "The Shining",       "year": 1980, "world": "Hollywood", "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 346364,  "title": "It",               "year": 2017, "world": "Hollywood", "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 493922,  "title": "Hereditary",        "year": 2018, "world": "Hollywood", "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 447332,  "title": "A Quiet Place",     "year": 2018, "world": "Hollywood", "tones": ["Tense", "Emotional", "Dark"]},
        {"id": 11075,    "title": "Audition",          "year": 1999, "world": "Japanese",  "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 2671,   "title": "Ringu",             "year": 1998, "world": "Japanese",  "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 4552,   "title": "A Tale of Two Sisters", "year": 2003, "world": "Korean","tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 1255,   "title": "The Host",          "year": 2006, "world": "Korean",    "tones": ["Dark", "Funny", "Tense"]},
        {"id": 375012,  "title": "Under the Shadow",  "year": 2016, "world": "Middle Eastern", "tones": ["Dark", "Tense", "Emotional"]},
    ],
    "Mystery": [
        {"id": 807,     "title": "Se7en",              "year": 1995, "world": "Hollywood",      "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 275,     "title": "Fargo",               "year": 1996, "world": "Hollywood",      "tones": ["Dark", "Funny", "Tense"]},
        {"id": 77,      "title": "Memento",             "year": 2000, "world": "Hollywood",      "tones": ["Mind-bending", "Tense", "Dark"]},
        {"id": 745,     "title": "The Sixth Sense",     "year": 1999, "world": "Hollywood",      "tones": ["Mind-bending", "Tense", "Emotional"]},
        {"id": 210577,   "title": "Gone Girl",           "year": 2014, "world": "Hollywood",      "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 146,   "title": "Infernal Affairs",    "year": 2002, "world": "Chinese",        "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 60243,  "title": "A Separation",        "year": 2011, "world": "Middle Eastern", "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 244049,   "title": "Drishyam",            "year": 2013, "world": "Indian",         "tones": ["Tense", "Emotional", "Mind-bending"]},
        {"id": 534780,  "title": "Andhadhun",           "year": 2018, "world": "Indian",         "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 25376,  "title": "The Secret in Their Eyes", "year": 2009, "world": "Latin American", "tones": ["Tense", "Romantic", "Mind-bending"]},
        {"id": 265195,  "title": "Wild Tales",          "year": 2014, "world": "Latin American", "tones": ["Dark", "Funny", "Tense"]},
    ],
    "Romance": [
        {"id": 597,     "title": "Titanic",              "year": 1997, "world": "Hollywood",      "tones": ["Romantic", "Emotional", "Nostalgic"]},
        {"id": 313369,  "title": "La La Land",           "year": 2016, "world": "Hollywood",      "tones": ["Romantic", "Nostalgic", "Emotional"]},
        {"id": 19913,   "title": "500 Days of Summer",   "year": 2009, "world": "Hollywood",      "tones": ["Romantic", "Dark", "Nostalgic"]},
        {"id": 398818,  "title": "Call Me by Your Name", "year": 2017, "world": "European",       "tones": ["Romantic", "Emotional", "Nostalgic"]},
        {"id": 194,     "title": "Amélie",               "year": 2001, "world": "European",       "tones": ["Romantic", "Feel-good", "Nostalgic"]},
        {"id": 637,     "title": "Life is Beautiful",    "year": 1997, "world": "European",       "tones": ["Romantic", "Emotional", "Dark"]},
        {"id": 11178,   "title": "My Sassy Girl",        "year": 2001, "world": "Korean",         "tones": ["Romantic", "Funny", "Emotional"]},
        {"id": 25376,   "title": "The Secret in Their Eyes", "year": 2009, "world": "Latin American", "tones": ["Romantic", "Tense", "Emotional"]},
        {"id": 15917,   "title": "Devdas",               "year": 2002, "world": "Indian",         "tones": ["Romantic", "Dark", "Emotional"]},
        {"id": 7913,   "title": "Rang De Basanti",      "year": 2006, "world": "Indian",         "tones": ["Romantic", "Inspirational", "Emotional"]},
    ],
    "Science Fiction": [
        {"id": 157336,  "title": "Interstellar",          "year": 2014, "world": "Hollywood", "tones": ["Mind-bending", "Emotional", "Tense"]},
        {"id": 603,     "title": "The Matrix",            "year": 1999, "world": "Hollywood", "tones": ["Mind-bending", "Action-packed", "Tense"]},
        {"id": 27205,   "title": "Inception",             "year": 2010, "world": "Hollywood", "tones": ["Mind-bending", "Tense", "Action-packed"]},
        {"id": 335984,  "title": "Blade Runner 2049",     "year": 2017, "world": "Hollywood", "tones": ["Dark", "Mind-bending", "Nostalgic"]},
        {"id": 329865,  "title": "Arrival",               "year": 2016, "world": "Hollywood", "tones": ["Mind-bending", "Emotional", "Tense"]},
        {"id": 545611,  "title": "Everything Everywhere All at Once", "year": 2022, "world": "Hollywood", "tones": ["Mind-bending", "Funny", "Emotional"]},
        {"id": 315011,  "title": "Shin Godzilla",         "year": 2016, "world": "Japanese",  "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 17654,   "title": "District 9",            "year": 2009, "world": "Hollywood", "tones": ["Action-packed", "Dark", "Mind-bending"]},
    ],
    "Thriller": [
        {"id": 77,      "title": "Memento",                  "year": 2000, "world": "Hollywood",      "tones": ["Mind-bending", "Tense", "Dark"]},
        {"id": 274,     "title": "The Silence of the Lambs", "year": 1991, "world": "Hollywood",      "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 210577,   "title": "Gone Girl",                "year": 2014, "world": "Hollywood",      "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 264644,  "title": "Room",                     "year": 2015, "world": "Hollywood",      "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 670,    "title": "Oldboy",                   "year": 2003, "world": "Korean",         "tones": ["Dark", "Mind-bending", "Tense"]},
        {"id": 11344,    "title": "A Bittersweet Life",       "year": 2005, "world": "Korean",         "tones": ["Dark", "Tense", "Action-packed"]},
        {"id": 534780,  "title": "Andhadhun",                "year": 2018, "world": "Indian",         "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 244049,   "title": "Drishyam",                 "year": 2013, "world": "Indian",         "tones": ["Tense", "Emotional", "Mind-bending"]},
        {"id": 60243,  "title": "A Separation",             "year": 2011, "world": "Middle Eastern", "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 375012,  "title": "Under the Shadow",         "year": 2016, "world": "Middle Eastern", "tones": ["Dark", "Tense", "Emotional"]},
        {"id": 25376,  "title": "The Secret in Their Eyes", "year": 2009, "world": "Latin American", "tones": ["Tense", "Romantic", "Mind-bending"]},
        {"id": 146,   "title": "Infernal Affairs",         "year": 2002, "world": "Chinese",        "tones": ["Dark", "Tense", "Mind-bending"]},
    ],
    "War": [
        {"id": 857,     "title": "Saving Private Ryan", "year": 1998, "world": "Hollywood",      "tones": ["Dark", "Action-packed", "Emotional"]},
        {"id": 530915,  "title": "1917",                 "year": 2019, "world": "Hollywood",      "tones": ["Tense", "Action-packed", "Emotional"]},
        {"id": 424,     "title": "Schindler's List",     "year": 1993, "world": "Hollywood",      "tones": ["Dark", "Emotional", "Inspirational"]},
        {"id": 374720,  "title": "Dunkirk",              "year": 2017, "world": "Hollywood",      "tones": ["Tense", "Action-packed", "Dark"]},
        {"id": 28,    "title": "Apocalypse Now",       "year": 1979, "world": "Hollywood",      "tones": ["Dark", "Mind-bending", "Tense"]},
        {"id": 515001,  "title": "Jojo Rabbit",          "year": 2019, "world": "Hollywood",      "tones": ["Funny", "Dark", "Emotional"]},
        {"id": 637,     "title": "Life is Beautiful",    "year": 1997, "world": "European",       "tones": ["Emotional", "Dark", "Feel-good"]},
        {"id": 267480,  "title": "The Look of Silence",  "year": 2014, "world": "European",       "tones": ["Dark", "Emotional", "Tense"]},
        {"id": 7913,   "title": "Rang De Basanti",      "year": 2006, "world": "Indian",         "tones": ["Inspirational", "Emotional", "Dark"]},
    ],
    "Western": [
        {"id": 429,     "title": "The Good, the Bad and the Ugly", "year": 1966, "world": "Hollywood", "tones": ["Tense", "Action-packed", "Nostalgic"]},
        {"id": 273248,  "title": "The Hateful Eight",              "year": 2015, "world": "Hollywood", "tones": ["Dark", "Tense", "Funny"]},
        {"id": 6977,    "title": "No Country for Old Men",         "year": 2007, "world": "Hollywood", "tones": ["Dark", "Tense", "Mind-bending"]},
        {"id": 281957,  "title": "The Revenant",                   "year": 2015, "world": "Hollywood", "tones": ["Dark", "Action-packed", "Tense"]},
        {"id": 68718,   "title": "Django Unchained",               "year": 2012, "world": "Hollywood", "tones": ["Action-packed", "Dark", "Funny"]},
    ],
}

# ── Runtime helper: pick 5 calibration movies for a genre ─────────────────────
# Draws from the user's selected cinema worlds first, then fills with Hollywood.

def pick_calibration_movies(genre: str, selected_worlds: list, selected_subs: list) -> list:
    """
    Given a genre and the user's cinema world preferences,
    return 5 movies that best reflect those worlds.
    Priority: user's selected worlds → Hollywood fallback → any remaining.
    """
    pool = CALIBRATION_POOL.get(genre, [])
    if not pool:
        return []

    # Normalise: "Any" means show a global mix (treat all worlds as selected)
    if not selected_worlds or "Any" in selected_worlds:
        effective_worlds = CINEMA_WORLDS
    else:
        effective_worlds = selected_worlds

    # Remove duplicates by movie id, preserving order
    seen_ids = set()
    preferred = []   # from user's worlds
    fallback  = []   # Hollywood (if not already chosen)
    rest      = []   # anything else

    for m in pool:
        if m["id"] in seen_ids:
            continue
        seen_ids.add(m["id"])
        if m["world"] in effective_worlds:
            preferred.append(m)
        elif m["world"] == "Hollywood":
            fallback.append(m)
        else:
            rest.append(m)

    combined = preferred + fallback + rest
    # Deduplicate again (a movie might appear in both preferred and fallback)
    final, final_ids = [], set()
    for m in combined:
        if m["id"] not in final_ids:
            final.append(m)
            final_ids.add(m["id"])
        if len(final) == 5:
            break
    return final

# Keep CALIBRATION_MOVIES as a simple alias resolved at calibration time
# (build_taste_profile still needs a lookup — we generate it dynamically below)
CALIBRATION_MOVIES = CALIBRATION_POOL  # same structure, used for tone/genre lookup

WILDCARD_MOVIES = [
    {"id": 496243, "title": "Parasite",                        "year": 2019, "genre": "Thriller/Drama",   "tones": ["Dark", "Tense", "Mind-bending"]},
    {"id": 545611, "title": "Everything Everywhere All at Once","year": 2022, "genre": "Sci-Fi/Comedy",   "tones": ["Mind-bending", "Funny", "Emotional"]},
    {"id": 77338,  "title": "The Intouchables",                "year": 2011, "genre": "Drama/Comedy",     "tones": ["Feel-good", "Funny", "Emotional"]},
    {"id": 244786, "title": "Whiplash",                        "year": 2014, "genre": "Drama/Music",      "tones": ["Tense", "Dark", "Inspirational"]},
    {"id": 313369, "title": "La La Land",                      "year": 2016, "genre": "Romance/Musical",  "tones": ["Romantic", "Nostalgic", "Emotional"]},
]

TONES = ["Dark", "Funny", "Feel-good", "Tense", "Romantic",
         "Inspirational", "Mind-bending", "Nostalgic", "Action-packed", "Emotional"]

ERAS = ["New releases (2020s)", "Modern (2010s)", "2000s", "Classics (pre-2000)", "Any era"]

RUNTIME_OPTIONS = ["Short (under 90 min)", "Medium (90–120 min)", "Long (2hrs+)", "Any length"]

TMDB_POSTER_BASE = "https://image.tmdb.org/t/p/w342"

# ── Session state init ────────────────────────────────────────────────────────

def init_state():
    defaults = {
        "screen": "welcome",
        "user_id": None,              # DB user id once logged in
        "user_name": "",
        "is_new_user": True,          # False if returning user with saved profile
        "watcher_type": "",
        "cinema_worlds": [],
        "cinema_subs": [],
        "selected_genres": [],
        "calibration_ratings": {},
        "wildcard_ratings": {},
        "current_genre_idx": 0,
        "fetched_wildcards": False,
        "taste_profile": {},
        "recommendations": [],
        "reco_iteration": 0,          # 0 = first batch, 1 = second batch (max)
        "previous_recos": [],         # titles from first batch to exclude in second
        "req_genre": "",
        "req_tone": "",
        "req_runtime": "",
        "req_era": "",
        "taste_profile": {},          # built after calibration
        "recommendations": [],        # final AI recommendations
        "req_genre": "",
        "req_tone": "",
        "req_runtime": "",
        "req_era": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()
create_tables()

# ── Helper: logo ──────────────────────────────────────────────────────────────

def logo_header():
    st.markdown('<div class="wm-logo">Watch<span>MatcH</span></div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

# ── Helper: render progress bar ───────────────────────────────────────────────

def progress_bar(pct: float, label: str = ""):
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:1rem;margin-bottom:1rem;">
        <div class="wm-progress-wrap" style="flex:1">
            <div class="wm-progress-fill" style="width:{pct}%"></div>
        </div>
        <span style="color:#8686AC;font-size:0.78rem;white-space:nowrap;font-family:'Raleway',sans-serif">{label}</span>
    </div>
    """, unsafe_allow_html=True)

# ── Helper: movie poster ──────────────────────────────────────────────────────

def get_poster(movie_id: int, fallback_title: str = "") -> str:
    """Get poster URL. Tries DB cache first, then TMDb API, then SVG fallback."""
    import requests, base64
    try:
        conn = get_connection()
        row = conn.execute("SELECT poster_path FROM movies WHERE id=?", (movie_id,)).fetchone()
        conn.close()
        if row and row["poster_path"]:
            return f"{TMDB_POSTER_BASE}{row['poster_path']}"
    except Exception:
        pass
    try:
        api_key = os.environ.get("TMDB_API_KEY", "")
        if api_key:
            resp = requests.get(
                f"https://api.themoviedb.org/3/movie/{movie_id}",
                params={"api_key": api_key}, timeout=8
            )
            if resp.status_code == 200:
                data = resp.json()
                path = data.get("poster_path")
                if path:
                    try:
                        conn = get_connection()
                        exists = conn.execute("SELECT id FROM movies WHERE id=?", (movie_id,)).fetchone()
                        if exists:
                            conn.execute("UPDATE movies SET poster_path=? WHERE id=?", (path, movie_id))
                        else:
                            from datetime import datetime
                            conn.execute("""
                                INSERT OR IGNORE INTO movies
                                (id,title,original_title,overview,release_year,runtime_minutes,
                                 poster_path,backdrop_path,popularity,vote_average,vote_count,
                                 original_language,adult,fetched_at)
                                VALUES (?,?,NULL,NULL,NULL,NULL,?,NULL,NULL,NULL,NULL,NULL,0,?)
                            """, (movie_id, data.get("title", fallback_title), path,
                                  datetime.utcnow().isoformat()))
                        conn.commit()
                        conn.close()
                    except Exception:
                        pass
                    return f"{TMDB_POSTER_BASE}{path}"
    except Exception:
        pass
    # SVG fallback — film roll icon style
    label = (fallback_title[:16] + "...") if len(fallback_title) > 16 else fallback_title
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="342" height="513" viewBox="0 0 342 513">
  <rect width="342" height="513" fill="#ECEAF7"/>
  <g transform="translate(121,156)" fill="none" stroke="#C8C0E8" stroke-width="2" stroke-linecap="round">
    <rect width="100" height="100" rx="6"/>
    <circle cx="50" cy="50" r="24"/>
    <circle cx="50" cy="50" r="9" fill="#C8C0E8" stroke="none"/>
    <rect x="10" y="0" width="8" height="14" rx="2"/>
    <rect x="41" y="0" width="8" height="14" rx="2"/>
    <rect x="72" y="0" width="8" height="14" rx="2"/>
    <rect x="10" y="86" width="8" height="14" rx="2"/>
    <rect x="41" y="86" width="8" height="14" rx="2"/>
    <rect x="72" y="86" width="8" height="14" rx="2"/>
  </g>
  <text x="171" y="318" font-family="sans-serif" font-size="13" text-anchor="middle" fill="#8686AC" font-weight="600">{label}</text>
</svg>'''
    b64 = base64.b64encode(svg.encode()).decode()
    return f"data:image/svg+xml;base64,{b64}"


# ── Helper: save all ratings to DB ───────────────────────────────────────────

RATING_SCORE = {"❤️ Loved it": 9.0, "👍 Liked it": 7.0, "👎 Didn't like it": 3.0, "🤷 Haven't seen it": None}

def save_ratings_to_db():
    all_calibration = {}
    for movies in CALIBRATION_POOL.values():
        for m in movies:
            all_calibration[m["id"]] = m
    for m in WILDCARD_MOVIES:
        all_calibration[m["id"]] = m

    user_id = st.session_state.get("user_id")

    def _ensure_movie_exists(movie_id):
        conn = get_connection()
        exists = conn.execute("SELECT id FROM movies WHERE id=?", (movie_id,)).fetchone()
        conn.close()
        if not exists:
            m = all_calibration.get(movie_id, {})
            from datetime import datetime as dt
            upsert_movie({
                "id": movie_id, "title": m.get("title", str(movie_id)),
                "original_title": None, "overview": None,
                "release_year": m.get("year"), "runtime_minutes": None,
                "poster_path": None, "backdrop_path": None,
                "popularity": None, "vote_average": None, "vote_count": None,
                "original_language": None, "adult": 0,
                "fetched_at": dt.utcnow().isoformat(),
            })

    for movie_id_str, rating_str in st.session_state.calibration_ratings.items():
        score = RATING_SCORE.get(rating_str)
        if score is None:
            continue
        movie_id = int(movie_id_str)
        try:
            _ensure_movie_exists(movie_id)
            rate_movie(movie_id, score, notes=rating_str)
            if user_id:
                save_user_rating(user_id, movie_id, score, source="calibration", notes=rating_str)
        except Exception as e:
            st.warning(f"Could not save calibration rating for {movie_id_str}: {e}")

    for movie_id_str, rating_str in st.session_state.wildcard_ratings.items():
        score = RATING_SCORE.get(rating_str)
        if score is None:
            continue
        movie_id = int(movie_id_str)
        try:
            _ensure_movie_exists(movie_id)
            rate_movie(movie_id, score, notes=rating_str)
            if user_id:
                save_user_rating(user_id, movie_id, score, source="wildcard", notes=rating_str)
        except Exception as e:
            st.warning(f"Could not save wildcard rating for {movie_id_str}: {e}")

# ── Helper: build taste profile ───────────────────────────────────────────────

def build_taste_profile() -> dict:
    """Analyse ratings and build a taste profile dict including tone preferences."""
    genre_scores = {}
    tone_scores  = {}   # tone → list of scores from movies that have that tone
    loved_movies = []
    disliked_movies = []

    # Build lookup: movie_id → movie dict
    all_calibration = {}
    for movies in CALIBRATION_MOVIES.values():
        for m in movies:
            all_calibration[m["id"]] = m
    for m in WILDCARD_MOVIES:
        all_calibration[m["id"]] = m

    # Build reverse lookup: movie_id → which genre it belongs to in CALIBRATION_MOVIES
    # If a movie appears in multiple genres, we only want the first match (its primary home).
    # This prevents double-counting when the same ID appears across genres.
    movie_id_to_genre = {}
    for genre, movies in CALIBRATION_MOVIES.items():
        for m in movies:
            if m["id"] not in movie_id_to_genre:
                movie_id_to_genre[m["id"]] = genre

    # Only score calibration ratings against the genre the user picked them from.
    # Use selected_genres to know which genres were shown, and match movie IDs
    # to the correct genre rather than scanning all genres.
    selected_genres = st.session_state.selected_genres

    for movie_id_str, rating_str in st.session_state.calibration_ratings.items():
        movie_id = int(movie_id_str)
        score = RATING_SCORE.get(rating_str)
        if score is None:
            continue

        movie = all_calibration.get(movie_id)
        if not movie:
            continue

        # ── Genre scoring — attribute to the correct genre only ────────────
        genre = movie_id_to_genre.get(movie_id)
        if genre and genre in selected_genres:
            genre_scores.setdefault(genre, []).append(score)

        # ── Tone scoring ───────────────────────────────────────────────────
        for tone in movie.get("tones", []):
            tone_scores.setdefault(tone, []).append(score)

        # ── Loved / disliked movie lists ───────────────────────────────────
        if score >= 9.0:
            loved_movies.append(movie["title"])
        elif score <= 3.0:
            disliked_movies.append(movie["title"])

    # ── Process wildcard ratings separately (no genre attribution needed) ──
    for movie_id_str, rating_str in st.session_state.wildcard_ratings.items():
        movie_id = int(movie_id_str)
        score = RATING_SCORE.get(rating_str)
        if score is None:
            continue

        movie = all_calibration.get(movie_id)
        if not movie:
            continue

        # Wildcards only feed tone scores, not genre scores
        for tone in movie.get("tones", []):
            tone_scores.setdefault(tone, []).append(score)

        if score >= 9.0:
            loved_movies.append(movie["title"])
        elif score <= 3.0:
            disliked_movies.append(movie["title"])

    # ── Summarise genres ───────────────────────────────────────────────────
    genre_avg = {g: sum(s)/len(s) for g, s in genre_scores.items() if s}
    liked_genres    = [g for g, avg in genre_avg.items() if avg >= 6.0]
    disliked_genres = [g for g, avg in genre_avg.items() if avg < 5.0]

    # ── Summarise tones ────────────────────────────────────────────────────
    tone_avg = {t: sum(s)/len(s) for t, s in tone_scores.items() if s}
    # Rank tones by average score, take top ones the user clearly enjoys
    liked_tones    = sorted([t for t, avg in tone_avg.items() if avg >= 7.0],
                            key=lambda t: tone_avg[t], reverse=True)
    disliked_tones = [t for t, avg in tone_avg.items() if avg < 4.5]

    # ── Save everything to DB ──────────────────────────────────────────────
    try:
        for genre in liked_genres:
            set_preference("genre", genre, "like", round(genre_avg.get(genre, 7.0) / 10, 2))
        for genre in disliked_genres:
            set_preference("genre", genre, "dislike", 1.0)
        for tone in liked_tones:
            set_preference("tone", tone, "like", round(tone_avg.get(tone, 7.0) / 10, 2))
        for tone in disliked_tones:
            set_preference("tone", tone, "dislike", 1.0)
    except Exception as e:
        st.warning(f"Could not save preferences to DB: {e}")

    profile = {
        "watcher_type":    st.session_state.watcher_type,
        "cinema_worlds":   st.session_state.cinema_worlds,
        "cinema_subs":     st.session_state.cinema_subs,
        "selected_genres": st.session_state.selected_genres,
        "liked_genres":    liked_genres,
        "disliked_genres": disliked_genres,
        "liked_tones":     liked_tones,
        "disliked_tones":  disliked_tones,
        "tone_avg_scores": tone_avg,
        "loved_movies":    loved_movies,
        "disliked_movies": disliked_movies,
        "genre_avg_scores":genre_avg,
    }
    st.session_state.taste_profile = profile

    # Persist to DB so returning users don't need to redo onboarding
    user_id = st.session_state.get("user_id")
    if user_id:
        try:
            save_user_profile(user_id, profile)
        except Exception as e:
            pass  # Don't crash if DB save fails

    return profile

# ── Helper: get movies from TMDb for recommendation ───────────────────────────

def fetch_movies_for_recommendation(genre: str, era: str) -> list[dict]:
    """Fetch movies from TMDb matching genre, era, and cinema world preferences."""
    genre_id = GENRE_IDS.get(genre)
    if not genre_id:
        return []

    # Map era to year range
    year_params = {}
    if "2020s" in era:
        year_params = {"primary_release_date.gte": "2020-01-01"}
    elif "2010s" in era:
        year_params = {"primary_release_date.gte": "2010-01-01", "primary_release_date.lte": "2019-12-31"}
    elif "2000s" in era:
        year_params = {"primary_release_date.gte": "2000-01-01", "primary_release_date.lte": "2009-12-31"}
    elif "pre-2000" in era or "Classics" in era:
        year_params = {"primary_release_date.lte": "1999-12-31"}

    # Map cinema world preferences to TMDb language codes
    world_to_lang = {
        "Korean": "ko", "Japanese": "ja", "Chinese": "zh",
        "Hindi": "hi", "Tamil": "ta", "Telugu": "te",
        "Malayalam": "ml", "Kannada": "kn", "Bengali": "bn",
        "French": "fr", "Spanish": "es", "Italian": "it",
        "German": "de", "Scandinavian": "sv",
    }
    cinema_worlds = st.session_state.cinema_worlds
    cinema_subs   = st.session_state.cinema_subs

    # Determine language filter — subs take priority over parent worlds
    lang_filter = None
    if "Any" not in cinema_worlds and cinema_worlds:
        # Check subs first (more specific)
        for sub in cinema_subs:
            if sub in world_to_lang:
                lang_filter = world_to_lang[sub]
                break
        # Fall back to parent world if no sub maps to a language
        if not lang_filter:
            for world in cinema_worlds:
                if world in world_to_lang:
                    lang_filter = world_to_lang[world]
                    break

    params = {
        "with_genres": genre_id,
        "sort_by": "vote_average.desc",
        "vote_count.gte": 200,
        "page": 1,
        **year_params
    }
    if lang_filter:
        params["with_original_language"] = lang_filter

    try:
        data = _get("discover/movie", params)
        results = data.get("results", [])[:20]

        # If language filter returned too few results, top up with global results
        if lang_filter and len(results) < 10:
            fallback_params = {**params}
            del fallback_params["with_original_language"]
            fb_data = _get("discover/movie", fallback_params)
            fb_results = fb_data.get("results", [])
            existing_ids = {r["id"] for r in results}
            for r in fb_results:
                if r["id"] not in existing_ids:
                    results.append(r)
                if len(results) >= 20:
                    break

        for r in results:
            from fetcher import _parse_movie, upsert_genres
            try:
                upsert_movie(_parse_movie(r))
                # Must upsert genres BEFORE linking to satisfy FK constraint
                genre_objs = [{"id": gid, "name": ""} for gid in r.get("genre_ids", [])]
                if genre_objs:
                    upsert_genres(genre_objs)
                    link_movie_genres(r["id"], r.get("genre_ids", []))
            except Exception:
                pass  # skip individual movie failures silently
        return results
    except Exception as e:
        st.error(f"Could not fetch movies: {e}")
        return []

# ── Helper: call Claude for recommendations ───────────────────────────────────

def get_ai_recommendations(movies: list, profile: dict, genre: str, tone: str,
                            runtime: str, era: str, exclude_titles: list = None) -> list:
    """Send rich taste profile + available movies to Claude, get back 5 recommendations."""

    movie_list_text = "\n".join([
        f"- {m.get('title', '?')} ({str(m.get('release_date',''))[:4]}) | "
        f"Rating: {m.get('vote_average','?')} | Overview: {m.get('overview','')[:150]}"
        for m in movies
    ])

    is_lover      = profile.get("watcher_type") == "movie_lover"
    cinema_worlds = st.session_state.cinema_worlds
    cinema_subs   = st.session_state.cinema_subs

    # ── Cinema world preference text ──────────────────────────────────────────
    if "Any" in cinema_worlds:
        cinema_pref_text = "Open to all cinema traditions globally"
        cinema_order_text = "Mix freely across all world cinemas."
    elif cinema_worlds:
        world_str = ", ".join(cinema_worlds)
        sub_str   = f" (specifically: {', '.join(cinema_subs)})" if cinema_subs else ""
        cinema_pref_text  = f"{world_str}{sub_str}"
        primary = cinema_subs if cinema_subs else cinema_worlds
        cinema_order_text = (
            f"Aim for at least 2-3 films from: {', '.join(primary)}. "
            f"Never give all 5 from the same world. "
            f"Only include Hollywood/other worlds if they are exceptional matches."
        )
    else:
        cinema_pref_text  = "Not specified"
        cinema_order_text = "Mix across cinema traditions."

    # ── Tone scores with weights ──────────────────────────────────────────────
    tone_avg = profile.get("tone_avg_scores", {})
    if tone_avg:
        sorted_tones = sorted(tone_avg.items(), key=lambda x: x[1], reverse=True)
        tone_lines = []
        for t, score in sorted_tones:
            if score >= 8.5:
                label = "🔥 Strong love"
            elif score >= 7.0:
                label = "✅ Like"
            elif score >= 5.0:
                label = "😐 Neutral"
            elif score >= 3.5:
                label = "⚠️  Mild dislike"
            else:
                label = "❌ Strong dislike"
            tone_lines.append(f"  {t}: {score:.1f}/10 ({label})")
        tone_scores_text = "\n".join(tone_lines)
    else:
        tone_scores_text = "  Not enough data yet"

    # ── Loved movies common signal ─────────────────────────────────────────────
    loved = profile.get("loved_movies", [])
    disliked = profile.get("disliked_movies", [])
    if loved:
        # Extract what tones the loved movies share using our calibration data
        loved_tones = {}
        all_pool = {m["id"]: m for movies in CALIBRATION_POOL.values() for m in movies}
        all_pool.update({m["id"]: m for m in WILDCARD_MOVIES})
        for movie_id_str, rating_str in {**st.session_state.calibration_ratings,
                                          **st.session_state.wildcard_ratings}.items():
            if rating_str == "Loved it":
                movie = all_pool.get(int(movie_id_str), {})
                for t in movie.get("tones", []):
                    loved_tones[t] = loved_tones.get(t, 0) + 1
        if loved_tones:
            top_loved_tones = sorted(loved_tones.items(), key=lambda x: x[1], reverse=True)[:3]
            loved_signal = f"Common signal across loved films: {', '.join(t for t,_ in top_loved_tones)}"
        else:
            loved_signal = ""
        loved_text = f"{', '.join(loved[:6])}. {loved_signal}"
    else:
        loved_text = "None yet"

    # ── Tone conflict detection ───────────────────────────────────────────────
    conflict_text = ""
    if tone_avg:
        tonight_tone_score = tone_avg.get(tone, None)
        if tonight_tone_score is not None and tonight_tone_score < 5.0:
            conflict_text = (
                f"\n⚠️  TONE CONFLICT: The user requested '{tone}' tonight but their profile "
                f"shows they generally dislike this tone (avg score: {tonight_tone_score:.1f}/10). "
                f"Recommend films that technically fit '{tone}' but are elevated by the tones "
                f"they DO love: {', '.join(profile.get('liked_tones', [])[:3])}."
            )

    # ── Exclude titles for "5 more" ───────────────────────────────────────────
    exclude_text = ""
    if exclude_titles:
        exclude_text = (
            f"\nDO NOT recommend these films (user already saw them and wants different picks): "
            f"{', '.join(exclude_titles)}\n"
        )

    prompt = f"""You are WatchMatch, a brilliant personal movie recommendation engine with deep knowledge of world cinema.

═══ USER PROFILE ═══

Name: {st.session_state.user_name}
Watcher type: {"🎯 Movie Lover — prioritise depth, originality, hidden gems over mainstream picks" if is_lover else "🍿 Casual Watcher — crowd-pleasers and accessible films are great"}
Cinema world preferences: {cinema_pref_text}

Favourite genres chosen: {', '.join(profile.get('selected_genres', []))}
Genres rated highly: {', '.join(profile.get('liked_genres', [])) or 'none'}
Genres disliked: {', '.join(profile.get('disliked_genres', [])) or 'none'}

═══ TONE DNA (derived from every film they rated — treat as personality, not just preference) ═══

{tone_scores_text}

CRITICAL: These tone scores cross ALL genres. A 9.0 on "Emotional" means they want emotional depth
even in a Comedy or Action film. A 2.0 on "Tense" means avoid tense films even if it's a Thriller night.
Weight these as WHO THIS PERSON IS, not just what they like tonight.{conflict_text}

═══ FILMS THEY LOVED (style anchors) ═══

{loved_text}

Films they disliked: {', '.join(disliked[:5]) or 'none'}

Use the loved films as a style compass. If they loved Forrest Gump and 3 Idiots,
they gravitate toward films with warmth and emotional resonance even across genres.

═══ CINEMA WORLD INTELLIGENCE ═══

{cinema_order_text}
{"Note: They have specific regional preferences — " + ", ".join(cinema_subs) + ". Prioritise these over the broader parent world (e.g. Tamil/Malayalam over generic 'Indian', French over generic 'European')." if cinema_subs else ""}

═══ TONIGHT'S REQUEST ═══

Genre: {genre}
Tone: {tone}
Runtime: {runtime}
Era: {era}
{exclude_text}
═══ AVAILABLE MOVIES FROM TMDB ═══

{movie_list_text}

═══ YOUR TASK ═══

Pick exactly 5 movies from the list above.
- Match tonight's request (genre/tone/runtime/era) as the starting filter
- Then filter through their TONE DNA — a film that clashes with their deep tone preferences should be skipped even if it fits the genre perfectly
- Apply cinema world preference as a mix guide, not an absolute filter
- {"Avoid the most obvious mainstream picks — this person wants films with depth" if is_lover else "Prioritise accessible, crowd-pleasing films"}
- Each recommendation must feel personally justified, not generic

Respond ONLY with a JSON array. No preamble, no markdown fences. Format:
[
  {{
    "title": "Movie Title",
    "year": "2019",
    "reason": "2-3 sentences explaining why THIS film matches THIS user specifically. Reference their tone preferences, loved films, or cinema world preferences by name.",
    "tone_match": "Primary tone of this film",
    "hidden_gem": true
  }}
]"""

    try:
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )
        text = message.content[0].text.strip()
        text = text.replace("```json", "").replace("```", "").strip()
        return json.loads(text)
    except Exception as e:
        st.error(f"AI recommendation error: {e}")
        return []

# ══════════════════════════════════════════════════════════════════════════════
# SCREENS
# ══════════════════════════════════════════════════════════════════════════════

# ── SCREEN 1: Welcome ─────────────────────────────────────────────────────────

def screen_welcome():
    col_left, col_right = st.columns([1.1, 1], gap="large")

    with col_left:
        st.markdown("""
        <div style="
            display:flex;
            flex-direction:column;
            justify-content:center;
            min-height:420px;
            padding: 2rem 1rem 2rem 0;
            gap: 0;
        ">
            <div style="font-family:'Raleway',sans-serif;font-size:1.5rem;font-weight:700;color:#272757;padding:2.2rem 0;border-bottom:0.5px solid #D8D4EF;">
                Personalised to your taste
            </div>
            <div style="font-family:'Raleway',sans-serif;font-size:1.5rem;font-weight:700;color:#272757;padding:2.2rem 0;border-bottom:0.5px solid #D8D4EF;">
                Not just popular right now
            </div>
            <div style="font-family:'Raleway',sans-serif;font-size:1.5rem;font-weight:700;color:#272757;padding:2.2rem 0;border-bottom:0.5px solid #D8D4EF;">
                Learns what you actually like
            </div>
            <div style="font-family:'Raleway',sans-serif;font-size:1.5rem;font-weight:700;color:#272757;padding:2.2rem 0;">
                5 perfect picks every time
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_right:
        st.markdown("""
        <div style="text-align:center;margin-bottom:20px;padding-top:1rem">
            <div class="wm-logo" style="font-size:2.4rem;display:block">Watch<span>MatcH</span></div>
            <div style="font-family:'Raleway',sans-serif;font-size:0.92rem;color:#8686AC;margin-top:6px">
                Movies matched for you, only you.
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown('<div class="wm-card" style="margin-top:0">', unsafe_allow_html=True)

        username = st.text_input("Username", placeholder="Let us help remember you",
                                  key="login_username")
        if username.strip():
            exists = username_exists(username.strip())
            if exists:
                st.markdown('<div style="color:#7B52B8;font-size:0.82rem;font-family:Raleway,sans-serif;margin-top:-8px;margin-bottom:8px">Welcome back! Enter your PIN to continue.</div>', unsafe_allow_html=True)
                mode = "login"
            else:
                st.markdown('<div style="color:#2a5c3f;font-size:0.82rem;font-family:Raleway,sans-serif;margin-top:-8px;margin-bottom:8px">Username available — choose a PIN to register.</div>', unsafe_allow_html=True)
                mode = "register"
        else:
            mode = None

        pin = st.text_input("PIN", placeholder="Pick 4 numbers you can remember",
                             type="password", max_chars=4, key="login_pin")

        st.markdown("<br>", unsafe_allow_html=True)
        btn_label = "Login →" if mode == "login" else "Let's Go →"
        if st.button(btn_label, disabled=(mode is None), use_container_width=True):
            if not username.strip():
                st.warning("Please enter a username.")
            elif not pin.strip() or not pin.strip().isdigit() or len(pin.strip()) != 4:
                st.warning("PIN must be exactly 4 digits.")
            else:
                if mode == "login":
                    try:
                        user = login_user(username.strip(), pin.strip())
                        if user is None:
                            st.error("Incorrect PIN. Try again.")
                        else:
                            st.session_state.user_id   = user["id"]
                            st.session_state.user_name = user["username"]
                            saved = load_user_profile(user["id"])
                            if saved:
                                st.session_state.watcher_type    = saved.get("watcher_type", "")
                                st.session_state.cinema_worlds   = saved.get("cinema_worlds", [])
                                st.session_state.cinema_subs     = saved.get("cinema_subs", [])
                                st.session_state.selected_genres = saved.get("selected_genres", [])
                                st.session_state.taste_profile   = saved
                                st.session_state.screen = "returning_user"
                            else:
                                st.session_state.screen = "watcher_type"
                            st.rerun()
                    except ValueError as e:
                        st.error(str(e))
                else:
                    try:
                        user = register_user(username.strip(), pin.strip())
                        st.session_state.user_id   = user["id"]
                        st.session_state.user_name = user["username"]
                        st.session_state.screen    = "watcher_type"
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))

        st.markdown('</div>', unsafe_allow_html=True)

# ── SCREEN: Returning user ────────────────────────────────────────────────────

def screen_returning_user():
    logo_header()
    profile = st.session_state.taste_profile
    name    = st.session_state.user_name

    st.markdown(f'<div class="wm-eyebrow">Welcome back</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="wm-title">Hey {name}!</div>', unsafe_allow_html=True)
    st.markdown("""<div class="wm-sub">Your taste profile is ready. Jump straight to tonight's picks.</div>""", unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    worlds = st.session_state.cinema_worlds
    subs   = st.session_state.cinema_subs
    display = subs if subs else worlds
    with col1:
        _profile_card("The world you love", display[:4], "Not set")
    with col2:
        _profile_card("Your Go-tos", profile.get("liked_genres", [])[:4], "None yet")
    with col3:
        _profile_card("Locked in on", profile.get("liked_tones", [])[:4], "None yet")

    st.markdown("<br>", unsafe_allow_html=True)
    col_a, col_b = st.columns([2, 1])
    with col_a:
        if st.button("Let's get you matched tonight →", type="primary"):
            st.session_state.screen = "movie_request"
            st.rerun()
    with col_b:
        if st.button("Redo my profile", type="secondary"):
            st.session_state.watcher_type    = ""
            st.session_state.cinema_worlds   = []
            st.session_state.cinema_subs     = []
            st.session_state.selected_genres = []
            st.session_state.calibration_ratings = {}
            st.session_state.wildcard_ratings    = {}
            st.session_state.taste_profile       = {}
            st.session_state.screen = "watcher_type"
            st.rerun()

# ── SCREEN 2: Watcher type ────────────────────────────────────────────────────

def screen_watcher_type():
    logo_header()
    progress_bar(15, "Step 1 of 6")
    st.markdown(f'<div class="wm-eyebrow">Hey {st.session_state.user_name}</div>', unsafe_allow_html=True)
    st.markdown('<div class="wm-title">First things first.</div>', unsafe_allow_html=True)
    st.markdown('<div class="wm-sub">Are you a movie lover or a casual watcher?</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("""
        <div class="wm-card" style="min-height:200px;padding:2rem 1.75rem">
            <div style="font-family:'Raleway',sans-serif;font-size:1.2rem;font-weight:700;color:#0F0E47;margin-bottom:12px">Movie Lover</div>
            <div style="font-size:0.92rem;color:#505081;line-height:1.7">You watch intentionally. You have opinions. You notice directors, cinematography, pacing. Films aren't just entertainment — they're an experience.</div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("This is me — Movie Lover", key="ml", use_container_width=True):
            st.session_state.watcher_type = "movie_lover"
            st.session_state.screen = "cinema_world"
            st.rerun()

    with col2:
        st.markdown("""
        <div class="wm-card" style="min-height:200px;padding:2rem 1.75rem">
            <div style="font-family:'Raleway',sans-serif;font-size:1.2rem;font-weight:700;color:#0F0E47;margin-bottom:12px">Casual Watcher</div>
            <div style="font-size:0.92rem;color:#505081;line-height:1.7">You watch to unwind. You want a good story and good vibes. You don't need to analyse — you just want to enjoy the evening.</div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("This is me — Casual Watcher", key="cw", use_container_width=True):
            st.session_state.watcher_type = "casual"
            st.session_state.screen = "cinema_world"
            st.rerun()

# ── SCREEN 3: Cinema World Selection ─────────────────────────────────────────

def screen_cinema_world():
    logo_header()
    progress_bar(22, "Step 2 of 6")
    st.markdown('<div class="wm-title">Tell us your favourite Cinema Worlds.</div>', unsafe_allow_html=True)
    st.markdown('<div class="wm-sub">Pick as many as you like — then dive deeper into sub-regions.</div>', unsafe_allow_html=True)

    selected_worlds = st.session_state.cinema_worlds
    selected_subs   = st.session_state.cinema_subs

    cols = st.columns(3)
    for i, world in enumerate(CINEMA_WORLDS):
        with cols[i % 3]:
            is_sel = world in selected_worlds
            label  = f"✓ {world}" if is_sel else world
            if st.button(label, key=f"world_{world}",
                         type="primary" if is_sel else "secondary",
                         use_container_width=True):
                if world == "Any":
                    st.session_state.cinema_worlds = ["Any"]
                    st.session_state.cinema_subs   = []
                else:
                    if "Any" in selected_worlds:
                        selected_worlds.remove("Any")
                    if is_sel:
                        selected_worlds.remove(world)
                        for sub in CINEMA_SUBS.get(world, []):
                            if sub in selected_subs:
                                selected_subs.remove(sub)
                    else:
                        selected_worlds.append(world)
                    st.session_state.cinema_worlds = selected_worlds
                    st.session_state.cinema_subs   = selected_subs
                st.rerun()

    expandable_worlds = [w for w in selected_worlds if w in CINEMA_SUBS]
    if expandable_worlds:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div style="font-family:Raleway,sans-serif;font-size:0.82rem;font-weight:600;color:#505081;margin-bottom:8px;text-transform:uppercase;letter-spacing:.05em">Narrow it down</div>', unsafe_allow_html=True)
        for world in expandable_worlds:
            subs = CINEMA_SUBS[world]
            st.markdown(f'<div style="font-size:0.78rem;color:#8686AC;margin-bottom:6px;font-family:Raleway,sans-serif">{world}</div>', unsafe_allow_html=True)
            sub_cols = st.columns(len(subs))
            for j, sub in enumerate(subs):
                with sub_cols[j]:
                    is_sub_sel = sub in selected_subs
                    if st.button(f"✓ {sub}" if is_sub_sel else sub,
                                 key=f"sub_{sub}",
                                 type="primary" if is_sub_sel else "secondary",
                                 use_container_width=True):
                        if is_sub_sel:
                            selected_subs.remove(sub)
                        else:
                            selected_subs.append(sub)
                        st.session_state.cinema_subs = selected_subs
                        st.rerun()
            st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    col_back, col_next = st.columns([1, 3])
    with col_back:
        if st.button("← Back", key="cw_back", type="secondary"):
            st.session_state.screen = "watcher_type"
            st.rerun()
    with col_next:
        if st.button("Pick my Genres →", disabled=len(selected_worlds) == 0):
            try:
                for w in selected_worlds:
                    set_preference("cinema_world", w, "like", 1.0)
                for s in selected_subs:
                    set_preference("cinema_sub", s, "like", 1.0)
            except Exception:
                pass
            st.session_state.screen = "pick_genres"
            st.rerun()

# ── SCREEN 4: Pick genres ─────────────────────────────────────────────────────

def screen_pick_genres():
    logo_header()
    progress_bar(30, "Step 3 of 6")
    st.markdown('<div class="wm-title">Tell us your Go-to Genres — Pick any 5.</div>', unsafe_allow_html=True)

    selected = st.session_state.selected_genres
    cols = st.columns(3)
    for i, genre in enumerate(GENRES):
        with cols[i % 3]:
            is_sel = genre in selected
            if st.button(f"✓ {genre}" if is_sel else genre,
                         key=f"genre_{genre}",
                         type="primary" if is_sel else "secondary",
                         use_container_width=True):
                if is_sel:
                    selected.remove(genre)
                else:
                    if len(selected) < 5:
                        selected.append(genre)
                    else:
                        st.toast("You can only pick 5 genres!", icon="⚠️")
                st.session_state.selected_genres = selected
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f'<div style="font-family:Raleway,sans-serif;font-size:0.85rem;color:#8686AC">{len(selected)}/5 selected — {", ".join(selected) if selected else "none yet"}</div>', unsafe_allow_html=True)

    if len(selected) == 5:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Rate these Films →"):
            st.session_state.current_genre_idx = 0
            st.session_state.screen = "calibrate"
            st.rerun()

# ── SCREEN 5: Calibration ─────────────────────────────────────────────────────

def screen_calibrate():
    genres = st.session_state.selected_genres
    idx    = st.session_state.current_genre_idx
    genre  = genres[idx]
    movies = pick_calibration_movies(genre, st.session_state.cinema_worlds, st.session_state.cinema_subs)

    logo_header()
    pct = 30 + (idx / 5) * 35
    progress_bar(pct, f"Genre {idx+1} of 5")

    # Title row + Skip/Next button top-right
    title_col, btn_col = st.columns([3, 1])
    with title_col:
        st.markdown('<div class="wm-title">Tell us about these films.</div>', unsafe_allow_html=True)
        st.markdown('<div class="wm-sub">The more you tell us, the more we understand.</div>', unsafe_allow_html=True)
    with btn_col:
        st.markdown("<br>", unsafe_allow_html=True)
        btn_label = "Next Genre →" if idx < 4 else "Wildcard Round →"
        if st.button(btn_label, key="cal_next_top"):
            if idx < 4:
                st.session_state.current_genre_idx += 1
                st.rerun()
            else:
                st.session_state.screen = "wildcard"
                st.rerun()

    fetch_key = f"fetched_genre_{genre.replace(' ','_').lower()}"
    if not st.session_state.get(fetch_key):
        with st.spinner(f"Loading {genre} films..."):
            for m in movies:
                try:
                    conn = get_connection()
                    exists = conn.execute("SELECT id FROM movies WHERE id=?", (m["id"],)).fetchone()
                    conn.close()
                    if not exists:
                        fetch_movie_details(m["id"])
                except Exception:
                    pass
        st.session_state[fetch_key] = True

    rating_options = ["Loved it", "Liked it", "Didn't like it", "Haven't seen it"]

    cols = st.columns(5)
    for i, movie in enumerate(movies):
        with cols[i]:
            poster = get_poster(movie["id"], movie["title"])
            st.image(poster, use_container_width=True)
            st.markdown(f'<div class="movie-title">{movie["title"]}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="movie-meta">{movie["year"]} · {movie["world"]}</div>', unsafe_allow_html=True)
            current = st.session_state.calibration_ratings.get(str(movie["id"]))
            choice = st.radio(
                "Rate",
                options=rating_options,
                index=rating_options.index(current) if current in rating_options else None,
                key=f"cal_radio_{movie['id']}",
                label_visibility="collapsed"
            )
            if choice and choice != current:
                st.session_state.calibration_ratings[str(movie["id"])] = choice
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    col_back, _ = st.columns([1, 4])
    with col_back:
        if idx > 0:
            if st.button("← Back", key="cal_back", type="secondary"):
                st.session_state.current_genre_idx -= 1
                st.rerun()

# ── SCREEN 6: Wildcard ────────────────────────────────────────────────────────

def screen_wildcard():
    logo_header()
    progress_bar(75, "Step 5 of 6")
    st.markdown('<div class="wm-title">A few wildcards.</div>', unsafe_allow_html=True)
    st.markdown('<div class="wm-sub">Outside your genres — you might surprise yourself.</div>', unsafe_allow_html=True)

    rating_options = ["Loved it", "Liked it", "Didn't like it", "Haven't seen it"]

    if not st.session_state.get("fetched_wildcards"):
        for m in WILDCARD_MOVIES:
            try:
                conn = get_connection()
                exists = conn.execute("SELECT id FROM movies WHERE id=?", (m["id"],)).fetchone()
                conn.close()
                if not exists:
                    fetch_movie_details(m["id"])
            except Exception:
                pass
        st.session_state["fetched_wildcards"] = True

    cols = st.columns(5)
    for i, movie in enumerate(WILDCARD_MOVIES):
        with cols[i]:
            poster = get_poster(movie["id"], movie["title"])
            st.image(poster, use_container_width=True)
            st.markdown(f'<div class="movie-title">{movie["title"]}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="movie-meta">{movie["year"]} · {movie.get("genre","")}</div>', unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)
            current = st.session_state.wildcard_ratings.get(str(movie["id"]))
            choice = st.radio(
                "Rate",
                options=rating_options,
                index=rating_options.index(current) if current in rating_options else None,
                key=f"wild_radio_{movie['id']}",
                label_visibility="collapsed"
            )
            if choice and choice != current:
                st.session_state.wildcard_ratings[str(movie["id"])] = choice
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Build my taste profile →"):
        save_ratings_to_db()
        build_taste_profile()
        st.session_state.screen = "profile_ready"
        st.rerun()

# ── SCREEN 7: Profile ready ───────────────────────────────────────────────────

def _profile_card(label, items, empty_msg="—"):
    """Render a self-contained profile card entirely as HTML — no broken div wrapping."""
    if items:
        tags = "".join(f'<span style="display:inline-block;background:rgba(123,82,184,0.12);border:0.5px solid rgba(123,82,184,0.28);border-radius:100px;padding:4px 14px;font-size:0.8rem;color:#6B4F9E;margin:3px 4px 3px 0;font-weight:500;font-family:Raleway,sans-serif">{item}</span>' for item in items)
    else:
        tags = f'<span style="font-size:0.85rem;color:#8686AC;font-family:Raleway,sans-serif">{empty_msg}</span>'
    st.markdown(f'''
    <div style="background:rgba(236,234,247,0.92);border:0.5px solid #D8D4EF;border-radius:14px;padding:1.25rem 1.5rem;margin-bottom:1rem">
        <div style="font-family:Raleway,sans-serif;font-size:0.7rem;font-weight:600;color:#7B52B8;letter-spacing:0.08em;text-transform:uppercase;margin-bottom:8px">{label}</div>
        <div>{tags}</div>
    </div>
    ''', unsafe_allow_html=True)

def screen_profile_ready():
    logo_header()
    progress_bar(95, "Almost there")
    st.markdown('<div class="wm-title">Your taste, captured.</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    profile = st.session_state.taste_profile
    col1, col2 = st.columns(2)

    with col1:
        label = "Movie Lover" if profile.get("watcher_type") == "movie_lover" else "Casual Watcher"
        _profile_card("You are a", [label])
        worlds = profile.get("cinema_worlds", [])
        subs   = profile.get("cinema_subs", [])
        _profile_card("The world you love", (subs if subs else worlds)[:5], "Not specified")
        _profile_card("Your Go-tos", profile.get("liked_genres", [])[:5], "Rate more films")

    with col2:
        tones = profile.get("liked_tones", [])
        _profile_card("Locked in on", tones[:5], "Rate more films to unlock")
        loved = profile.get("loved_movies", [])
        _profile_card("Your Favourites", loved[:5], "None rated yet")

    st.markdown("<br>", unsafe_allow_html=True)
    cols = st.columns([1, 2, 1])
    with cols[1]:
        if st.button("Let's get you matched tonight →", use_container_width=True):
            st.session_state.screen = "movie_request"
            st.rerun()

# ── SCREEN 8: Movie request ───────────────────────────────────────────────────

def screen_request():
    logo_header()
    st.markdown("""<div class=\"wm-title\">What's the vibe tonight?</div>""", unsafe_allow_html=True)
    st.markdown("""<div class=\"wm-sub\">Pick your mood and we'll do the rest.</div>""", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="large")
    with col1:
        genre = st.selectbox("Genre", ["— pick one —"] + GENRES)
        tone  = st.selectbox("Tone",  ["— pick one —"] + TONES)
    with col2:
        runtime = st.selectbox("Runtime", RUNTIME_OPTIONS)
        era     = st.selectbox("Era",     ERAS)

    st.markdown("<br><br>", unsafe_allow_html=True)
    cols = st.columns([1, 2, 1])
    with cols[1]:
        if st.button("Find my Movies →", use_container_width=True):
            if genre == "— pick one —" or tone == "— pick one —":
                st.warning("Please pick at least a genre and a tone.")
            else:
                st.session_state.req_genre   = genre
                st.session_state.req_tone    = tone
                st.session_state.req_runtime = runtime
                st.session_state.req_era     = era
                set_preference("era", era, "like", 1.0)
                st.session_state.recommendations = []
                st.session_state.previous_recos  = []
                st.session_state.reco_iteration  = 0
                st.session_state.screen = "recommendations"
                st.rerun()

# ── SCREEN 9: Recommendations ─────────────────────────────────────────────────

def get_ott_providers(title: str, tmdb_id: int = None) -> str:
    """Fetch Indian OTT providers for a movie from TMDb watch providers endpoint."""
    import requests
    api_key = os.environ.get("TMDB_API_KEY", "")
    if not api_key:
        return ""
    try:
        if not tmdb_id:
            conn = get_connection()
            row = conn.execute("SELECT id FROM movies WHERE title LIKE ?", (f"%{title}%",)).fetchone()
            conn.close()
            tmdb_id = row["id"] if row else None
        if not tmdb_id:
            return ""
        resp = requests.get(
            f"https://api.themoviedb.org/3/movie/{tmdb_id}/watch/providers",
            params={"api_key": api_key}, timeout=6
        )
        if resp.status_code != 200:
            return ""
        data = resp.json().get("results", {})
        india = data.get("IN", {})
        providers = india.get("flatrate", []) or india.get("subscription", [])
        if not providers:
            us = data.get("US", {})
            providers = us.get("flatrate", []) or us.get("subscription", [])
        if not providers:
            return ""
        names = [p.get("provider_name", "") for p in providers[:3]]
        return " · ".join(n for n in names if n)
    except Exception:
        return ""


def get_tmdb_poster_for_title(title: str):
    """Search TMDb for a poster + id by title. Returns (poster_url, tmdb_id)."""
    import requests
    api_key = os.environ.get("TMDB_API_KEY", "")
    if not api_key:
        return "", None
    try:
        conn = get_connection()
        row = conn.execute(
            "SELECT id, poster_path FROM movies WHERE title LIKE ? AND poster_path IS NOT NULL",
            (f"%{title}%",)
        ).fetchone()
        conn.close()
        if row and row["poster_path"]:
            return f"https://image.tmdb.org/t/p/w342{row['poster_path']}", row["id"]
        resp = requests.get(
            "https://api.themoviedb.org/3/search/movie",
            params={"api_key": api_key, "query": title}, timeout=6
        )
        if resp.status_code == 200:
            results = resp.json().get("results", [])
            if results:
                r = results[0]
                path = r.get("poster_path")
                tmdb_id = r.get("id")
                if path:
                    return f"https://image.tmdb.org/t/p/w342{path}", tmdb_id
    except Exception:
        pass
    return "", None


def screen_recommendations():
    genre     = st.session_state.req_genre
    tone      = st.session_state.req_tone
    runtime   = st.session_state.req_runtime
    era       = st.session_state.req_era
    profile   = st.session_state.taste_profile
    iteration = st.session_state.reco_iteration
    user_id   = st.session_state.get("user_id")

    logo_header()
    st.markdown('<div class="wm-eyebrow">Matched for you</div>', unsafe_allow_html=True)
    st.markdown("""<div class="wm-title">Tonight's picks.</div>""", unsafe_allow_html=True)
    st.markdown(f'<div class="wm-sub">{genre} · {tone} · {runtime} · {era}</div>', unsafe_allow_html=True)

    if not st.session_state.recommendations:
        with st.spinner("Finding your perfect picks..."):
            movies = fetch_movies_for_recommendation(genre, era)
            if not movies:
                st.error("Couldn't fetch movies from TMDb. Check your API key.")
                return
            exclude = st.session_state.previous_recos if iteration > 0 else []
            recs = get_ai_recommendations(movies, profile, genre, tone, runtime, era,
                                           exclude_titles=exclude)
            st.session_state.recommendations = recs

    recs = st.session_state.recommendations
    if not recs:
        st.error("Couldn't generate recommendations. Check your Anthropic API key.")
        return

    for i, rec in enumerate(recs):
        title    = rec.get("title", "?")
        year     = rec.get("year", "")
        reason   = rec.get("reason", "")
        rec_tone = rec.get("tone_match", tone)
        is_gem   = rec.get("hidden_gem", False)

        # Crisp one-sentence reason
        crisp = reason.split(".")[0].strip() + "." if "." in reason else reason[:120]

        # Poster + OTT — cached per title to avoid refetching on every rerun
        cache_key = f"reco_meta_{i}"
        if cache_key not in st.session_state:
            poster_val, tmdb_id = get_tmdb_poster_for_title(title)
            ott = get_ott_providers(title, tmdb_id) if tmdb_id else ""
            st.session_state[cache_key] = {"poster": poster_val, "ott": ott, "tmdb_id": tmdb_id}
        cached        = st.session_state[cache_key]
        poster_val    = cached["poster"]
        ott_text      = cached["ott"]

        gem_badge = '<span style="background:rgba(123,82,184,0.1);color:#7B52B8;border:0.5px solid rgba(123,82,184,0.3);border-radius:100px;padding:2px 10px;font-size:0.72rem;margin-left:6px;font-weight:500">hidden gem</span>' if is_gem else ""
        ott_badge = f'<span style="background:rgba(42,92,63,0.1);color:#2a5c3f;border:0.5px solid rgba(42,92,63,0.25);border-radius:100px;padding:2px 10px;font-size:0.72rem;margin-left:6px;font-weight:500">🎬 {ott_text}</span>' if ott_text else ""

        poster_col, info_col = st.columns([1, 4], gap="large")

        with poster_col:
            if poster_val:
                st.image(poster_val, use_container_width=True)
            else:
                st.markdown("""
                <div style="background:#ECEAF7;border-radius:10px;min-height:130px;display:flex;
                     align-items:center;justify-content:center;font-size:2rem">🎬</div>
                """, unsafe_allow_html=True)

        with info_col:
            st.markdown(f"""
            <div style="padding:0.25rem 0 0.5rem 0">
                <div style="font-family:Raleway,sans-serif;font-size:1.15rem;font-weight:700;
                     color:#0F0E47;margin-bottom:6px">
                    {title}
                    <span style="color:#8686AC;font-weight:400;font-size:0.95rem"> ({year})</span>
                    {gem_badge}{ott_badge}
                </div>
                <div style="font-size:0.78rem;color:#8686AC;margin-bottom:10px">{rec_tone} · {genre}</div>
                <div style="font-size:0.93rem;color:#505081;font-style:italic;line-height:1.6">{crisp}</div>
            </div>
            """, unsafe_allow_html=True)

            movie_key = f"fb_{i}_{title[:12].replace(' ','_')}"
            fb1, fb2 = st.columns([1, 1])
            with fb1:
                rating_choice = st.selectbox(
                    "Rate it", ["— rate —", "Loved it", "Liked it", "Didn't like it"],
                    key=f"rating_{movie_key}", label_visibility="collapsed"
                )
                if rating_choice != "— rate —":
                    score_map = {"Loved it": 9.0, "Liked it": 7.0, "Didn't like it": 3.0}
                    score = score_map[rating_choice]
                    try:
                        conn = get_connection()
                        row = conn.execute("SELECT id FROM movies WHERE title LIKE ?", (f"%{title}%",)).fetchone()
                        conn.close()
                        if row:
                            rate_movie(row["id"], score, notes=f"feedback:{rating_choice}")
                            if user_id:
                                save_user_rating(user_id, row["id"], score, source="feedback", notes=rating_choice)
                                updated = build_taste_profile()
                                save_user_profile(user_id, updated)
                        st.success("Rating saved!")
                    except Exception as e:
                        st.warning(f"Could not save: {e}")
            with fb2:
                if st.button("Not for me", key=f"ni_{movie_key}", type="secondary"):
                    try:
                        conn = get_connection()
                        row = conn.execute("SELECT id FROM movies WHERE title LIKE ?", (f"%{title}%",)).fetchone()
                        conn.close()
                        if row and user_id:
                            add_to_user_watchlist(user_id, row["id"], "not_interested")
                        st.info("Got it — noted.")
                    except Exception:
                        pass

        st.markdown("<hr>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        if iteration == 0:
            if st.button("None of these — show 5 more →"):
                st.session_state.previous_recos = [r.get("title", "") for r in recs]
                st.session_state.reco_iteration  = 1
                st.session_state.recommendations = []
                # Clear cached poster/OTT data for new batch
                for j in range(5):
                    st.session_state.pop(f"reco_meta_{j}", None)
                st.rerun()
        else:
            st.markdown("""<div style="font-size:0.82rem;color:#8686AC;font-family:Raleway,sans-serif">You've seen all available picks.</div>""", unsafe_allow_html=True)
    with col2:
        if st.button("Try a different mood", type="secondary"):
            st.session_state.recommendations = []
            st.session_state.previous_recos  = []
            st.session_state.reco_iteration  = 0
            for j in range(5):
                st.session_state.pop(f"reco_meta_{j}", None)
            st.session_state.screen = "movie_request"
            st.rerun()
    with col3:
        if st.button("Back to home", type="secondary"):
            st.session_state.recommendations = []
            st.session_state.previous_recos  = []
            st.session_state.reco_iteration  = 0
            for j in range(5):
                st.session_state.pop(f"reco_meta_{j}", None)
            st.session_state.screen = "returning_user" if user_id else "welcome"
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════════════════════

screen = st.session_state.screen

if screen == "welcome":
    screen_welcome()
elif screen == "returning_user":
    screen_returning_user()
elif screen == "watcher_type":
    screen_watcher_type()
elif screen == "cinema_world":
    screen_cinema_world()
elif screen == "pick_genres":
    screen_pick_genres()
elif screen == "calibrate":
    screen_calibrate()
elif screen == "wildcard":
    screen_wildcard()
elif screen == "profile_ready":
    screen_profile_ready()
elif screen == "movie_request":
    screen_request()
elif screen == "request":
    screen_request()
elif screen == "recommendations":
    screen_recommendations()