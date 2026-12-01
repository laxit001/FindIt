"""Dashboard KPI metric cards component."""

import streamlit as st


def render_dashboard_metrics(stats: dict[str, int]) -> None:
    """Render the four primary dashboard metric cards."""
    cards = [
        ("Total Lost Reports", stats.get("total_lost", 0), "Items reported missing"),
        ("Total Found Reports", stats.get("total_found", 0), "Items reported discovered"),
        ("Potential Matches", stats.get("potential_matches", 0), "AI-ranked candidate pairs"),
        ("Successfully Returned", stats.get("returned_items", 0), "Reunited with owners"),
    ]
    cols = st.columns(4)
    for col, (label, value, sub) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div class="findit-metric-card">
                    <div class="findit-metric-label">{label}</div>
                    <div class="findit-metric-value">{value}</div>
                    <div class="findit-metric-sub">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
