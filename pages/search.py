"""Search & Filtering page for FindIt."""

import streamlit as st
from components.item_card import render_item_card
from components.navbar import render_page_header
from database.models import CATEGORIES, ITEM_STATUSES
from database.operations import list_items

render_page_header(
    "Search & Browse Reports",
    "Filter lost and found reports by keyword, category, location, date, or status.",
)

with st.container(border=True):
    f_col1, f_col2, f_col3, f_col4 = st.columns([2, 1, 1, 1])
    with f_col1:
        search_query = st.text_input(
            "Keyword Search",
            placeholder="Search item name, description, or location...",
        )
    with f_col2:
        report_type_label = st.selectbox("Type", ["All", "lost", "found"])
    with f_col3:
        category = st.selectbox("Category", ["All"] + CATEGORIES)
    with f_col4:
        status = st.selectbox("Status", ["All"] + list(ITEM_STATUSES))

    d_col1, d_col2, d_col3 = st.columns([2, 1, 1])
    with d_col1:
        location_query = st.text_input("Location Filter", placeholder="e.g., Library, Cafeteria")
    with d_col2:
        use_date_filter = st.checkbox("Filter by Date Range", value=False)
        date_from = None
    with d_col3:
        date_to = None

    if use_date_filter:
        range_col1, range_col2 = st.columns(2)
        with range_col1:
            date_from = st.date_input("From Date").isoformat()
        with range_col2:
            date_to = st.date_input("To Date").isoformat()

items = list_items(
    report_type=None if report_type_label == "All" else report_type_label,
    category=category,
    location_query=location_query,
    status=status,
    date_from=date_from,
    date_to=date_to,
    search_query=search_query,
)

st.caption(f"Showing **{len(items)}** report(s)")

if not items:
    st.markdown(
        """
        <div class="findit-empty">
            <strong>No matching reports found</strong><br/>
            Try broadening your filters or clearing the keyword search.
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    cols = st.columns(3)
    for idx, item in enumerate(items):
        with cols[idx % 3]:
            render_item_card(item)
