"""CAMPUSOS — AI-powered smart campus management MVP."""

from __future__ import annotations

import html
import re
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

import ai_engine
import database as db


st.set_page_config(
    page_title="CAMPUSOS | Smart Campus",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)
db.init_db()

NAVY = "#0F233A"
BLUE = "#2563EB"
TEAL = "#0F766E"

DEPARTMENTS = [
    "Computer Science",
    "Mathematics",
    "Software Engineering",
    "Computer Engineering",
    "Electrical Engineering",
    "Management Sciences",
    "Physics",
    "Chemistry",
    "Economics",
    "Biosciences",
]

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'DM Sans', sans-serif;
    }}

    /* 1. Light canvas -> dark ink everywhere in main area */
    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {{
        background: #F4F7FA !important;
        color: #0F172A !important;
    }}
    [data-testid="stHeader"] {{
        background: #F4F7FA !important;
    }}
    [data-testid="stMain"] p,
    [data-testid="stMain"] span,
    [data-testid="stMain"] label,
    [data-testid="stMain"] div,
    [data-testid="stMain"] h1,
    [data-testid="stMain"] h2,
    [data-testid="stMain"] h3,
    [data-testid="stMain"] h4 {{
        color: #0F172A;
    }}

    /* 2. Light professional sidebar -> strict dark text everywhere */
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] > div:first-child {{
        background: #FFFFFF !important;
        border-right: 1px solid #DCE5EF !important;
    }}
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] div,
    [data-testid="stSidebar"] .stMarkdown {{
        color: #0F172A !important;
    }}
    [data-testid="stSidebar"] input,
    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] [data-baseweb="select"] span {{
        background: #F8FAFC !important;
        color: #0F172A !important;
        border-color: #CBD5E1 !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="radio"] label,
    [data-testid="stSidebar"] [data-baseweb="radio"] span {{
        color: #0F172A !important;
        background: transparent !important;
    }}
    [data-testid="stSidebar"] [data-testid="stAlert"] {{
        background: #F0FDFA !important;
        color: #0F172A !important;
        border: 1px solid #99F6E4 !important;
    }}
    [data-testid="stSidebar"] [data-testid="stAlert"] * {{
        color: #0F172A !important;
    }}

    /* 3. Dark hero banner -> crisp white text */
    .hero {{
        padding: 1.5rem 1.8rem;
        border-radius: 20px;
        background: linear-gradient(115deg, {NAVY} 0%, #1B4965 65%, {TEAL} 100%);
        margin-bottom: 1.15rem;
        box-shadow: 0 10px 28px rgba(15, 35, 58, 0.16);
    }}
    .hero, .hero * {{
        color: #FFFFFF !important;
    }}
    .hero .eyebrow {{
        color: #5EEAD4 !important;
        text-transform: uppercase;
        letter-spacing: .14em;
        font-weight: 700;
        font-size: .72rem;
    }}
    .hero h1 {{
        font-family: 'Manrope', sans-serif;
        font-size: 2rem;
        margin: .15rem 0 0;
    }}
    .hero p {{
        color: #E2F1F8 !important;
        margin: .4rem 0 0;
    }}

    /* 4. White cards & bordered containers -> dark text */
    .card,
    [data-testid="stVerticalBlockBorderWrapper"] > div {{
        background: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #DCE5EF !important;
        border-radius: 16px !important;
    }}
    .card h3 {{
        color: #0F172A !important;
        margin-top: 0;
    }}
    .small-muted {{
        color: #475569 !important;
        font-size: .9rem;
    }}

    /* 5. Metric cards -> strict white background, dark text */
    [data-testid="stMetric"] {{
        background: #FFFFFF !important;
        border: 1px solid #DCE5EF !important;
        border-radius: 16px !important;
        padding: 1rem 1.15rem !important;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05) !important;
    }}
    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] * {{
        color: #475569 !important;
        font-weight: 600 !important;
    }}
    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] * {{
        color: #0F172A !important;
        font-weight: 700 !important;
    }}
    [data-testid="stMetricDelta"],
    [data-testid="stMetricDelta"] * {{
        color: {TEAL} !important;
        font-weight: 600 !important;
    }}

    /* 6. Tabs -> clear inactive & active states */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
        border-bottom: 1px solid #CBD5E1;
    }}
    .stTabs [data-baseweb="tab"] {{
        background: #E2E8F0 !important;
        border-radius: 10px 10px 0 0 !important;
        padding: .55rem 1rem !important;
    }}
    .stTabs [data-baseweb="tab"] p,
    .stTabs [data-baseweb="tab"] span {{
        color: #1E293B !important;
        font-weight: 600 !important;
    }}
    .stTabs [aria-selected="true"] {{
        background: #FFFFFF !important;
        border: 1px solid #CBD5E1 !important;
        border-bottom: none !important;
    }}
    .stTabs [aria-selected="true"] p,
    .stTabs [aria-selected="true"] span {{
        color: {TEAL} !important;
        font-weight: 700 !important;
    }}

    /* 7. Inputs, textareas & alerts in main area */
    [data-testid="stMain"] input,
    [data-testid="stMain"] textarea,
    [data-testid="stMain"] [data-baseweb="select"] > div {{
        background: #FFFFFF !important;
        color: #0F172A !important;
        border-color: #CBD5E1 !important;
    }}
    [data-testid="stMain"] [data-testid="stAlert"] {{
        background: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #CBD5E1 !important;
        border-left: 5px solid {TEAL} !important;
    }}
    [data-testid="stMain"] [data-testid="stAlert"] * {{
        color: #0F172A !important;
    }}

    /* 8. Buttons -> high-contrast solid fills */
    .stButton > button,
    .stFormSubmitButton > button,
    .stDownloadButton > button {{
        border-radius: 10px !important;
        font-weight: 600 !important;
        background: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #CBD5E1 !important;
    }}
    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"] {{
        background: {TEAL} !important;
        color: #FFFFFF !important;
        border: 1px solid {TEAL} !important;
    }}
    .stButton > button[kind="primary"] *,
    .stFormSubmitButton > button[kind="primary"] * {{
        color: #FFFFFF !important;
    }}

    /* 9. Status badges */
    .badge {{
        display: inline-block;
        border-radius: 999px;
        padding: .24rem .68rem;
        font-size: .76rem;
        font-weight: 700;
    }}
    .badge-approved {{ background: #D1FAE5; color: #065F46 !important; }}
    .badge-pending {{ background: #FEF3C7; color: #92400E !important; }}
    .badge-rejected {{ background: #FEE2E2; color: #991B1B !important; }}
    .badge-confirmed {{ background: #DBEAFE; color: #1E40AF !important; }}

    footer {{ visibility: hidden; }}
    </style>
    """,
    unsafe_allow_html=True,
)


def fetch_all(query: str, params: tuple = ()) -> list[dict]:
    """Run a parameterized read query and return plain dictionaries."""
    with db.get_connection() as con:
        return [dict(row) for row in con.execute(query, params).fetchall()]


def safe_text(value: object, limit: int = 300) -> str:
    """Normalize user text and reject empty/oversized values."""
    cleaned = re.sub(r"\s+", " ", str(value or "")).strip()
    if not cleaned:
        raise ValueError("This field is required.")
    if len(cleaned) > limit:
        raise ValueError(f"Please keep this field to {limit} characters or fewer.")
    return cleaned


def badge(status: str) -> str:
    css = {
        "Approved": "approved",
        "Pending": "pending",
        "Rejected": "rejected",
        "Confirmed": "confirmed",
    }.get(status, "pending")
    return f'<span class="badge badge-{css}">{html.escape(status)}</span>'


def certificate_html(row: dict) -> str:
    """Create a self-contained, printable certificate/receipt HTML document."""
    name = html.escape(str(row.get("full_name") or "Student"))
    doc_type = html.escape(str(row.get("document_type") or "University Document"))
    purpose = html.escape(str(row.get("purpose") or ""))
    token = html.escape(str(row["verification_hash"]))
    stamp = html.escape(str(row.get("reviewed_at") or row.get("requested_at") or ""))
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>{doc_type} | CAMPUSOS</title>
    <style>body{{font:16px Arial,sans-serif;background:#f2f6fb;color:#172a40;padding:40px}}main{{max-width:760px;margin:auto;background:white;padding:54px;border:8px double #b5cce0;text-align:center}}h1{{color:#174977}}.id{{font-family:monospace;word-break:break-all;background:#edf4fa;padding:12px}}small{{color:#53677c}}</style></head>
    <body><main><small>COMSATS UNIVERSITY · CAMPUSOS DIGITAL SERVICES</small><h1>{doc_type}</h1><p>This document confirms that</p><h2>{name}</h2><p>has an approved university request for:</p><p><strong>{purpose}</strong></p><p>Approved: {stamp}</p><hr><p>Digital Verification ID</p><div class="id">{token}</div><small>Verify this ID using the public CAMPUSOS certificate verification page.</small></main></body></html>"""


def login_sidebar() -> dict | None:
    with st.sidebar:
        st.markdown(
            f"<div style='font-size:1.4rem;font-weight:800;color:{NAVY}'>🎓 CAMPUSOS</div>"
            "<p style='color:#475569;margin-top:0'>Smart campus · paperless services</p>",
            unsafe_allow_html=True,
        )
        st.divider()

        if st.session_state.get("user"):
            user = st.session_state.user
            st.success(f"Signed in as {user['full_name']}")
            st.caption(f"Role: {user['role']} · Dept: {user['department']}")
            st.checkbox("Open public verification", key="public_verification_view")
            if st.button("Sign out", use_container_width=True):
                st.session_state.pop("user", None)
                st.session_state.pop("public_verification_view", None)
                st.rerun()
            return user

        auth_mode = st.radio("Account access", ["Sign In", "Sign Up"], horizontal=True, key="auth_mode")

        if auth_mode == "Sign In":
            st.caption("DEMO OR REGISTERED ACCOUNT")
            role = st.selectbox("Portal role", ["Student", "Admin/Faculty"], key="role_select")
            username = st.text_input("Username", value="student" if role == "Student" else "faculty")
            password = st.text_input(
                "Password",
                value="student123" if role == "Student" else "admin123",
                type="password",
            )
            if st.button("Sign in", use_container_width=True, type="primary"):
                user = db.get_user(username.strip(), password, role)
                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("Those credentials do not match this portal.")
            st.info("Demo accounts: student / student123 · faculty / admin123")
        else:
            st.caption("CREATE A NEW ACCOUNT")
            role = st.selectbox("Register as", ["Student", "Admin/Faculty"], key="signup_role")

            with st.form("signup_form", clear_on_submit=False):
                full_name = st.text_input("Full name", placeholder="e.g., Bilal Ahmed")
                username = st.text_input("Username", placeholder="e.g., bilal.math")
                email = st.text_input("University email", placeholder="bilal@student.comsats.edu.pk")
                password = st.text_input("Password (min 6 chars)", type="password")
                department = st.selectbox("Department", DEPARTMENTS)

                if role == "Student":
                    cgpa = st.number_input("CGPA", min_value=0.0, max_value=4.0, value=3.50, step=0.01)
                    attendance_pct = st.number_input("Attendance %", min_value=0.0, max_value=100.0, value=85.0, step=0.5)
                    dues_status = st.selectbox("Dues status", ["Clear", "Outstanding"])
                else:
                    cgpa = None
                    attendance_pct = None
                    dues_status = "Clear"

                created = st.form_submit_button("Create account", use_container_width=True, type="primary")

            if created:
                try:
                    user = db.create_user(
                        username=username,
                        password=password,
                        full_name=full_name,
                        role=role,
                        department=department,
                        email=email,
                        cgpa=cgpa,
                        attendance_pct=attendance_pct,
                        dues_status=dues_status,
                    )
                    st.session_state.user = user
                    st.success("Account created. Signing you in…")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    return st.session_state.get("user")


def render_student(user: dict) -> None:
    requests = fetch_all(
        "SELECT * FROM document_requests WHERE user_id = ? ORDER BY requested_at DESC",
        (user["id"],),
    )
    bookings = fetch_all(
        "SELECT * FROM resource_bookings WHERE user_id = ? ORDER BY booking_date DESC",
        (user["id"],),
    )
    pending = sum(item["status"] == "Pending" for item in requests)
    approved = sum(item["status"] == "Approved" for item in requests)
    st.markdown(
        f"<div class='hero'><div class='eyebrow'>Student workspace · {html.escape(user['department'])}</div>"
        f"<h1>Welcome back, {html.escape(user['full_name'].split()[0])}</h1>"
        "<p>Your campus services, applications, and bookings in one place.</p></div>",
        unsafe_allow_html=True,
    )
    k1, k2, k3 = st.columns(3)
    k1.metric("CGPA", f"{user.get('cgpa') or 0:.2f} / 4.00")
    k2.metric("Attendance", f"{user.get('attendance_pct') or 0:.1f}%")
    k3.metric("Applications", f"{pending} pending", f"{approved} approved")

    apply_tab, status_tab, booking_tab, assistant_tab = st.tabs(
        ["✦ New application", "▤ My requests", "⌖ Room booking", "✧ Campus AI"]
    )
    with apply_tab:
        st.subheader("Paperless application")
        with st.form("application_form", clear_on_submit=True):
            doc_type = st.selectbox(
                "Service",
                [
                    "Character Certificate",
                    "Fee Installment",
                    "Event NOC",
                    "Bonafide Certificate",
                    "Transcript Request",
                ],
            )
            purpose = st.text_area(
                "Purpose / details",
                placeholder="Tell us why you need this service…",
                max_chars=500,
            )
            submitted = st.form_submit_button("Submit application", type="primary")
        if submitted:
            try:
                clean_purpose = safe_text(purpose, 500)
                result = db.create_document_request(user["id"], doc_type, clean_purpose)
                st.success(
                    f"Application submitted. AI record score: {result['eligibility_score']:.1f}/100. "
                    f"Reference: {result['verification_hash'][:12]}…"
                )
            except ValueError as exc:
                st.error(str(exc))

    with status_tab:
        st.subheader("Application status")
        if not requests:
            st.info("No applications yet. Your requests will appear here.")
        for row in requests:
            with st.container(border=True):
                left, right = st.columns([3, 1])
                with left:
                    st.markdown(
                        f"**{html.escape(row['document_type'])}** &nbsp; {badge(row['status'])}",
                        unsafe_allow_html=True,
                    )
                    st.caption(f"Purpose: {row['purpose']} · Requested: {row['requested_at']}")
                    if row.get("review_note"):
                        st.caption(f"Review note: {row['review_note']}")
                with right:
                    if row["status"] == "Approved":
                        cert = {**row, "full_name": user["full_name"]}
                        st.download_button(
                            "Download certificate",
                            certificate_html(cert),
                            file_name=f"campusos-{row['id']}.html",
                            mime="text/html",
                            key=f"cert-{row['id']}",
                            use_container_width=True,
                        )
                        st.caption("HTML · printable")
                    st.caption(f"AI score {row['eligibility_score']:.0f}/100")

    with booking_tab:
        st.subheader("Reserve a campus space")
        st.caption("A resource can have only one active reservation for a date and time slot.")
        resources = {
            "Seminar Room": "Classroom",
            "CS Lab 1": "Lab",
            "Engineering Lab": "Lab",
            "Auditorium": "Auditorium",
        }
        with st.form("booking_form", clear_on_submit=True):
            resource = st.selectbox("Space", list(resources))
            booking_day = st.date_input(
                "Date",
                min_value=date.today(),
                value=date.today() + timedelta(days=1),
            )
            time_slot = st.selectbox(
                "Time slot",
                [
                    "09:00-10:00",
                    "10:00-11:00",
                    "11:00-12:00",
                    "12:00-13:00",
                    "14:00-15:00",
                    "15:00-16:00",
                ],
            )
            purpose_booking = st.text_input("Booking purpose", max_chars=160)
            book = st.form_submit_button("Check availability & reserve", type="primary")
        if book:
            try:
                db.create_booking(
                    user["id"],
                    resource,
                    resources[resource],
                    booking_day.isoformat(),
                    time_slot,
                    safe_text(purpose_booking, 160),
                )
                st.success("Space reserved. Your slot is confirmed.")
            except ValueError as exc:
                st.error(str(exc))
        st.markdown("#### Your bookings")
        if bookings:
            st.dataframe(
                pd.DataFrame(bookings)[
                    ["resource_name", "resource_type", "booking_date", "time_slot", "purpose", "status"]
                ],
                hide_index=True,
                use_container_width=True,
            )
        else:
            st.caption("No bookings yet.")

    with assistant_tab:
        st.subheader("Campus Policy Assistant")
        st.caption(
            f"Knowledge base mode: **{ai_engine.ai_mode()}** · Responses are grounded in the sample policy notes."
        )
        question = st.text_input(
            "Ask a university policy question",
            placeholder="What attendance is required for the final exam?",
            max_chars=400,
            key="policy_question",
        )
        if st.button("Ask Campus AI", type="primary"):
            try:
                result = ai_engine.answer_policy_question(safe_text(question, 400))
                st.session_state.policy_answer = result
            except ValueError as exc:
                st.error(str(exc))
        if st.session_state.get("policy_answer"):
            result = st.session_state.policy_answer
            st.info(result["answer"])
            if result["sources"]:
                st.caption(
                    "Policy sections: "
                    + ", ".join(result["sources"])
                    + f" · {result['mode']} mode"
                )


def render_admin(user: dict) -> None:
    dept = user["department"]
    st.markdown(
        f"<div class='hero'><div class='eyebrow'>Faculty workspace · {html.escape(dept)}</div>"
        "<h1>Department command center</h1>"
        "<p>Review your department's student requests, track student records, and monitor shared campus spaces.</p></div>",
        unsafe_allow_html=True,
    )

    scope = st.radio(
        "View scope",
        [f"My Department ({dept})", "All Departments (Campus-Wide)"],
        horizontal=True,
        key="admin_scope",
    )
    dept_only = scope.startswith("My Department")

    if dept_only:
        requests = fetch_all(
            "SELECT d.*, u.full_name, u.username, u.department, u.cgpa, u.attendance_pct, u.dues_status "
            "FROM document_requests d JOIN users u ON u.id = d.user_id "
            "WHERE LOWER(u.department) = LOWER(?) "
            "ORDER BY CASE d.status WHEN 'Pending' THEN 0 ELSE 1 END, d.requested_at DESC",
            (dept,),
        )
        students = fetch_all(
            "SELECT full_name, username, department, email, cgpa, attendance_pct, dues_status "
            "FROM users WHERE role = 'Student' AND LOWER(department) = LOWER(?) "
            "ORDER BY full_name",
            (dept,),
        )
    else:
        requests = fetch_all(
            "SELECT d.*, u.full_name, u.username, u.department, u.cgpa, u.attendance_pct, u.dues_status "
            "FROM document_requests d JOIN users u ON u.id = d.user_id "
            "ORDER BY CASE d.status WHEN 'Pending' THEN 0 ELSE 1 END, d.requested_at DESC"
        )
        students = fetch_all(
            "SELECT full_name, username, department, email, cgpa, attendance_pct, dues_status "
            "FROM users WHERE role = 'Student' ORDER BY department, full_name"
        )

    bookings = fetch_all(
        "SELECT b.*, u.full_name, u.department FROM resource_bookings b "
        "JOIN users u ON u.id = b.user_id WHERE b.status = 'Confirmed'"
    )

    pending = [r for r in requests if r["status"] == "Pending"]
    completed = [r for r in requests if r["status"] in {"Approved", "Rejected"}]
    turnaround = 0.0
    durations = []
    for r in completed:
        try:
            start = datetime.fromisoformat(r["requested_at"])
            end = datetime.fromisoformat(r["reviewed_at"])
            durations.append(max(0.0, (end - start).total_seconds() / 3600))
        except (TypeError, ValueError):
            pass
    if durations:
        turnaround = sum(durations) / len(durations)
    today = date.today().isoformat()
    booked_today = len({b["resource_name"] for b in bookings if b["booking_date"] == today})
    utilization = booked_today / 4 * 100

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Pending requests", len(pending))
    m2.metric("Room utilization · today", f"{utilization:.0f}%", f"{booked_today}/4 spaces")
    m3.metric(
        "Avg. turnaround",
        f"{turnaround:.1f} hrs",
        help="Mean elapsed hours for reviewed requests in the selected scope.",
    )
    m4.metric("Linked students", len(students))

    analytics_tab, queue_tab, students_tab, bookings_tab = st.tabs(
        ["◫ Analytics", "▤ Review queue", "🎓 Students directory", "⌖ Bookings"]
    )
    with analytics_tab:
        left, right = st.columns(2)
        with left:
            st.markdown("#### Booking activity by space (Campus-Wide)")
            if bookings:
                bdf = pd.DataFrame(bookings)
                counts = (
                    bdf.groupby(["resource_name", "resource_type"], as_index=False)
                    .size()
                    .rename(columns={"size": "Bookings"})
                )
                fig = px.bar(
                    counts,
                    x="resource_name",
                    y="Bookings",
                    color="resource_type",
                    color_discrete_sequence=[BLUE, TEAL, "#7c61d4"],
                    template="plotly_white",
                )
                fig.update_layout(
                    margin=dict(l=5, r=5, t=10, b=5),
                    legend_title_text="Space type",
                    xaxis_title="",
                    yaxis_title="Bookings",
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Booking activity will appear as spaces are reserved.")
        with right:
            st.markdown("#### Request turnaround")
            if durations:
                tdf = pd.DataFrame({"Hours to review": durations})
                fig2 = px.histogram(
                    tdf,
                    x="Hours to review",
                    nbins=8,
                    color_discrete_sequence=[TEAL],
                    template="plotly_white",
                )
                fig2.update_layout(
                    margin=dict(l=5, r=5, t=10, b=5),
                    xaxis_title="Hours",
                    yaxis_title="Requests",
                )
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("Turnaround chart appears after requests are reviewed.")
        if requests:
            counts = (
                pd.DataFrame(requests)
                .groupby(["document_type", "status"], as_index=False)
                .size()
                .rename(columns={"size": "Requests"})
            )
            st.markdown("#### Request mix")
            fig3 = px.bar(
                counts,
                x="document_type",
                y="Requests",
                color="status",
                barmode="stack",
                color_discrete_map={"Pending": "#f2ad38", "Approved": TEAL, "Rejected": "#d75c68"},
                template="plotly_white",
            )
            fig3.update_layout(
                margin=dict(l=5, r=5, t=10, b=5),
                xaxis_title="",
                yaxis_title="Requests",
            )
            st.plotly_chart(fig3, use_container_width=True)

    with queue_tab:
        st.markdown("#### Pending applications")
        if not pending:
            st.success("Queue clear. No pending requests in this view.")
        for row in pending:
            with st.container(border=True):
                top_left, top_right = st.columns([4, 1])
                top_left.markdown(
                    f"**{html.escape(row['document_type'])}** · {html.escape(row['full_name'])} · {html.escape(row['department'])}"
                )
                top_right.markdown(badge("Pending"), unsafe_allow_html=True)
                st.caption(f"Purpose: {row['purpose']} · Submitted: {row['requested_at']}")
                student = {
                    "full_name": row["full_name"],
                    "cgpa": row["cgpa"],
                    "attendance_pct": row["attendance_pct"],
                    "dues_status": row["dues_status"],
                }
                request_payload = {"document_type": row["document_type"], "purpose": row["purpose"]}
                analysis = ai_engine.verify_application(request_payload, student)
                c1, c2, c3 = st.columns([1, 1, 3])
                c1.metric("Eligibility score", f"{analysis['eligibility_score']:.0f}/100")
                c2.metric("Priority", analysis["priority"])
                c3.markdown(
                    f"**AI recommendation:** {analysis['recommendation']}  \n{analysis['admin_summary']}"
                )
                if analysis["anomalies"]:
                    st.warning(" · ".join(analysis["anomalies"]))
                st.caption(f"Analysis mode: {analysis['mode']} · Advisory only; faculty decision is required.")
                with st.expander("Review notes"):
                    note = st.text_input(
                        "Optional note for student",
                        key=f"note-{row['id']}",
                        max_chars=300,
                    )
                act1, act2, _ = st.columns([1, 1, 4])
                if act1.button("Approve", key=f"approve-{row['id']}", type="primary"):
                    try:
                        db.review_document_request(row["id"], st.session_state.user["id"], "Approved", note)
                        st.rerun()
                    except (ValueError, PermissionError) as exc:
                        st.error(str(exc))
                if act2.button("Reject", key=f"reject-{row['id']}"):
                    try:
                        db.review_document_request(row["id"], st.session_state.user["id"], "Rejected", note)
                        st.rerun()
                    except (ValueError, PermissionError) as exc:
                        st.error(str(exc))

    with students_tab:
        st.markdown("#### Linked student records")
        if students:
            sdf = pd.DataFrame(students)
            st.dataframe(
                sdf[["full_name", "username", "department", "email", "cgpa", "attendance_pct", "dues_status"]],
                hide_index=True,
                use_container_width=True,
            )
        else:
            st.info("No students are registered in this department yet.")

    with bookings_tab:
        st.markdown("#### Confirmed room reservations (Campus-Wide)")
        if bookings:
            bdf = pd.DataFrame(bookings)
            st.dataframe(
                bdf[
                    ["booking_date", "time_slot", "resource_name", "resource_type", "full_name", "department", "purpose"]
                ].sort_values(["booking_date", "time_slot"]),
                hide_index=True,
                use_container_width=True,
            )
        else:
            st.info("No confirmed bookings are currently recorded.")


def render_public_verification() -> None:
    st.markdown(
        "<div class='hero'><div class='eyebrow'>Open verification</div><h1>Verify a digital certificate</h1><p>Check an approval directly against the CAMPUSOS request registry.</p></div>",
        unsafe_allow_html=True,
    )
    token = st.text_input("Verification ID", placeholder="Paste the full verification ID", max_chars=64)
    if st.button("Verify certificate", type="primary"):
        normalized = token.strip().lower()
        if not re.fullmatch(r"[a-f0-9]{64}", normalized):
            st.error("Enter a valid 64-character verification ID.")
        else:
            rows = fetch_all(
                "SELECT d.document_type, d.status, d.purpose, d.requested_at, d.reviewed_at, "
                "d.verification_hash, u.full_name, u.department "
                "FROM document_requests d JOIN users u ON u.id = d.user_id "
                "WHERE d.verification_hash = ?",
                (normalized,),
            )
            if not rows or rows[0]["status"] != "Approved":
                st.error("No approved certificate matches that verification ID.")
            else:
                row = rows[0]
                st.success("Authentic approved CAMPUSOS document")
                st.markdown(f"**{html.escape(row['document_type'])}**")
                st.write(f"Issued to: {row['full_name']}")
                st.write(f"Department: {row['department']}")
                st.write(f"Purpose: {row['purpose']}")
                st.write(f"Approved: {row['reviewed_at'] or 'Approval recorded'}")
                st.caption(
                    "Verification confirms this ID is attached to an approved record in this CAMPUSOS database."
                )


user = login_sidebar()
if st.session_state.get("public_verification_view"):
    render_public_verification()
elif user and user["role"] == "Student":
    render_student(user)
elif user and user["role"] == "Admin/Faculty":
    render_admin(user)
else:
    st.markdown(
        "<div class='hero'><div class='eyebrow'>AI-powered smart campus</div><h1>University services, made simple.</h1><p>Paperless requests · instant room booking · policy answers · verifiable digital certificates</p></div>",
        unsafe_allow_html=True,
    )
    left, center, right = st.columns(3)
    left.markdown(
        "<div class='card'><h3>✦ Paperless services</h3><p class='small-muted'>Submit certificates, fee installment requests, and event NOCs. Track progress from one dashboard.</p></div>",
        unsafe_allow_html=True,
    )
    center.markdown(
        "<div class='card'><h3>⌖ Smart spaces</h3><p class='small-muted'>Find and reserve seminar rooms or labs with conflict checks built into every booking.</p></div>",
        unsafe_allow_html=True,
    )
    right.markdown(
        "<div class='card'><h3>✧ Campus AI</h3><p class='small-muted'>Get policy grounded answers and clear application triage for university staff.</p></div>",
        unsafe_allow_html=True,
    )

    public_tab, about_tab = st.tabs(["🔎 Public certificate verification", "About CAMPUSOS"])
    with public_tab:
        render_public_verification()
    with about_tab:
        st.markdown("### A connected campus experience")
        st.write(
            "CAMPUSOS brings student services, shared room scheduling, department-scoped administrative review, and policy information together in a lightweight web app."
        )
        st.caption(f"AI assistant: {ai_engine.ai_mode()} · Sample policy knowledge base · SQLite local database")