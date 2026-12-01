"""User Dashboard page for FindIt."""

import pandas as pd
import streamlit as st
from components.dashboard_metrics import render_dashboard_metrics
from components.item_card import render_item_card
from components.navbar import render_page_header
from database.operations import (
    get_category_breakdown,
    get_dashboard_stats,
    get_recent_items,
)

render_page_header(
    "Dashboard",
    "Overview of lost & found reports, potential matches, and recent campus/community activity.",
)

stats = get_dashboard_stats()
render_dashboard_metrics(stats)

st.markdown("### Activity by Category")
breakdown = get_category_breakdown()
if breakdown:
    df = pd.DataFrame(breakdown).set_index("category")
    df = df.rename(columns={"lost_count": "Lost", "found_count": "Found"})
    st.bar_chart(df, color=["#EF4444", "#10B981"])
else:
    st.markdown(
        """
        <div class="findit-empty">
            <strong>No activity statistics yet</strong><br/>
            Submit a Lost or Found report to populate category analytics.
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("### Recently Reported Items")
recent = get_recent_items(limit=6)
if not recent:
    st.markdown(
        """
        <div class="findit-empty">
            <strong>No items reported yet</strong><br/>
            Use <em>Report Lost Item</em> or <em>Report Found Item</em> in the sidebar to add the first report.
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    cols = st.columns(3)
    for idx, item in enumerate(recent):
        with cols[idx % 3]:
            render_item_card(item)
