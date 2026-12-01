"""AI Match Results & Verification page for FindIt."""

import html
import streamlit as st
from ai_engine.image_matcher import ImageMatcher
from ai_engine.matching_engine import MatchWeights, MatchingEngine
from ai_engine.text_matcher import TextMatcher
from components.navbar import render_page_header
from database.operations import (
    create_contact_request,
    list_items,
    list_matches_with_items,
    update_match_status,
    upsert_match,
)
from utils.image_processing import resolve_image_path


@st.cache_resource(show_spinner="Loading Sentence Transformer model...")
def get_text_matcher() -> TextMatcher:
    """Cache the Sentence Transformer model across reruns."""
    matcher = TextMatcher(method="sbert")
    matcher._load_sbert()
    return matcher


@st.cache_resource(show_spinner="Loading CLIP visual model...")
def get_image_matcher() -> ImageMatcher:
    """Cache the CLIP model and processor across reruns."""
    matcher = ImageMatcher()
    matcher._load_clip()
    return matcher


def _render_item_side(prefix: str, item: dict) -> None:
    """Render either the Lost or Found side of a candidate match card."""
    badge_cls = "badge-lost" if prefix == "lost" else "badge-found"
    label = "LOST ITEM" if prefix == "lost" else "FOUND ITEM"
    st.markdown(
        f'<span class="findit-badge {badge_cls}">{label}</span> '
        f'<strong>#{item[f"{prefix}_id"]} — {html.escape(item[f"{prefix}_title"])}</strong>',
        unsafe_allow_html=True,
    )
    img_file = resolve_image_path(item.get(f"{prefix}_image_path") or "")
    if img_file is not None:
        st.image(str(img_file), use_container_width=True)
    else:
        st.caption("📷 No photograph uploaded")

    st.caption(
        f"📁 {item[f'{prefix}_category']}  •  "
        f"📍 {item[f'{prefix}_location']}  •  "
        f"📅 {item[f'{prefix}_date']}"
    )
    st.write(item[f"{prefix}_description"])


render_page_header(
    "AI Match Results",
    "Multimodal candidate ranking combining semantic text, visual similarity, category, location, and date.",
)

with st.expander("⚙️ Matching Engine Configuration", expanded=False):
    c1, c2, c3, c4, c5 = st.columns(5)
    w_text = c1.slider("Text Weight", 0.0, 1.0, 0.40, 0.05)
    w_img = c2.slider("Image Weight", 0.0, 1.0, 0.35, 0.05)
    w_cat = c3.slider("Category Weight", 0.0, 1.0, 0.15, 0.05)
    w_loc = c4.slider("Location Weight", 0.0, 1.0, 0.05, 0.05)
    w_date = c5.slider("Date Weight", 0.0, 1.0, 0.05, 0.05)

    opt_col1, opt_col2 = st.columns(2)
    min_score = opt_col1.slider("Minimum Score Threshold", 0.0, 0.9, 0.25, 0.05)
    use_images = opt_col2.checkbox(
        "Enable CLIP Visual Matching (when both items have photos)", value=True
    )
    st.caption(
        "Note: Similarity scores are relative ranking indicators, not calibrated probabilities. "
        "When a photo is missing, weights automatically re-normalize across available modalities."
    )

action_col1, action_col2 = st.columns([2, 1])
with action_col1:
    run_clicked = st.button(
        "🔍 Run AI Matching Engine on Open Reports",
        type="primary",
        use_container_width=True,
    )
with action_col2:
    status_filter = st.selectbox(
        "Filter Matches by Status",
        ["All", "pending", "confirmed", "rejected"],
        label_visibility="collapsed",
    )

if run_clicked:
    lost_open = list_items(report_type="lost", status="open", limit=200)
    found_open = list_items(report_type="found", status="open", limit=200)

    if not lost_open or not found_open:
        st.warning(
            "Need at least one **open Lost** report and one **open Found** report to run matching."
        )
    else:
        try:
            with st.spinner("Computing multimodal embeddings and ranking candidates..."):
                text_matcher = get_text_matcher()
                image_matcher = get_image_matcher() if use_images else None
                engine = MatchingEngine(
                    text_matcher=text_matcher,
                    image_matcher=image_matcher,
                    weights=MatchWeights(
                        text=w_text,
                        image=w_img,
                        category=w_cat,
                        location=w_loc,
                        date=w_date,
                    ),
                    use_images=use_images,
                )
                candidates = engine.rank_matches(
                    lost_open, found_open, min_score=min_score, top_k=30
                )
                for cand in candidates:
                    upsert_match(
                        lost_item_id=cand["lost_item"]["id"],
                        found_item_id=cand["found_item"]["id"],
                        text_score=cand["text_score"],
                        image_score=cand["image_score"],
                        category_score=cand["category_score"],
                        location_score=cand["location_score"],
                        date_score=cand["date_score"],
                        final_score=cand["final_score"],
                        explanation=cand["explanation"],
                    )
            st.success(f"Matching complete! Found {len(candidates)} candidate pair(s) above {min_score:.0%}.")
        except Exception as exc:
            st.error(f"Matching failed: {exc}")

matches = list_matches_with_items(status=status_filter)

if not matches:
    st.markdown(
        """
        <div class="findit-empty">
            <strong>No candidate matches yet</strong><br/>
            Submit Lost and Found reports, then click <em>Run AI Matching Engine</em> above.
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.caption(f"Displaying **{len(matches)}** candidate match(es)")
    for m in matches:
        match_id = m["match_id"]
        m_status = m["match_status"]
        score_pct = f"{m['final_score'] * 100:.1f}%"

        with st.container(border=True):
            top_l, top_r = st.columns([3, 1])
            with top_l:
                st.markdown(
                    f"#### Match #{match_id} — Similarity Score: **{score_pct}** "
                    f"(`{m_status.upper()}`)"
                )
            with top_r:
                st.progress(min(1.0, max(0.0, float(m["final_score"]))))

            left_col, right_col = st.columns(2)
            with left_col:
                _render_item_side("lost", m)
            with right_col:
                _render_item_side("found", m)

            st.info(f"**Why this was suggested:** {m['explanation']}")

            s_cols = st.columns(5)
            s_cols[0].metric("Text", f"{m['text_score']:.0%}")
            s_cols[1].metric("Image", f"{m['image_score']:.0%}")
            s_cols[2].metric("Category", f"{m['category_score']:.0%}")
            s_cols[3].metric("Location", f"{m['location_score']:.0%}")
            s_cols[4].metric("Date", f"{m['date_score']:.0%}")

            btn_col1, btn_col2, btn_col3 = st.columns([1, 1, 2])
            if btn_col1.button(
                "✅ Confirm Match",
                key=f"confirm_{match_id}",
                disabled=(m_status == "confirmed"),
                use_container_width=True,
            ):
                update_match_status(match_id, "confirmed")
                st.rerun()
            if btn_col2.button(
                "❌ Reject",
                key=f"reject_{match_id}",
                disabled=(m_status == "rejected"),
                use_container_width=True,
            ):
                update_match_status(match_id, "rejected")
                st.rerun()
            with btn_col3:
                with st.popover("📩 Request Contact", use_container_width=True):
                    user = st.session_state.get("user")
                    with st.form(f"contact_req_{match_id}"):
                        req_name = st.text_input(
                            "Your Name *",
                            value=user["full_name"] if user else "",
                        )
                        req_email = st.text_input(
                            "Your Email *",
                            value=user["email"] if user else "",
                        )
                        req_msg = st.text_area(
                            "Verification Details *",
                            placeholder="Describe a unique detail (e.g., keychain, lock screen, initials) to verify ownership.",
                        )
                        if st.form_submit_button("Send Contact Request", type="primary"):
                            if not req_name.strip() or "@" not in req_email or not req_msg.strip():
                                st.error("Please fill in your name, a valid email, and verification details.")
                            else:
                                create_contact_request(
                                    match_id=match_id,
                                    requester_name=req_name,
                                    requester_email=req_email,
                                    message=req_msg,
                                )
                                st.success("Contact request sent! The item reporter can review it in their Profile.")
