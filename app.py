import streamlit as st
import pickle
import requests
import os
import random
from dotenv import load_dotenv

# ── Load environment variables ────────────────────────────────────────────────
load_dotenv()
TMDB_API_KEY = os.getenv("key")

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Movie Recommender",
    page_icon="🎬",
    layout="wide"
)

# Hide deploy button, hamburger, footer
st.markdown("""
    <style>
        #MainMenu {visibility: hidden;}
        [data-testid="stToolbarActions"] {display: none;}
        footer {visibility: hidden;}
        .block-container {padding-top: 2rem;}

        .movie-title {
            font-size: 0.82rem;
            text-align: center;
            margin-top: 0.3rem;
            font-weight: 500;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .section-header {
            font-size: 1.4rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
        }
        /* Make poster buttons look clean */
        div[data-testid="stButton"] > button {
            background: none;
            border: none;
            padding: 0;
            cursor: pointer;
        }
    </style>
""", unsafe_allow_html=True)

# ── Load data ─────────────────────────────────────────────────────────────────
movies     = pickle.load(open('movies.pkl', 'rb'))
similarity = pickle.load(open('similarity.pkl', 'rb'))
movie_list = list(movies['title'].values)

# ── TMDB helpers ──────────────────────────────────────────────────────────────
TMDB_BASE   = "https://api.themoviedb.org/3"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"
PLACEHOLDER = "https://via.placeholder.com/300x450?text=No+Poster"


@st.cache_data(show_spinner=False)
def fetch_poster(movie_title: str) -> str:
    try:
        response = requests.get(
            f"{TMDB_BASE}/search/movie",
            params={"api_key": TMDB_API_KEY, "query": movie_title, "language": "en-US", "page": 1},
            timeout=5
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        if results and results[0].get("poster_path"):
            return POSTER_BASE + results[0]["poster_path"]
        return PLACEHOLDER
    except Exception:
        return PLACEHOLDER


@st.cache_data(show_spinner=False)
def recommend(movie: str):
    idx = movies[movies['title'] == movie].index[0]
    distances = sorted(enumerate(similarity[idx]), key=lambda x: x[1], reverse=True)
    titles, posters = [], []
    for i in distances[1:6]:
        title = movies.iloc[i[0]].title
        titles.append(title)
        posters.append(fetch_poster(title))
    return titles, posters


@st.cache_data(show_spinner=False)
def get_featured_movies(seed: int = 42, n: int = 10):
    random.seed(seed)
    sample = random.sample(movie_list, n)
    return [(title, fetch_poster(title)) for title in sample]


# ── Session state ─────────────────────────────────────────────────────────────
if "selected_movie" not in st.session_state:
    st.session_state.selected_movie = None


def go_home():
    st.session_state.selected_movie = None


def select_movie(title):
    st.session_state.selected_movie = title


# ── Clickable movie card ──────────────────────────────────────────────────────
def movie_card(col, title, poster, key):
    with col:
        st.image(poster, use_container_width=True)
        st.button(
            title,
            key=key,
            on_click=select_movie,
            args=(title,),
            use_container_width=True
        )


# ═══════════════════════════════════════════════════════════════════════════════
# HOME PAGE
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.selected_movie is None:

    # ── Header ────────────────────────────────────────────────────────────────
    st.title("🎬 Movie Recommender")
    st.markdown("Browse featured movies or search for one you like.")
    st.divider()

    # ── Search bar ────────────────────────────────────────────────────────────
    col_select, col_btn = st.columns([4, 1])
    with col_select:
        search_input = st.selectbox(
            "search",
            movie_list,
            label_visibility="collapsed",
            placeholder="Type or select a movie..."
        )
    with col_btn:
        if st.button("🔍 Search", type="primary", use_container_width=True):
            select_movie(search_input)
            st.rerun()

    st.divider()

    # ── Featured movies ───────────────────────────────────────────────────────
    st.markdown("<p class='section-header'>🍿 Featured Movies</p>", unsafe_allow_html=True)

    with st.spinner("Loading featured movies..."):
        featured = get_featured_movies()

    row1 = st.columns(5)
    for i, (title, poster) in enumerate(featured[:5]):
        movie_card(row1[i], title, poster, key=f"feat_r1_{i}")

    st.write("")

    row2 = st.columns(5)
    for i, (title, poster) in enumerate(featured[5:]):
        movie_card(row2[i], title, poster, key=f"feat_r2_{i}")


# ═══════════════════════════════════════════════════════════════════════════════
# RECOMMENDATIONS PAGE
# ═══════════════════════════════════════════════════════════════════════════════
else:
    selected = st.session_state.selected_movie

    # ── Back button ───────────────────────────────────────────────────────────
    st.button("← Back to Home", on_click=go_home)
    st.divider()

    # ── Selected movie + its poster ───────────────────────────────────────────
    sel_poster = fetch_poster(selected)

    col_poster, col_info = st.columns([1, 3])
    with col_poster:
        st.image(sel_poster, use_container_width=True)
    with col_info:
        st.markdown(f"## {selected}")
        st.markdown("Here are 5 movies similar to this one:")

    st.divider()

    # ── Recommendations ───────────────────────────────────────────────────────
    st.markdown("<p class='section-header'>✨ Recommended For You</p>", unsafe_allow_html=True)

    with st.spinner("Finding recommendations..."):
        titles, posters = recommend(selected)

    rec_cols = st.columns(5)
    for i, (title, poster) in enumerate(zip(titles, posters)):
        movie_card(rec_cols[i], title, poster, key=f"rec_{i}")
