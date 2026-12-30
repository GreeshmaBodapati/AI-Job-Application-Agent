
import streamlit as st

from config import load_config
from services.search import run_search

st.set_page_config(
    page_title="AI Job Application Agent",
    page_icon="💼",
    layout="wide"
)

st.title("💼 AI Job Application Agent")
st.caption("Your smart assistant for discovering and managing job opportunities.")

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose a section",
    [
        "Dashboard",
        "Job Search",
        "Resume Upload",
        "Job Matching",
        "Cover Letter Generator",
        "Application Tracking"
    ]
)

if "jobs" not in st.session_state:
    st.session_state.jobs = []

if "search_completed" not in st.session_state:
    st.session_state.search_completed = False


# ---------------- DASHBOARD ----------------

if page == "Dashboard":
    st.header("Welcome to Your Dashboard 👋")

    col1, col2, col3 = st.columns(3)

    col1.metric("Jobs Found", len(st.session_state.jobs))
    col2.metric("Applications", 0)
    col3.metric("Shortlisted Jobs", 0)

    st.info("Visit Job Search to discover opportunities.")


# ---------------- JOB SEARCH ----------------

elif page == "Job Search":
    st.header("🔍 Find Your Next Opportunity")

    config = load_config()

    default_roles = list(config.target_roles)

    selected_roles = st.multiselect(
        "Select job roles",
        options=default_roles,
        default=default_roles
    )

    location = st.text_input(
        "Job location",
        value="India"
    )

    work_mode = st.selectbox(
        "Work arrangement",
        ["All", "Remote", "Hybrid", "Office"]
    )

    job_type = st.selectbox(
        "Employment type",
        ["All", "Internship", "Full-time"]
    )

    if st.button("Search Jobs", type="primary"):
        if not selected_roles:
            st.warning("Please select at least one job role.")
        else:
            # Use the chosen location for this search.
            from dataclasses import replace

            search_config = replace(
                config,
                target_locations=(location,) if location.strip() else ("India", "Remote")
            )

            with st.spinner("Searching job providers. Please wait..."):
                try:
                    result = run_search(selected_roles, search_config)

                    st.session_state.jobs = result["jobs"]
                    st.session_state.search_completed = True
                    st.session_state.skipped_sources = result["skipped_sources"]
                    st.session_state.search_errors = result["errors"]

                except Exception as exc:
                    st.error(f"Search failed: {exc}")

    if st.session_state.search_completed:
        jobs = st.session_state.jobs

        st.success(f"Found {len(jobs)} jobs.")

        filtered_jobs = []

        for job in jobs:
            if work_mode != "All" and job.work_mode.lower() != work_mode.lower():
                continue

            if job_type != "All" and job.job_type.lower() != job_type.lower():
                continue

            filtered_jobs.append(job)

        st.write(f"Showing {len(filtered_jobs)} matching jobs.")

        for index, job in enumerate(filtered_jobs):
            with st.container(border=True):
                st.subheader(job.title or "Job title unavailable")

                st.write(f"**Company:** {job.company or 'Not specified'}")
                st.write(f"**Location:** {job.location or 'Not specified'}")

                col1, col2, col3 = st.columns(3)

                col1.write(f"**Work mode:** {job.work_mode.title()}")
                col2.write(f"**Type:** {job.job_type.title()}")
                col3.write(f"**Level:** {job.level.title()}")

                st.caption(f"Source: {job.source_api}")

                if job.description:
                    with st.expander("View job description"):
                        st.write(job.description[:3000])

                if job.job_url.startswith(("https://", "http://")):
                    st.link_button(
                        "View / Apply on Official Website",
                        job.job_url
                    )
                else:
                    st.warning("Application link unavailable.")

        if st.session_state.skipped_sources:
            with st.expander("Sources skipped"):
                for source in st.session_state.skipped_sources:
                    st.write(
                        f"{source['source']}: {source['reason']}"
                    )

        if st.session_state.search_errors:
            with st.expander("Provider errors"):
                for error in st.session_state.search_errors:
                    st.write(
                        f"{error['source']}: {error['error']}"
                    )


# ---------------- RESUME UPLOAD ----------------

elif page == "Resume Upload":
    st.header("📄 Upload Your Resume")

    resume = st.file_uploader(
        "Choose your resume",
        type=["pdf", "docx"]
    )

    if resume:
        st.success(f"Resume uploaded: {resume.name}")
        st.info("Resume analysis will be connected in the next stage.")


# ---------------- JOB MATCHING ----------------

elif page == "Job Matching":
    st.header("🎯 Job Matching")

    if st.session_state.jobs:
        st.write(
            f"You have {len(st.session_state.jobs)} jobs available "
            "for matching."
        )
        st.info("Resume-based matching scores will be added next.")
    else:
        st.warning("Search for jobs first.")


# ---------------- COVER LETTER ----------------

elif page == "Cover Letter Generator":
    st.header("✉️ AI Cover Letter Generator")

    job_role = st.text_input("Job role")
    company = st.text_input("Company name")

    if st.button("Generate Cover Letter"):
        st.info("AI cover letter generation will be connected next.")


# ---------------- APPLICATION TRACKING ----------------

elif page == "Application Tracking":
    st.header("📋 Application Tracking")

    st.info(
        "Application tracking and status management "
        "will be connected in the next stage."
    )
