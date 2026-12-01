"""Shared Lost/Found item submission form component."""

from datetime import date
import streamlit as st
from database.models import CATEGORIES
from database.operations import create_item
from utils.image_processing import save_uploaded_image
from utils.validators import validate_item_report


def render_report_form(report_type: str) -> None:
    """Render and process either a 'lost' or 'found' item report form."""
    is_lost = report_type == "lost"
    verb = "Lost" if is_lost else "Found"
    user = st.session_state.get("user")

    if user is None:
        st.info(
            "Tip: Sign in on the **Profile & My Reports** page so you can edit, mark as returned, "
            "or manage your submitted reports later."
        )

    with st.form(f"report_{report_type}_form", clear_on_submit=True):
        col_left, col_right = st.columns([3, 2])

        with col_left:
            title = st.text_input(
                "Item Name *",
                placeholder="e.g., Navy Blue Nike Backpack" if is_lost else "e.g., Dark Blue School Bag",
                max_chars=120,
            )
            category = st.selectbox("Category *", options=CATEGORIES)
            description = st.text_area(
                "Detailed Description *",
                placeholder=(
                    "Include color, brand, distinguishing marks, stickers, or contents..."
                ),
                height=130,
            )
            loc_col, date_col = st.columns(2)
            with loc_col:
                location = st.text_input(
                    f"{verb} Location *",
                    placeholder="e.g., Main Cafeteria, Block B",
                )
            with date_col:
                event_date = st.date_input(
                    f"Date {verb} *",
                    value=date.today(),
                    max_value=date.today(),
                )

        with col_right:
            uploaded_photo = st.file_uploader(
                "Upload Photograph (Optional)",
                type=["jpg", "jpeg", "png", "webp"],
                help="A clear photo significantly improves AI visual matching.",
            )
            if uploaded_photo is not None:
                st.image(uploaded_photo, caption="Preview", use_container_width=True)

            st.markdown("##### Private Contact Details")
            st.caption("Never shown publicly; used only for verified match contact requests.")
            contact_name = st.text_input(
                "Your Name *",
                value=user["full_name"] if user else "",
                placeholder="e.g., Aarav Sharma",
            )
            contact_email = st.text_input(
                "Email *",
                value=user["email"] if user else "",
                placeholder="e.g., aarav@university.edu",
            )
            contact_phone = st.text_input(
                "Phone (Optional)",
                value=user.get("phone", "") if user else "",
                placeholder="e.g., +91 98765 43210",
            )

        submitted = st.form_submit_button(
            f"Submit {verb} Report",
            type="primary",
            use_container_width=True,
        )

    if not submitted:
        return

    errors = validate_item_report(
        title=title,
        description=description,
        category=category,
        location=location,
        event_date=event_date,
        contact_name=contact_name,
        contact_email=contact_email,
        contact_phone=contact_phone,
    )
    if errors:
        for err in errors:
            st.error(err)
        return

    image_path = ""
    if uploaded_photo is not None:
        try:
            image_path = save_uploaded_image(uploaded_photo)
        except ValueError as exc:
            st.error(str(exc))
            return

    item_id = create_item(
        report_type=report_type,
        title=title,
        description=description,
        category=category,
        location=location,
        event_date=event_date.isoformat(),
        contact_name=contact_name,
        contact_email=contact_email,
        contact_phone=contact_phone,
        image_path=image_path,
        user_id=user["id"] if user else None,
    )
    st.success(f"{verb} item report #{item_id} submitted successfully! You can view it in Search & Browse.")
