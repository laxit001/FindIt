"""FindIt — AI-Powered Lost & Found Matching System.

Main Streamlit entry point using st.navigation.
"""

from pathlib import Path
import streamlit as st
from components.navbar import inject_styles, render_sidebar_branding
from database.models import init_db

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"


def main() -> None:
    """Configure app, initialize SQLite DB, and run multipage navigation."""
    st.set_page_config(
        page_title="FindIt — AI Lost & Found",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    init_db()
    inject_styles()
    render_sidebar_branding()

    pages = [
        st.Page("pages/dashboard.py", title="Dashboard", icon="📊", default=True),
        st.Page("pages/report_lost.py", title="Report Lost Item", icon="🔴"),
        st.Page("pages/report_found.py", title="Report Found Item", icon="🟢"),
        st.Page("pages/matches.py", title="AI Matches", icon="✨"),
        st.Page("pages/search.py", title="Search & Browse", icon="🔎"),
        st.Page("pages/profile.py", title="Profile & My Reports", icon="👤"),
    ]
    nav = st.navigation(pages)
    nav.run()


if __name__ == "__main__":
    main()
