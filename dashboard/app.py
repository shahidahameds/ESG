
import sys
import json
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st

# ============================================================
# PROJECT CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.workflow import run_esg_workflow

from questionnaire.questionnaire_engine import (
    load_questionnaire,
    retrieve_question_evidence,
)

APP_TITLE = "ESG Sustainability Intelligence Platform"

UPLOAD_DIR = ROOT / "data" / "uploads"
QUESTIONNAIRE_DIR = ROOT / "data" / "questionnaires"
REPORT_DIR = ROOT / "data" / "reports"
DEMO_FILE = ROOT / "data" / "demo" / "tcs_esg_demo.json"

SAMPLE_QUESTIONNAIRE = (
    QUESTIONNAIRE_DIR / "sample_esg_questionnaire.xlsx"
)

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# SESSION STATE
# ============================================================

DEFAULT_STATE = {
    "esg_result": None,
    "questionnaire_results": [],
    "approved_questions": set(),
    "workflow_running": False,
    "last_run_time": None,
    "uploaded_document_names": [],
    "demo_data": None,
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Load demo data automatically when the app starts.
if st.session_state.demo_data is None and DEMO_FILE.exists():
    try:
        with open(DEMO_FILE, "r", encoding="utf-8") as file:
            st.session_state.demo_data = json.load(file)
    except (json.JSONDecodeError, OSError) as error:
        st.error(f"Could not load demo data: {error}")

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_value(value, default="Not available"):
    if value is None or value == "":
        return default
    return value


def format_number(value):
    try:
        return f"{float(value):,.1f}"
    except (TypeError, ValueError):
        return "Not available"


def get_metric_record(question):
    return question.get("answer_record") or {}


def get_approved_count():
    return len(st.session_state.approved_questions)


def is_live_analysis_available():
    return st.session_state.esg_result is not None


def get_active_metrics():
    """
    Prefer live analysis results when available.
    Otherwise use the previously validated demo dataset.
    """
    if is_live_analysis_available():
        return None

    demo = st.session_state.demo_data or {}
    return demo.get("metrics", [])


def get_demo_metric(scope_number):
    metrics = get_active_metrics() or []

    for metric in metrics:
        if metric.get("metric", "").lower() == (
            f"scope {scope_number} emissions"
        ):
            return metric

    return None


def get_scope_metrics(questionnaire_results):
    metrics = {1: None, 2: None, 3: None}

    for question in questionnaire_results:
        record = get_metric_record(question)
        metric_name = str(record.get("metric", "")).lower()

        for scope in (1, 2, 3):
            if (
                f"scope {scope}" in metric_name
                and record.get("value") is not None
            ):
                metrics[scope] = record

    return metrics


def get_questionnaire_dataframe(results):
    rows = []

    for question in results:
        record = get_metric_record(question)

        question_id = question.get("question_id")

        rows.append({
            "Question ID": question_id,
            "Category": question.get("category"),
            "Question": question.get("question"),
            "Answer": question.get("answer"),
            "Metric": record.get("metric"),
            "Value": record.get("value"),
            "Unit": record.get("unit"),
            "Reporting Period": record.get("reporting_period"),
            "Source": record.get("source_file"),
            "Reference": record.get("source_reference"),
            "Status": (
                "Approved"
                if question_id in st.session_state.approved_questions
                else question.get("review_status", "Pending")
            ),
        })

    return pd.DataFrame(rows)


def save_uploaded_files(uploaded_files):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    paths = []

    for uploaded_file in uploaded_files:
        safe_name = Path(uploaded_file.name).name
        destination = UPLOAD_DIR / safe_name
        destination.write_bytes(uploaded_file.getvalue())
        paths.append(str(destination))

    return paths


def create_questionnaire_results(extracted_items):
    if not SAMPLE_QUESTIONNAIRE.exists():
        return []

    questions = load_questionnaire(str(SAMPLE_QUESTIONNAIRE))

    return retrieve_question_evidence(
        questions=questions,
        extracted_items=extracted_items,
        top_k=5,
    )


def get_agent_status_counts(logs):
    counts = {
        "completed": 0,
        "failed": 0,
        "skipped": 0,
        "other": 0,
    }

    for log in logs:
        status = str(log.get("status", "other")).lower()

        if status in counts:
            counts[status] += 1
        else:
            counts["other"] += 1

    return counts


def download_json(data):
    return json.dumps(
        data,
        indent=4,
        default=str,
        ensure_ascii=False,
    )


def build_demo_report():
    demo = st.session_state.demo_data or {}
    metrics = demo.get("metrics", [])

    lines = [
        "# ESG Sustainability Intelligence Report",
        "",
        f"**Company:** {demo.get('company', 'Not available')}",
        f"**Source report:** {demo.get('report', 'Not available')}",
        f"**Reporting period:** {demo.get('reporting_period', 'Not available')}",
        "",
        "> DEMONSTRATION DATA: Previously validated figures. "
        "All values require human review before formal reporting.",
        "",
        "## ESG Metrics",
        "",
        "| Metric | Value | Unit | Source page |",
        "|---|---:|---|---:|",
    ]

    for metric in metrics:
        lines.append(
            f"| {metric.get('metric')} "
            f"| {metric.get('value')} "
            f"| {metric.get('unit')} "
            f"| {metric.get('source_page')} |"
        )

    lines.extend([
        "",
        "## Review status",
        "",
        "All displayed figures are marked Needs Review. "
        "They are not automatically approved for regulatory disclosure.",
        "",
        "## Data provenance",
        "",
        "Source: TCS Annual Report 2025. "
        "Page references are retained from the previously validated extraction.",
    ])

    return "\n".join(lines)


# ============================================================
# HEADER
# ============================================================

st.title("🌱 ESG Sustainability Intelligence Platform")

st.caption(
    "Autonomous multi-agent ESG reporting, evidence extraction, "
    "hybrid retrieval and compliance intelligence."
)

st.markdown(
    """
    This platform processes sustainability reports, retrieves
    evidence, extracts ESG metrics and generates reports with
    traceable source references.
    """
)

if not is_live_analysis_available() and st.session_state.demo_data:
    st.warning(
        "DEMO MODE — Displaying previously validated TCS Annual Report "
        "2025 figures. These are demonstration values, not a new live "
        "analysis. All figures require human review."
    )

st.divider()

# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.title("ESG Control Center")
    st.caption("Platform navigation and workflow controls")

    st.divider()
    st.subheader("Workflow status")

    if is_live_analysis_available():
        st.success("Live analysis available")
    elif st.session_state.demo_data:
        st.info("Demo data loaded")
    else:
        st.warning("Awaiting data")

    st.metric("Approved answers", get_approved_count())

    st.divider()
    st.subheader("Project information")

    st.write("**Platform:** ESG Intelligence")
    st.write("**Architecture:** Multi-Agent AI")
    st.write("**Retrieval:** Hybrid RAG")
    st.write("**Extraction:** PDF / Excel / Word")
    st.write("**Review:** Human-in-the-loop")
    if st.button("Switch to Demo Mode", use_container_width=True):
        st.session_state.esg_result = None
        st.session_state.questionnaire_results = []
        st.session_state.last_run_time = None
        st.session_state.approved_questions = set()

        try:
            with open(DEMO_FILE, "r", encoding="utf-8") as file:
                st.session_state.demo_data = json.load(file)

            st.rerun()

        except Exception as error:
            st.error(f"Could not load demo data: {error}")

    if st.button("Reload demo dataset", use_container_width=True):
        if DEMO_FILE.exists():
            try:
                with open(DEMO_FILE, "r", encoding="utf-8") as file:
                    st.session_state.demo_data = json.load(file)
                st.success("Demo data reloaded.")
                st.rerun()
            except Exception as error:
                st.error(str(error))
        else:
            st.error("Demo JSON file was not found.")

# ============================================================
# TABS
# ============================================================

tabs = st.tabs([
    "Overview",
    "Document Upload",
    "Questionnaire",
    "Emissions",
    "Agent Monitoring",
    "Evidence Explorer",
    "Reports",
])

# ============================================================
# TAB 1: OVERVIEW
# ============================================================

with tabs[0]:
    st.header("ESG Analysis Overview")

    result = st.session_state.esg_result

    if result:
        extracted_items = result.get("extracted_items", [])
        esg_metrics = result.get("esg_metrics", [])
        verified_metrics = result.get("verified_metrics", [])
        logs = result.get("agent_logs", [])

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Documents processed",
            len(result.get("document_paths", [])),
        )
        col2.metric("Evidence items", len(extracted_items))
        col3.metric("ESG candidates", len(esg_metrics))
        col4.metric("Verified candidates", len(verified_metrics))

        st.caption("Live workflow results")

        scope_metrics = get_scope_metrics(
            st.session_state.questionnaire_results
        )

        c1, c2, c3 = st.columns(3)

        for column, scope in zip([c1, c2, c3], [1, 2, 3]):
            record = scope_metrics.get(scope)

            with column:
                if record:
                    st.metric(
                        f"Scope {scope} emissions",
                        f"{format_number(record.get('value'))} "
                        f"{record.get('unit', '')}",
                    )
                    st.caption(
                        f"Source: {record.get('source_reference', 'Unknown')}"
                    )
                else:
                    st.metric(f"Scope {scope} emissions", "Not extracted")

        counts = get_agent_status_counts(logs)

        st.subheader("Workflow summary")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Completed agents", counts["completed"])
        c2.metric("Failed agents", counts["failed"])
        c3.metric("Skipped agents", counts["skipped"])
        c4.metric("Other statuses", counts["other"])

        st.caption(
            f"Last workflow execution: "
            f"{safe_value(st.session_state.last_run_time)}"
        )

    elif st.session_state.demo_data:
        demo = st.session_state.demo_data
        metrics = demo.get("metrics", [])

        st.subheader("Company information")

        c1, c2, c3 = st.columns(3)
        c1.metric("Company", demo.get("company", "N/A"))
        c2.metric("Reporting period", demo.get("reporting_period", "N/A"))
        c3.metric("Available ESG metrics", len(metrics))

        st.caption(
            f"Source report: {demo.get('report', 'Not available')}"
        )

        st.divider()
        st.subheader("Key ESG indicators")

        scope_columns = st.columns(3)

        for column, scope in zip(scope_columns, [1, 2, 3]):
            metric = get_demo_metric(scope)

            with column:
                if metric:
                    st.metric(
                        f"Scope {scope} emissions",
                        f"{format_number(metric['value'])} "
                        f"{metric['unit']}",
                    )
                    st.caption(
                        f"Source: Page {metric.get('source_page')}"
                    )

        st.divider()
        st.subheader("Environmental performance indicators")

        other_metrics = [
            metric for metric in metrics
            if "scope" not in metric.get("metric", "").lower()
        ]

        columns = st.columns(len(other_metrics)) if other_metrics else []

        for column, metric in zip(columns, other_metrics):
            with column:
                st.metric(
                    metric["metric"],
                    f"{format_number(metric['value'])} {metric['unit']}",
                )
                st.caption(
                    f"Source: Page {metric.get('source_page')}"
                )

        st.divider()

        st.subheader("Data review status")
        st.warning(
            f"Status: {demo.get('review_status', 'Needs Review')}. "
            "Human verification is required before formal reporting."
        )

        st.caption(
            "These are previously validated demonstration figures. "
            "No live extraction was performed to populate this view."
        )

    else:
        st.info(
            "No ESG data is loaded. Upload a sustainability report "
            "or configure a demo dataset."
        )

# ============================================================
# TAB 2: DOCUMENT UPLOAD
# ============================================================

with tabs[1]:
    st.header("Document Intelligence")

    st.write(
        "Upload annual reports, sustainability disclosures "
        "and supporting ESG documents."
    )

    uploaded_files = st.file_uploader(
        "Choose documents",
        type=["pdf", "xlsx", "xlsm", "docx"],
        accept_multiple_files=True,
        key="document_uploader",
    )

    if uploaded_files:
        st.success(f"{len(uploaded_files)} document(s) selected.")

        for uploaded_file in uploaded_files:
            st.write(
                f"📄 {uploaded_file.name} "
                f"({uploaded_file.size / 1024:.1f} KB)"
            )

    st.divider()

    run_button = st.button(
        "🚀 Run ESG Analysis",
        type="primary",
        use_container_width=True,
        disabled=not uploaded_files,
    )

    if run_button:
        try:
            st.session_state.workflow_running = True

            document_paths = save_uploaded_files(uploaded_files)

            progress = st.progress(0)
            status_area = st.empty()

            status_area.info("Starting the multi-agent ESG workflow...")
            progress.progress(15)

            with st.spinner(
                "Executing ESG agents and extracting evidence..."
            ):
                result = run_esg_workflow(document_paths)

            progress.progress(75)
            st.session_state.esg_result = result

            st.session_state.uploaded_document_names = [
                Path(path).name for path in document_paths
            ]

            status_area.info("Generating questionnaire answers...")

            try:
                questionnaire_results = create_questionnaire_results(
                    result.get("extracted_items", [])
                )

                st.session_state.questionnaire_results = (
                    questionnaire_results
                )

            except Exception as questionnaire_error:
                st.session_state.questionnaire_results = []
                st.warning(
                    "Workflow completed, but questionnaire processing "
                    f"failed: {questionnaire_error}"
                )

            progress.progress(100)

            st.session_state.last_run_time = (
                datetime.now().strftime("%d-%m-%Y %H:%M:%S")
            )

            st.session_state.workflow_running = False
            status_area.success("ESG analysis completed successfully!")

            st.rerun()

        except Exception as error:
            st.session_state.workflow_running = False
            st.error(f"Workflow execution failed: {error}")
            st.exception(error)

# ============================================================
# TAB 3: QUESTIONNAIRE
# ============================================================

with tabs[2]:
    st.header("ESG Questionnaire Auto-Fill")

    st.caption(
        "Answers are extracted from uploaded reports using "
        "hybrid retrieval and deterministic extraction rules."
    )

    results = st.session_state.questionnaire_results

    if not results:
        st.info(
            "No questionnaire answers are currently loaded. "
            "Run the live ESG workflow to populate this tab. "
            "The TCS demo dataset contains six ESG indicators, "
            "not questionnaire-level answers."
        )

    else:
        total_questions = len(results)

        answered_questions = sum(
            1 for question in results if question.get("answer_record")
        )

        approved_questions = sum(
            1 for question in results
            if question.get("question_id")
            in st.session_state.approved_questions
        )

        col1, col2, col3 = st.columns(3)
        col1.metric("Total questions", total_questions)
        col2.metric("Answers extracted", answered_questions)
        col3.metric("Approved answers", approved_questions)

        st.divider()

        st.dataframe(
            get_questionnaire_dataframe(results),
            use_container_width=True,
            hide_index=True,
        )

        st.divider()
        st.subheader("Question-level review")

        for index, question in enumerate(results):
            question_id = question.get(
                "question_id", f"Q{index + 1}"
            )

            approved = (
                question_id in st.session_state.approved_questions
            )

            with st.expander(
                f"{question_id} — {question.get('question', '')}"
            ):
                record = get_metric_record(question)

                st.write("**Category:**", question.get("category"))
                st.write(
                    "**Extracted answer:**",
                    safe_value(question.get("answer"), "No answer found"),
                )

                if record:
                    for label, key in [
                        ("Metric", "metric"),
                        ("Value", "value"),
                        ("Unit", "unit"),
                        ("Reporting period", "reporting_period"),
                        ("Boundary", "boundary"),
                        ("Extraction method", "extraction_method"),
                        ("Source file", "source_file"),
                        ("Source reference", "source_reference"),
                    ]:
                        st.write(f"**{label}:**", safe_value(record.get(key)))

                    st.warning(
                        "This machine-extracted answer requires "
                        "human verification."
                    )
                else:
                    st.info("No deterministic answer was extracted.")

                st.write(
                    "**Review status:**",
                    "Approved" if approved
                    else question.get("review_status", "Pending"),
                )

                if not approved:
                    if st.button(
                        "Approve answer",
                        key=f"approve_{question_id}",
                        disabled=not bool(record),
                    ):
                        st.session_state.approved_questions.add(question_id)
                        st.rerun()
                else:
                    if st.button(
                        "Revoke approval",
                        key=f"revoke_{question_id}",
                    ):
                        st.session_state.approved_questions.discard(
                            question_id
                        )
                        st.rerun()

                evidence_items = question.get("evidence", [])

                if evidence_items:
                    st.markdown("**Retrieved evidence**")

                    for evidence_index, evidence in enumerate(
                        evidence_items[:5]
                    ):
                        with st.container(border=True):
                            st.caption(f"Evidence {evidence_index + 1}")
                            st.write(evidence.get("text", ""))
                            st.caption(
                                f"Source: {evidence.get('source_file', 'Unknown')} "
                                f"| Reference: "
                                f"{evidence.get('source_reference', 'Unknown')}"
                            )

# ============================================================
# TAB 4: EMISSIONS
# ============================================================

with tabs[3]:
    st.header("Greenhouse Gas Emissions")

    if is_live_analysis_available():
        scope_metrics = get_scope_metrics(
            st.session_state.questionnaire_results
        )

        st.caption("Live workflow results. Missing values are not estimated.")

        c1, c2, c3 = st.columns(3)

        for column, scope in zip([c1, c2, c3], [1, 2, 3]):
            record = scope_metrics.get(scope)

            with column:
                st.subheader(f"Scope {scope}")

                if record:
                    st.metric(
                        "Emissions",
                        f"{format_number(record['value'])} "
                        f"{record.get('unit', '')}",
                    )
                    st.caption(
                        f"Source: {record.get('source_reference')}"
                    )
                else:
                    st.info("No supported value extracted.")

        available_records = [
            record for record in scope_metrics.values() if record
        ]

        chart_data = pd.DataFrame([
            {
                "Scope": record["metric"],
                "Emissions (tCO2e)": float(record["value"]),
            }
            for record in available_records
            if str(record.get("unit", "")).lower() == "tco2e"
        ])

        if not chart_data.empty:
            st.subheader("Emissions breakdown")
            st.bar_chart(chart_data.set_index("Scope"))

    elif st.session_state.demo_data:
        metrics = st.session_state.demo_data.get("metrics", [])

        st.warning(
            "DEMO DATA — Previously validated TCS figures. "
            "These values have not been recalculated in this session."
        )

        scope_metrics = [
            metric for metric in metrics
            if "scope" in metric.get("metric", "").lower()
        ]

        columns = st.columns(3)

        for column, metric in zip(columns, scope_metrics):
            with column:
                st.subheader(metric["metric"])
                st.metric(
                    "Emissions",
                    f"{format_number(metric['value'])} {metric['unit']}",
                )
                st.caption(
                    f"TCS Annual Report 2025 | Page "
                    f"{metric.get('source_page')}"
                )

        if scope_metrics:
            chart_data = pd.DataFrame([
                {
                    "Scope": metric["metric"],
                    "Emissions (tCO2e)": float(metric["value"]),
                }
                for metric in scope_metrics
            ])

            st.divider()
            st.subheader("Emissions breakdown")
            st.bar_chart(chart_data.set_index("Scope"))

        st.divider()
        st.subheader("Other environmental indicators")

        other_metrics = [
            metric for metric in metrics
            if "scope" not in metric.get("metric", "").lower()
        ]

        for metric in other_metrics:
            with st.expander(metric["metric"]):
                st.metric(
                    "Reported value",
                    f"{format_number(metric['value'])} {metric['unit']}",
                )
                st.write(
                    f"Source: TCS Annual Report 2025, "
                    f"page {metric.get('source_page')}"
                )

        st.caption(
            "All demonstration values are marked Needs Review. "
            "They must be verified before external disclosure."
        )

    else:
        st.info("No emissions data available.")

# ============================================================
# TAB 5: AGENT MONITORING
# ============================================================

with tabs[4]:
    st.header("Multi-Agent Execution Monitoring")

    result = st.session_state.esg_result

    if result:
        logs = result.get("agent_logs", [])

        if logs:
            counts = get_agent_status_counts(logs)

            c1, c2, c3 = st.columns(3)
            c1.metric("Completed", counts["completed"])
            c2.metric("Failed", counts["failed"])
            c3.metric("Skipped", counts["skipped"])

            st.divider()
            st.subheader("Agent execution timeline")

            for index, log in enumerate(logs):
                agent = log.get("agent", f"Agent {index + 1}")
                status = str(log.get("status", "unknown")).upper()

                with st.expander(f"{index + 1}. {agent} — {status}"):
                    st.write("**Execution details:**")
                    st.write(log.get("details", "No details available."))
                    st.caption(
                        f"Timestamp: {log.get('timestamp', 'Unknown')}"
                    )
        else:
            st.warning("No agent execution logs were returned.")

    elif st.session_state.demo_data:
        st.info(
            "The current dashboard is using previously validated demo "
            "metrics. No new agent execution logs were generated for "
            "this demo session."
        )

        st.subheader("Platform agent architecture")

        agents = [
            "Orchestrator Agent",
            "Planning Agent",
            "Research Agent",
            "Web Search Agent",
            "Web Scraping Agent",
            "Document Extraction Agent",
            "ESG Mapping Agent",
            "RAG Retrieval Agent",
            "Calculation Agent",
            "Compliance Agent",
            "Verification Agent",
            "Report Generation Agent",
        ]

        for index, agent in enumerate(agents, start=1):
            st.write(f"{index}. {agent}")

        st.caption(
            "This list describes the platform's agent architecture; "
            "it is not a record of agents executed during this demo."
        )

    else:
        st.info("Execute the ESG workflow to view agent logs.")

# ============================================================
# TAB 6: EVIDENCE EXPLORER
# ============================================================

with tabs[5]:
    st.header("ESG Evidence Explorer")

    result = st.session_state.esg_result

    if result:
        extracted_items = result.get("extracted_items", [])

        st.metric("Available evidence records", len(extracted_items))

        search_term = st.text_input(
            "Search extracted evidence",
            placeholder="Example: renewable energy, water, Scope 3...",
        )

        filtered_items = [
            item for item in extracted_items
            if not search_term
            or search_term.lower() in str(item.get("text", "")).lower()
        ]

        st.caption(
            f"Showing {len(filtered_items)} evidence record(s)."
        )

        for index, item in enumerate(filtered_items[:100]):
            with st.expander(
                f"Evidence {index + 1} — "
                f"{item.get('reference', item.get('page', 'Unknown'))}"
            ):
                st.write(item.get("text", ""))
                st.caption(
                    f"Source: {item.get('source_file', 'Unknown')}"
                )
                st.caption(
                    f"Reference: "
                    f"{item.get('reference', item.get('page', 'Unknown'))}"
                )

    elif st.session_state.demo_data:
        metrics = st.session_state.demo_data.get("metrics", [])

        st.caption(
            "Demo evidence index generated from the previously validated "
            "metric records. This is not the complete extracted source text."
        )

        search_term = st.text_input(
            "Search demo metrics",
            placeholder="Example: Scope 3, energy, water...",
        )

        filtered_metrics = [
            metric for metric in metrics
            if not search_term
            or search_term.lower() in metric.get("metric", "").lower()
        ]

        st.metric("Available demo evidence records", len(metrics))

        for metric in filtered_metrics:
            with st.expander(metric["metric"]):
                st.metric(
                    "Reported value",
                    f"{format_number(metric['value'])} {metric['unit']}",
                )
                st.write(
                    f"Source report: "
                    f"{st.session_state.demo_data.get('report')}"
                )
                st.write(
                    f"Source page: {metric.get('source_page')}"
                )
                st.write(
                    f"Review status: "
                    f"{st.session_state.demo_data.get('review_status')}"
                )

    else:
        st.info("Run the workflow to explore extracted evidence.")

# ============================================================
# TAB 7: REPORTS
# ============================================================

with tabs[6]:
    st.header("ESG Report Generation")

    result = st.session_state.esg_result

    if result:
        report = result.get("report", "")

        if report:
            st.markdown(report)

            st.download_button(
                label="Download ESG Report",
                data=report,
                file_name="ESG_Sustainability_Report.md",
                mime="text/markdown",
                use_container_width=True,
            )
        else:
            st.warning("The workflow did not return a report.")

        st.divider()
        st.subheader("Download workflow data")

        col1, col2 = st.columns(2)

        with col1:
            st.download_button(
                "Download agent logs",
                data=download_json(result.get("agent_logs", [])),
                file_name="agent_execution_logs.json",
                mime="application/json",
                use_container_width=True,
            )

        with col2:
            st.download_button(
                "Download questionnaire results",
                data=download_json(
                    st.session_state.questionnaire_results
                ),
                file_name="esg_questionnaire_results.json",
                mime="application/json",
                use_container_width=True,
            )

        st.divider()
        st.subheader("Extraction errors")

        errors = result.get("extraction_errors", [])

        if errors:
            st.error(f"{len(errors)} extraction error(s) found.")
            st.json(errors)
        else:
            st.success(
                "No document extraction errors were returned."
            )

    elif st.session_state.demo_data:
        report = build_demo_report()

        st.warning(
            "This is a demonstration report based on previously "
            "validated data. It is not a newly generated live report."
        )

        st.markdown(report)

        st.download_button(
            label="Download TCS Demo ESG Report",
            data=report,
            file_name="TCS_ESG_Demo_Report.md",
            mime="text/markdown",
            use_container_width=True,
        )

        st.download_button(
            label="Download Demo Metrics JSON",
            data=download_json(st.session_state.demo_data),
            file_name="TCS_ESG_Demo_Metrics.json",
            mime="application/json",
            use_container_width=True,
        )

    else:
        st.info(
            "Run the ESG workflow or load the demo dataset "
            "to generate a report."
        )

# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "ESG Sustainability Intelligence Platform | "
    "Multi-Agent AI | Hybrid RAG | Human-in-the-loop Review"
)
