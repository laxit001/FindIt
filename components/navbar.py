"""Shared styling, page headers, and sidebar branding for FindIt."""

import html
import streamlit as st


def inject_styles() -> None:
    """Inject high-contrast SaaS navy/blue CSS styles into the Streamlit app."""
    st.markdown(
        """
        <style>
            :root {
                --findit-navy: #0F172A;
                --findit-navy-soft: #1E293B;
                --findit-blue: #2563EB;
                --findit-accent: #0EA5E9;
                --findit-bg: #F8FAFC;
                --findit-card: #FFFFFF;
                --findit-border: #CBD5E1;
                --findit-muted: #475569;
            }
            .stApp {
                background-color: var(--findit-bg);
                color: var(--findit-navy);
            }
            /* Ensure main-area text and labels always have strong contrast */
            .main .stMarkdown,
            .main .stMarkdown p,
            .main .stMarkdown li,
            .main label,
            .main [data-testid="stMetricLabel"],
            .main [data-testid="stMetricValue"] {
                color: #0F172A;
            }
            .main [data-testid="stCaptionContainer"] {
                color: #475569 !important;
            }
            /* Dark navy sidebar with crisp light text */
            section[data-testid="stSidebar"] {
                background-color: #0F172A;
            }
            section[data-testid="stSidebar"] h1,
            section[data-testid="stSidebar"] h2,
            section[data-testid="stSidebar"] h3,
            section[data-testid="stSidebar"] p,
            section[data-testid="stSidebar"] span,
            section[data-testid="stSidebar"] a {
                color: #F1F5F9 !important;
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {
                background-color: #1E293B !important;
                border-radius: 8px;
            }
            section[data-testid="stSidebar"] [aria-current="page"] {
                background-color: #1E3A8A !important;
                border-radius: 8px;
            }
            /* Hero banner */
            .findit-hero {
                background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
                color: #FFFFFF;
                padding: 1.5rem 1.85rem;
                border-radius: 14px;
                margin-bottom: 1.5rem;
                box-shadow: 0 6px 24px rgba(15, 23, 42, 0.12);
            }
            .findit-hero h1 {
                margin: 0 0 0.3rem 0;
                font-size: 1.75rem;
                font-weight: 700;
                letter-spacing: -0.02em;
                color: #FFFFFF !important;
            }
            .findit-hero p {
                margin: 0;
                color: #E2E8F0 !important;
                font-size: 0.96rem;
            }
            /* Metric cards */
            .findit-metric-card {
                background: var(--findit-card);
                border: 1px solid var(--findit-border);
                border-radius: 12px;
                padding: 1.15rem 1.25rem;
                box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
                margin-bottom: 0.75rem;
            }
            .findit-metric-label {
                font-size: 0.80rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.04em;
                color: #475569;
                margin-bottom: 0.35rem;
            }
            .findit-metric-value {
                font-size: 1.85rem;
                font-weight: 700;
                color: #0F172A;
                line-height: 1.15;
            }
            .findit-metric-sub {
                font-size: 0.82rem;
                color: #475569;
                margin-top: 0.25rem;
            }
            /* Status badges */
            .findit-badge {
                display: inline-block;
                padding: 0.18rem 0.55rem;
                border-radius: 999px;
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.03em;
                text-transform: uppercase;
                margin-right: 0.35rem;
            }
            .badge-lost { background: #FEE2E2; color: #991B1B; }
            .badge-found { background: #DCFCE7; color: #166534; }
            .badge-open { background: #DBEAFE; color: #1E40AF; }
            .badge-matched { background: #FEF3C7; color: #92400E; }
            .badge-returned { background: #D1FAE5; color: #065F46; }
            .badge-closed { background: #E2E8F0; color: #334155; }
            /* Empty state */
            .findit-empty {
                background: #FFFFFF;
                border: 1px dashed #94A3B8;
                border-radius: 12px;
                padding: 2rem;
                text-align: center;
                color: #334155;
            }
            .findit-empty strong {
                color: #0F172A;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent top hero header for each page."""
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    st.markdown(
        f"""
        <div class="findit-hero">
            <h1>{safe_title}</h1>
            <p>{safe_sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_branding() -> None:
    """Render FindIt branding and session status inside the sidebar."""
    with st.sidebar:
        st.markdown("### 🔍 FindIt")
        st.caption("Lost something? Found something? Let's bring it back.")
        user = st.session_state.get("user")
        if user:
            st.success(f"Signed in: {user['full_name']}")
        else:
            st.caption("Guest mode — sign in on Profile to manage reports.")
        st.divider()
