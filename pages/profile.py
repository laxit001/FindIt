"""User Authentication, Profile, Report Management, and Contact Requests page."""

import streamlit as st
from components.navbar import render_page_header
from database.models import CATEGORIES, ITEM_STATUSES
from database.operations import (
    authenticate_user,
    create_user,
    delete_user_item,
    list_contact_requests_for_user,
    list_user_items,
    update_contact_request_status,
    update_item_status,
    update_user_item,
)
from utils.validators import EMAIL_REGEX

render_page_header(
    "Profile & My Reports",
    "Sign in to manage your lost/found reports, mark items as returned, and review contact requests.",
)

user = st.session_state.get("user")

if user is None:
    tab_login, tab_register = st.tabs(["🔑 Sign In", "📝 Create Account"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

        if submitted:
            auth_user = authenticate_user(email, password)
            if auth_user is None:
                st.error("Invalid email or password.")
            else:
                st.session_state["user"] = auth_user
                st.success(f"Welcome back, {auth_user['full_name']}!")
                st.rerun()

    with tab_register:
        with st.form("register_form"):
            full_name = st.text_input("Full Name *")
            reg_email = st.text_input("Email Address *")
            phone = st.text_input("Phone (Optional)")
            pw1 = st.text_input("Password (min 6 characters) *", type="password")
            pw2 = st.text_input("Confirm Password *", type="password")
            reg_submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)

        if reg_submitted:
            if len(full_name.strip()) < 2:
                st.error("Please enter your full name.")
            elif not EMAIL_REGEX.match(reg_email.strip()):
                st.error("Please enter a valid email address.")
            elif len(pw1) < 6:
                st.error("Password must be at least 6 characters long.")
            elif pw1 != pw2:
                st.error("Passwords do not match.")
            else:
                try:
                    create_user(
                        full_name=full_name,
                        email=reg_email,
                        password=pw1,
                        phone=phone,
                    )
                    st.session_state["user"] = authenticate_user(reg_email, pw1)
                    st.success("Account created and signed in!")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
else:
    top_l, top_r = st.columns([4, 1])
    with top_l:
        st.markdown(f"### 👋 {user['full_name']}")
        st.caption(f"📧 {user['email']}" + (f"  •  📱 {user['phone']}" if user.get("phone") else ""))
    with top_r:
        if st.button("Sign Out", use_container_width=True):
            st.session_state.pop("user", None)
            st.rerun()

    tab_reports, tab_requests = st.tabs(["📋 My Reports", "📩 Contact Requests"])

    with tab_reports:
        my_items = list_user_items(user["id"])
        if not my_items:
            st.markdown(
                """
                <div class="findit-empty">
                    <strong>You have no linked reports yet</strong><br/>
                    Reports submitted while signed in appear here for editing and status updates.
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for item in my_items:
                item_id = item["id"]
                with st.container(border=True):
                    hdr_l, hdr_r = st.columns([3, 1])
                    hdr_l.markdown(
                        f"**#{item_id} — {item['title']}** "
                        f"(`{item['report_type'].upper()}` • `{item['status'].upper()}`)"
                    )
                    if hdr_r.button(
                        "🎉 Mark Returned",
                        key=f"ret_{item_id}",
                        disabled=(item["status"] == "returned"),
                        use_container_width=True,
                    ):
                        update_item_status(item_id, "returned")
                        st.rerun()

                    with st.expander("Edit or Remove Report"):
                        with st.form(f"edit_item_{item_id}"):
                            new_title = st.text_input("Item Name", value=item["title"])
                            c1, c2, c3 = st.columns(3)
                            new_cat = c1.selectbox(
                                "Category",
                                options=CATEGORIES,
                                index=CATEGORIES.index(item["category"])
                                if item["category"] in CATEGORIES
                                else 0,
                            )
                            new_loc = c2.text_input("Location", value=item["location"])
                            new_status = c3.selectbox(
                                "Status",
                                options=list(ITEM_STATUSES),
                                index=list(ITEM_STATUSES).index(item["status"]),
                            )
                            new_desc = st.text_area("Description", value=item["description"])
                            save_col, del_col = st.columns(2)
                            save_clicked = save_col.form_submit_button(
                                "Save Changes", type="primary", use_container_width=True
                            )
                            delete_clicked = del_col.form_submit_button(
                                "🗑️ Delete Report", use_container_width=True
                            )

                        if save_clicked:
                            update_user_item(
                                item_id=item_id,
                                user_id=user["id"],
                                title=new_title,
                                description=new_desc,
                                category=new_cat,
                                location=new_loc,
                                status=new_status,
                            )
                            st.success("Report updated.")
                            st.rerun()
                        if delete_clicked:
                            delete_user_item(item_id, user["id"])
                            st.warning("Report deleted.")
                            st.rerun()

    with tab_requests:
        requests = list_contact_requests_for_user(user["id"])
        if not requests:
            st.markdown(
                """
                <div class="findit-empty">
                    <strong>No contact requests yet</strong><br/>
                    When someone requests contact on a match involving your item, it will appear here.
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for req in requests:
                req_id = req["request_id"]
                req_status = req["request_status"]
                with st.container(border=True):
                    st.markdown(
                        f"**Request #{req_id}** for Match #{req['match_id']} "
                        f"(`{req['lost_title']}` ↔ `{req['found_title']}`) — **{req_status.upper()}**"
                    )
                    st.write(f"**From:** {req['requester_name']}")
                    st.info(f"**Verification message:** {req['message']}")

                    if req_status == "approved":
                        st.success(f"Approved! Contact email: **{req['requester_email']}**")
                    elif req_status == "pending":
                        c1, c2, _ = st.columns([1, 1, 2])
                        if c1.button("✅ Approve", key=f"app_req_{req_id}", use_container_width=True):
                            update_contact_request_status(req_id, "approved")
                            st.rerun()
                        if c2.button("❌ Decline", key=f"dec_req_{req_id}", use_container_width=True):
                            update_contact_request_status(req_id, "declined")
                            st.rerun()
