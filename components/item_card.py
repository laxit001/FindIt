"""Reusable public item card component (hides private contact details)."""

import html
import streamlit as st
from utils.image_processing import resolve_image_path


def render_item_card(item: dict) -> None:
    """Render a single lost/found item card without exposing private contact info."""
    report_type = item.get("report_type", "lost")
    status = item.get("status", "open")
    title = html.escape(item.get("title", "Untitled Item"))
    category = html.escape(item.get("category", "Other"))
    location = html.escape(item.get("location", "Unknown"))
    event_date = html.escape(item.get("event_date", ""))
    desc_raw = item.get("description", "")
    desc_short = desc_raw[:140] + ("..." if len(desc_raw) > 140 else "")
    safe_desc = html.escape(desc_short)

    with st.container(border=True):
        img_file = resolve_image_path(item.get("image_path", ""))
        if img_file is not None:
            st.image(str(img_file), use_container_width=True)
        else:
            st.markdown(
                '<div style="height:120px;display:flex;align-items:center;justify-content:center;'
                'background:#F1F5F9;border-radius:8px;color:#94A3B8;font-size:0.85rem;">'
                "No photograph provided</div>",
                unsafe_allow_html=True,
            )

        st.markdown(
            f'<div style="margin-top:0.5rem;">'
            f'<span class="findit-badge badge-{report_type}">{report_type}</span>'
            f'<span class="findit-badge badge-{status}">{status}</span>'
            f"</div>",
            unsafe_allow_html=True,
        )
        st.markdown(f"**{title}**")
        st.caption(f"📁 {category}  •  📍 {location}  •  📅 {event_date}")
        st.write(safe_desc)
