from pathlib import Path
import uuid
import json

import cv2
import pandas as pd
import streamlit as st

from model import analyze_road_image
from severity import calculate_severity

from database import (
    init_db,
    add_report,
    get_reports,
    get_report_by_id,
    update_report,
    get_stats,
    get_area_stats,
)


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_DIR = BASE_DIR / "uploads"

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

init_db()


# ============================================================
# STREAMLIT CONFIG
# ============================================================

st.set_page_config(
    page_title="LebRoad AI",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# SESSION STATE
# ============================================================

if "gov_logged_in" not in st.session_state:
    st.session_state.gov_logged_in = False


# ============================================================
# CUSTOM STYLE
# ============================================================

st.markdown(
    """
    <style>

    .main-title {
        font-size: 2.7rem;
        font-weight: 750;
        margin-bottom: 0.2rem;
    }

    .subtitle {
        font-size: 1.05rem;
        color: #9da3ae;
        margin-bottom: 1.5rem;
    }

    .section-label {
        font-size: 1.15rem;
        font-weight: 650;
        margin-bottom: 0.7rem;
    }

    .priority-high {
        padding: 10px 14px;
        border-radius: 8px;
        background-color: rgba(255, 75, 75, 0.18);
        border: 1px solid rgba(255, 75, 75, 0.55);
        font-weight: 600;
    }

    .priority-medium {
        padding: 10px 14px;
        border-radius: 8px;
        background-color: rgba(255, 165, 0, 0.15);
        border: 1px solid rgba(255, 165, 0, 0.55);
        font-weight: 600;
    }

    .priority-low {
        padding: 10px 14px;
        border-radius: 8px;
        background-color: rgba(50, 205, 50, 0.12);
        border: 1px solid rgba(50, 205, 50, 0.45);
        font-weight: 600;
    }

    .status-card {
        padding: 14px;
        border-radius: 8px;
        border: 1px solid rgba(128, 128, 128, 0.35);
        margin-top: 8px;
        margin-bottom: 8px;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# HELPERS
# ============================================================

def priority_badge(priority):

    if priority == "High":
        return (
            '<div class="priority-high">'
            '🔴 High Maintenance Priority'
            '</div>'
        )

    if priority == "Medium":
        return (
            '<div class="priority-medium">'
            '🟠 Medium Maintenance Priority'
            '</div>'
        )

    if priority == "Low":
        return (
            '<div class="priority-low">'
            '🟢 Low Maintenance Priority'
            '</div>'
        )

    return (
        '<div class="status-card">'
        '⚪ No supported road damage detected'
        '</div>'
    )


def valid_google_maps_url(url):

    if not url:
        return False

    return (
        url.startswith("https://")
        or url.startswith("http://")
    )


def safe_detections(report):

    if "detections" in report:
        return report["detections"]

    raw = report.get(
        "detections_json",
        "[]",
    )

    try:
        return json.loads(
            raw or "[]"
        )

    except Exception:
        return []


def status_description(status):

    descriptions = {

        "New":
            "The report has been received and is waiting for review.",

        "Under Review":
            "The reported road damage is currently being reviewed.",

        "Scheduled":
            "The issue has been reviewed and maintenance has been scheduled.",

        "Resolved":
            "The road issue has been marked as resolved.",
    }

    return descriptions.get(
        status,
        "Status unavailable.",
    )


def status_progress(status):

    statuses = [
        "New",
        "Under Review",
        "Scheduled",
        "Resolved",
    ]

    try:
        index = statuses.index(
            status
        )

    except ValueError:
        index = 0

    return (
        statuses,
        index,
        (index + 1) / len(statuses),
    )


# ============================================================
# GOVERNMENT LOGIN
# ============================================================

def government_login():

    st.markdown(
        '<div class="main-title">'
        'Government Portal'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="subtitle">'
        'Authorized road-maintenance access'
        '</div>',
        unsafe_allow_html=True,
    )

    left, center, right = st.columns(
        [1, 2, 1]
    )

    with center:

        with st.container(
            border=True
        ):

            username = st.text_input(
                "Username",
                key="government_username",
            )

            password = st.text_input(
                "Password",
                type="password",
                key="government_password",
            )

            if st.button(
                "Log In",
                type="primary",
                use_container_width=True,
            ):

                entered_username = (
                    username.strip()
                )

                entered_password = (
                    password.strip()
                )

                if (
                    entered_username == "government"
                    and
                    entered_password == "LebRoad2026"
                ):

                    st.session_state.gov_logged_in = True

                    st.rerun()

                else:

                    st.error(
                        "Invalid username or password."
                    )


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title(
    "🛣️ LebRoad AI"
)

st.sidebar.caption(
    "AI Road Monitoring for Lebanon"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Citizen Report",
        "Track Report",
        "Government Portal",
    ],
)

st.sidebar.divider()

st.sidebar.caption(
    "LebNet Tech Fellows Project"
)


# ============================================================
# CITIZEN REPORT
# ============================================================

if page == "Citizen Report":

    st.markdown(
        '<div class="main-title">'
        'Report Road Damage'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="subtitle">'
        'Help identify damaged roads across Lebanon. '
        'Upload a road image and location, and LebRoad AI '
        'will automatically analyze the visible damage.'
        '</div>',
        unsafe_allow_html=True,
    )


    # ========================================================
    # STEP 1 - IMAGE
    # ========================================================

    with st.container(
        border=True
    ):

        st.subheader(
            "1. Upload Road Photo"
        )

        st.caption(
            "Use a clear photograph where the damaged "
            "road surface is visible."
        )

        uploaded_file = st.file_uploader(
            "Choose a road image",
            type=[
                "jpg",
                "jpeg",
                "png",
            ],
        )

        if uploaded_file:

            st.image(
                uploaded_file,
                caption="Submitted road image",
                use_container_width=True,
            )


    # ========================================================
    # STEP 2 - LOCATION
    # ========================================================

    with st.container(
        border=True
    ):

        st.subheader(
            "2. Road Location"
        )

        st.caption(
            "Provide enough location information for "
            "the responsible authority to identify the road."
        )

        col1, col2 = st.columns(2)

        with col1:

            area = st.text_input(
                "Area / City *",
                placeholder="Example: Jounieh",
            )

        with col2:

            street = st.text_input(
                "Street / Road *",
                placeholder="Example: Main Highway",
            )

        landmark = st.text_input(
            "Nearest Landmark",
            placeholder=(
                "Example: near Fouad Chehab Stadium"
            ),
        )

        google_maps_url = st.text_input(
            "Google Maps Link",
            placeholder=(
                "Paste a shared Google Maps location link"
            ),
        )

        if google_maps_url:

            if valid_google_maps_url(
                google_maps_url
            ):

                st.success(
                    "Google Maps location added."
                )

            else:

                st.warning(
                    "The link should start with "
                    "http:// or https://"
                )

        description = st.text_area(
            "Additional Description",
            placeholder=(
                "Example: Large pothole in the middle "
                "of the right lane."
            ),
        )


    # ========================================================
    # STEP 3 - SUBMIT
    # ========================================================

    with st.container(
        border=True
    ):

        st.subheader(
            "3. Analyze & Submit"
        )

        st.caption(
            "The AI will analyze the image before "
            "the report is saved."
        )

        if st.button(
            "Analyze Road & Submit Report",
            type="primary",
            use_container_width=True,
        ):

            if uploaded_file is None:

                st.error(
                    "Please upload a road image."
                )

                st.stop()

            if not area.strip():

                st.error(
                    "Please enter the area or city."
                )

                st.stop()

            if not street.strip():

                st.error(
                    "Please enter the street or road."
                )

                st.stop()


            # =================================================
            # SAVE IMAGE
            # =================================================

            token = (
                uuid.uuid4()
                .hex[:10]
            )

            suffix = (
                Path(
                    uploaded_file.name
                )
                .suffix
                .lower()
            )

            if suffix not in [
                ".jpg",
                ".jpeg",
                ".png",
            ]:

                suffix = ".jpg"

            image_path = (
                UPLOAD_DIR
                / f"{token}{suffix}"
            )

            image_path.write_bytes(
                uploaded_file.getbuffer()
            )


            # =================================================
            # AI
            # =================================================

            with st.spinner(
                "LebRoad AI is analyzing the road condition..."
            ):

                result = analyze_road_image(
                    image_path
                )


            if not result[
                "model_ready"
            ]:

                st.error(
                    "The trained AI model "
                    "could not be loaded."
                )

                st.stop()


            # =================================================
            # PRIORITY
            # =================================================

            severity = calculate_severity(
                result[
                    "detections"
                ]
            )


            # =================================================
            # ANNOTATED IMAGE
            # =================================================

            annotated_path = (
                UPLOAD_DIR
                / (
                    f"{token}"
                    "_annotated.jpg"
                )
            )

            if (
                result[
                    "annotated_image"
                ]
                is not None
            ):

                cv2.imwrite(
                    str(
                        annotated_path
                    ),
                    result[
                        "annotated_image"
                    ],
                )

            else:

                annotated_path = None


            # =================================================
            # DATABASE
            # =================================================

            report_id = add_report(

                image_path=str(
                    image_path
                ),

                annotated_image_path=(
                    str(
                        annotated_path
                    )
                    if annotated_path
                    else None
                ),

                area=area.strip(),

                street=street.strip(),

                landmark=landmark.strip(),

                google_maps_url=(
                    google_maps_url.strip()
                ),

                description=(
                    description.strip()
                ),

                damage_summary=(
                    result[
                        "summary"
                    ]
                ),

                detections=(
                    result[
                        "detections"
                    ]
                ),

                severity=(
                    severity[
                        "label"
                    ]
                ),

                severity_score=(
                    severity[
                        "score"
                    ]
                ),

                road_condition_score=(
                    severity[
                        "road_condition_score"
                    ]
                ),
            )


            # =================================================
            # CONFIRMATION
            # =================================================

            st.success(
                "Road report submitted successfully."
            )

            st.info(
                f"### Your Report ID is **#{report_id}**\n\n"
                "Save this number. You can use it in "
                "**Track Report** to follow the report status."
            )


            # =================================================
            # AI RESULT
            # =================================================

            st.subheader(
                "AI Road Assessment"
            )

            if (
                annotated_path
                and
                annotated_path.exists()
            ):

                st.image(
                    str(
                        annotated_path
                    ),
                    use_container_width=True,
                )


            metric1, metric2, metric3 = (
                st.columns(3)
            )

            metric1.metric(
                "Damage Objects",
                len(
                    result[
                        "detections"
                    ]
                ),
            )

            metric2.metric(
                "Maintenance Priority",
                severity[
                    "label"
                ],
            )

            metric3.metric(
                "Road Condition Score",
                (
                    f"{severity['road_condition_score']}"
                    "/100"
                ),
            )


            st.markdown(
                priority_badge(
                    severity[
                        "label"
                    ]
                ),
                unsafe_allow_html=True,
            )


            if result[
                "detections"
            ]:

                st.subheader(
                    "AI Detection Details"
                )

                for (
                    index,
                    detection,
                ) in enumerate(
                    result[
                        "detections"
                    ],
                    start=1,
                ):

                    confidence = (
                        detection[
                            "confidence"
                        ]
                        * 100
                    )

                    area_percent = (
                        detection.get(
                            "area_ratio",
                            0.0,
                        )
                        * 100
                    )

                    with st.container(
                        border=True
                    ):

                        st.markdown(
                            f"### {index}. "
                            f"{detection['class_name']}"
                        )

                        d1, d2 = st.columns(2)

                        d1.metric(
                            "AI Confidence",
                            f"{confidence:.1f}%",
                        )

                        d2.metric(
                            "Detected Image Area",
                            f"{area_percent:.1f}%",
                        )

            else:

                st.info(
                    "The AI did not detect one of the "
                    "supported road-damage classes."
                )


            st.warning(
                "The AI result is intended to support "
                "inspection prioritization. Final maintenance "
                "decisions should be made by qualified authorities."
            )


# ============================================================
# TRACK REPORT
# ============================================================

elif page == "Track Report":

    st.markdown(
        '<div class="main-title">'
        'Track Your Report'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="subtitle">'
        'Enter the Report ID you received when '
        'submitting the road issue.'
        '</div>',
        unsafe_allow_html=True,
    )


    left, center, right = st.columns(
        [1, 2, 1]
    )

    with center:

        with st.container(
            border=True
        ):

            report_id_input = st.number_input(
                "Report ID",
                min_value=1,
                step=1,
            )

            find_report = st.button(
                "Track Report",
                type="primary",
                use_container_width=True,
            )


    if find_report:

        report = get_report_by_id(
            int(
                report_id_input
            )
        )

        if report is None:

            st.error(
                "No report was found with this ID."
            )

        else:

            st.success(
                f"Report #{report['id']} found."
            )


            # =================================================
            # MAIN STATUS
            # =================================================

            status = report.get(
                "status",
                "New"
            )

            priority = report.get(
                "severity",
                "Low"
            )

            metric1, metric2, metric3 = (
                st.columns(3)
            )

            metric1.metric(
                "Current Status",
                status,
            )

            metric2.metric(
                "Maintenance Priority",
                priority,
            )

            metric3.metric(
                "Road Condition Score",
                (
                    f"{report.get('road_condition_score', 100)}"
                    "/100"
                ),
            )

            st.info(
                status_description(
                    status
                )
            )


            # =================================================
            # PROGRESS
            # =================================================

            st.subheader(
                "Report Progress"
            )

            (
                statuses,
                current_position,
                progress_value,
            ) = status_progress(
                status
            )

            st.progress(
                progress_value
            )

            progress_columns = (
                st.columns(4)
            )

            for (
                index,
                status_name,
            ) in enumerate(
                statuses
            ):

                if (
                    index
                    <= current_position
                ):

                    marker = "✅"

                else:

                    marker = "○"

                progress_columns[
                    index
                ].write(
                    f"{marker} "
                    f"{status_name}"
                )


            st.divider()


            # =================================================
            # REPORT DETAILS
            # =================================================

            image_col, details_col = (
                st.columns(
                    [1, 1.5]
                )
            )

            with image_col:

                st.subheader(
                    "Road Damage"
                )

                image_to_show = (
                    report.get(
                        "annotated_image_path"
                    )
                    or
                    report.get(
                        "image_path"
                    )
                )

                if (
                    image_to_show
                    and
                    Path(
                        image_to_show
                    ).exists()
                ):

                    st.image(
                        image_to_show,
                        use_container_width=True,
                    )


            with details_col:

                st.subheader(
                    "Report Information"
                )

                st.write(
                    f"**Submitted:** "
                    f"{report.get('created_at', '')}"
                )

                st.write(
                    f"**Area / City:** "
                    f"{report.get('area', '')}"
                )

                st.write(
                    f"**Street / Road:** "
                    f"{report.get('street', '')}"
                )

                if report.get(
                    "landmark"
                ):

                    st.write(
                        f"**Nearest Landmark:** "
                        f"{report['landmark']}"
                    )

                st.write(
                    f"**AI Detection:** "
                    f"{report.get('damage_summary', '')}"
                )

                st.write(
                    f"**Maintenance Priority:** "
                    f"{priority}"
                )

                maps_url = report.get(
                    "google_maps_url",
                    ""
                )

                if valid_google_maps_url(
                    maps_url
                ):

                    st.link_button(
                        "📍 Open Location in Google Maps",
                        maps_url,
                    )


            government_notes = (
                report.get(
                    "gov_notes",
                    ""
                )
                or ""
            )

            if government_notes:

                st.subheader(
                    "Government Update"
                )

                st.info(
                    government_notes
                )


# ============================================================
# GOVERNMENT PORTAL
# ============================================================

elif page == "Government Portal":

    if not st.session_state[
        "gov_logged_in"
    ]:

        government_login()

        st.stop()


    # ========================================================
    # HEADER
    # ========================================================

    header_left, header_right = (
        st.columns(
            [7, 1]
        )
    )

    with header_left:

        st.markdown(
            '<div class="main-title">'
            'Government Road Maintenance Dashboard'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="subtitle">'
            'AI-assisted overview of citizen road reports, '
            'inspection priorities, and maintenance progress.'
            '</div>',
            unsafe_allow_html=True,
        )


    with header_right:

        if st.button(
            "Log Out",
            use_container_width=True,
        ):

            st.session_state.gov_logged_in = False

            st.rerun()


    # ========================================================
    # KPIs
    # ========================================================

    stats = get_stats()

    st.subheader(
        "System Overview"
    )

    (
        kpi1,
        kpi2,
        kpi3,
        kpi4,
        kpi5,
        kpi6,
    ) = st.columns(6)

    kpi1.metric(
        "Total Reports",
        stats.get(
            "total",
            0
        ),
    )

    kpi2.metric(
        "High Priority",
        stats.get(
            "high",
            0
        ),
    )

    kpi3.metric(
        "Under Review",
        stats.get(
            "under_review",
            0
        ),
    )

    kpi4.metric(
        "Scheduled",
        stats.get(
            "scheduled",
            0
        ),
    )

    kpi5.metric(
        "Resolved",
        stats.get(
            "resolved",
            0
        ),
    )

    if stats.get(
        "total",
        0
    ) > 0:

        resolved_rate = (
            stats.get(
                "resolved",
                0
            )
            / stats[
                "total"
            ]
            * 100
        )

    else:

        resolved_rate = 0

    kpi6.metric(
        "Resolution Rate",
        f"{resolved_rate:.0f}%",
    )


    st.divider()


    # ========================================================
    # ANALYTICS
    # ========================================================

    st.subheader(
        "Road Damage Analytics"
    )

    analytics_col1, analytics_col2 = (
        st.columns(2)
    )


    # --------------------------------------------------------
    # PRIORITY DISTRIBUTION
    # --------------------------------------------------------

    with analytics_col1:

        with st.container(
            border=True
        ):

            st.markdown(
                "### Priority Distribution"
            )

            priority_data = pd.DataFrame(
                {
                    "Priority": [
                        "High",
                        "Medium",
                        "Low",
                        "No Damage",
                    ],

                    "Reports": [
                        stats.get(
                            "high",
                            0
                        ),

                        stats.get(
                            "medium",
                            0
                        ),

                        stats.get(
                            "low",
                            0
                        ),

                        stats.get(
                            "no_damage",
                            0
                        ),
                    ],
                }
            )

            priority_data = (
                priority_data
                .set_index(
                    "Priority"
                )
            )

            st.bar_chart(
                priority_data
            )


    # --------------------------------------------------------
    # STATUS DISTRIBUTION
    # --------------------------------------------------------

    with analytics_col2:

        with st.container(
            border=True
        ):

            st.markdown(
                "### Maintenance Status"
            )

            status_data = pd.DataFrame(
                {
                    "Status": [
                        "New",
                        "Under Review",
                        "Scheduled",
                        "Resolved",
                    ],

                    "Reports": [
                        stats.get(
                            "new",
                            0
                        ),

                        stats.get(
                            "under_review",
                            0
                        ),

                        stats.get(
                            "scheduled",
                            0
                        ),

                        stats.get(
                            "resolved",
                            0
                        ),
                    ],
                }
            )

            status_data = (
                status_data
                .set_index(
                    "Status"
                )
            )

            st.bar_chart(
                status_data
            )


    # ========================================================
    # TOP AREAS
    # ========================================================

    area_stats = get_area_stats()

    if area_stats:

        st.subheader(
            "Most Reported Areas"
        )

        area_df = pd.DataFrame(
            area_stats
        )

        area_df = area_df.rename(
            columns={
                "area":
                    "Area",

                "report_count":
                    "Reports",
            }
        )

        area_df = (
            area_df
            .head(10)
            .set_index(
                "Area"
            )
        )

        st.bar_chart(
            area_df
        )


    st.divider()


    # ========================================================
    # FILTERS
    # ========================================================

    st.subheader(
        "Report Management"
    )

    filter_col1, filter_col2 = (
        st.columns(2)
    )

    with filter_col1:

        severity_filter = st.selectbox(
            "Filter by Priority",
            [
                "All",
                "High",
                "Medium",
                "Low",
                "No Damage",
            ],
        )

    with filter_col2:

        status_filter = st.selectbox(
            "Filter by Status",
            [
                "All",
                "New",
                "Under Review",
                "Scheduled",
                "Resolved",
            ],
        )


    reports = get_reports(
        severity=severity_filter,
        status=status_filter,
    )


    queue_header, queue_count = (
        st.columns(
            [3, 1]
        )
    )

    with queue_header:

        st.subheader(
            "Road Damage Priority Queue"
        )

    with queue_count:

        st.metric(
            "Visible Reports",
            len(
                reports
            ),
        )


    if not reports:

        st.info(
            "No reports match the selected filters."
        )


    # ========================================================
    # REPORT LIST
    # ========================================================

    for report in reports:

        priority = report.get(
            "severity",
            "Low"
        )

        status = report.get(
            "status",
            "New"
        )

        icon = {

            "High":
                "🔴",

            "Medium":
                "🟠",

            "Low":
                "🟢",

            "No Damage":
                "⚪",

        }.get(
            priority,
            "⚪",
        )

        title = (
            f"{icon} "
            f"Report #{report['id']} | "
            f"{report.get('area', '')} | "
            f"{priority} Priority | "
            f"{status}"
        )


        with st.expander(
            title
        ):

            image_col, details_col = (
                st.columns(
                    [1, 1.5]
                )
            )


            # ------------------------------------------------
            # IMAGE
            # ------------------------------------------------

            with image_col:

                st.markdown(
                    "### AI Road Image"
                )

                image_to_show = (
                    report.get(
                        "annotated_image_path"
                    )
                    or
                    report.get(
                        "image_path"
                    )
                )

                if (
                    image_to_show
                    and
                    Path(
                        image_to_show
                    ).exists()
                ):

                    st.image(
                        image_to_show,
                        use_container_width=True,
                    )


            # ------------------------------------------------
            # REPORT DETAILS
            # ------------------------------------------------

            with details_col:

                st.markdown(
                    "### Report Details"
                )

                details1, details2 = (
                    st.columns(2)
                )


                with details1:

                    st.write(
                        f"**Report ID:** "
                        f"#{report['id']}"
                    )

                    st.write(
                        f"**Submitted:** "
                        f"{report.get('created_at', '')}"
                    )

                    st.write(
                        f"**Area / City:** "
                        f"{report.get('area', '')}"
                    )

                    st.write(
                        f"**Street / Road:** "
                        f"{report.get('street', '')}"
                    )


                with details2:

                    st.write(
                        f"**AI Result:** "
                        f"{report.get('damage_summary', '')}"
                    )

                    st.write(
                        f"**Priority:** "
                        f"{priority}"
                    )

                    st.write(
                        f"**Priority Score:** "
                        f"{report.get('severity_score', 0):.2f}"
                    )

                    st.write(
                        f"**Road Condition Score:** "
                        f"{report.get('road_condition_score', 100)}/100"
                    )


                if report.get(
                    "landmark"
                ):

                    st.write(
                        f"**Nearest Landmark:** "
                        f"{report['landmark']}"
                    )


                if report.get(
                    "description"
                ):

                    st.write(
                        f"**Citizen Description:** "
                        f"{report['description']}"
                    )


                maps_url = report.get(
                    "google_maps_url",
                    ""
                )

                if valid_google_maps_url(
                    maps_url
                ):

                    st.link_button(
                        "📍 Open Location in Google Maps",
                        maps_url,
                    )


            # =================================================
            # AI BREAKDOWN
            # =================================================

            st.divider()

            st.markdown(
                "### AI Detection Breakdown"
            )

            detections = safe_detections(
                report
            )

            if detections:

                for (
                    index,
                    detection,
                ) in enumerate(
                    detections,
                    start=1,
                ):

                    d1, d2, d3 = (
                        st.columns(
                            [2, 1, 1]
                        )
                    )

                    d1.write(
                        f"**{index}. "
                        f"{detection.get('class_name', '')}**"
                    )

                    d2.metric(
                        "Confidence",
                        (
                            f"{detection.get('confidence', 0) * 100:.1f}%"
                        ),
                    )

                    d3.metric(
                        "Detected Area",
                        (
                            f"{detection.get('area_ratio', 0) * 100:.1f}%"
                        ),
                    )

            else:

                st.caption(
                    "No individual detection records."
                )


            # =================================================
            # GOVERNMENT ACTION
            # =================================================

            st.divider()

            st.markdown(
                "### Maintenance Action"
            )

            statuses = [
                "New",
                "Under Review",
                "Scheduled",
                "Resolved",
            ]

            current_status = report.get(
                "status",
                "New"
            )

            if current_status in statuses:

                current_index = statuses.index(
                    current_status
                )

            else:

                current_index = 0


            action_col1, action_col2 = (
                st.columns(2)
            )


            with action_col1:

                new_status = st.selectbox(
                    "Report Status",
                    statuses,
                    index=current_index,
                    key=(
                        f"status_"
                        f"{report['id']}"
                    ),
                )


            with action_col2:

                st.write(
                    "**Current Priority**"
                )

                st.markdown(
                    priority_badge(
                        priority
                    ),
                    unsafe_allow_html=True,
                )


            government_notes = st.text_area(
                "Government Notes",
                value=(
                    report.get(
                        "gov_notes",
                        ""
                    )
                    or ""
                ),
                placeholder=(
                    "Example: Inspection team assigned. "
                    "Maintenance planned for next week."
                ),
                key=(
                    f"notes_"
                    f"{report['id']}"
                ),
            )


            if st.button(
                "Save Government Update",
                type="primary",
                key=(
                    f"save_"
                    f"{report['id']}"
                ),
            ):

                update_report(
                    report[
                        "id"
                    ],
                    new_status,
                    government_notes,
                )

                st.success(
                    "Report updated successfully."
                )

                st.rerun()


