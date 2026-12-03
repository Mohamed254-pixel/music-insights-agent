"""Streamlit analytics application; defaults to the isolated synthetic demo."""

import os
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

from src.agent.cli import answer_with_plan
from src.agent.contracts import AgentError
from src.agent.planner import OpenAIPlanner
from src.agent.tools import AnalyticsTools
from src.web import queries
from src.web.db import DashboardConfigurationError, ROOT, config
from src.web.demo_assistant import SUGGESTIONS, respond as demo_respond


load_dotenv(ROOT / ".env", override=False)
try:
    # Streamlit Community Cloud keeps these values in its server-side secret store.
    # Local environment variables take precedence, and values are never rendered.
    for _name in ("MUSIC_INSIGHTS_MODE", "DEMO_DATABASE_URL", "WEB_DATABASE_URL"):
        if _name not in os.environ and _name in st.secrets:
            os.environ[_name] = str(st.secrets[_name])
except StreamlitSecretNotFoundError:
    pass
st.set_page_config(page_title="Music Insights", page_icon="♫", layout="wide")
st.markdown(
    """<style>
    .stApp { background: #0b0e13; color: #e8edf4; }
    [data-testid="stSidebar"] { background: #10151d; color: #e8edf4; }
    [data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li, label, .stCaption, .stText,
    [data-testid="stMetricLabel"] { color: #d0d8e2; }
    [data-testid="stMetricValue"] { color: #f4f7fb; }
    input, textarea { background: #121923 !important; color: #f4f7fb !important; border-color: #46566b !important; }
    input::placeholder, textarea::placeholder { color: #a8b5c4 !important; opacity: 1; }
    [data-testid="stButton"] button { background: #263243; color: #f4f7fb; border-color: #46566b; }
    [data-testid="stButton"] button:hover { background: #34445a; color: #ffffff; border-color: #71829a; }
    [data-testid="stChatMessage"] { color: #f4f7fb; }
    [data-testid="stChatMessage"] p { color: #f4f7fb !important; }
    header[data-testid="stHeader"] { background: #0b0e13; }
    header[data-testid="stHeader"] button, header[data-testid="stHeader"] [data-testid="stToolbar"] { color: #e8edf4 !important; }
    [data-testid="stAlert"] p, [data-testid="stAlert"] span { color: #233044 !important; }
    .block-container { max-width: 1440px; padding-top: 2rem; }
    h1, h2, h3 { letter-spacing: -0.025em; }
    [data-testid="stMetric"] { background: #121923; border: 1px solid #263243; padding: 1rem; border-radius: 12px; }
    [data-testid="stAlert"] { border-radius: 10px; }
    </style>""",
    unsafe_allow_html=True,
)

PAGES = (
    "Overview", "Listening Analytics", "Track Explorer", "Device Analytics",
    "AI Music Assistant", "Data Pipeline & Quality",
)


def _mode_or_error():
    try:
        return config()[0]
    except DashboardConfigurationError as error:
        st.error(str(error))
        st.stop()


def _metric_cards(values):
    columns = st.columns(2)
    labels = (
        ("Listening hours", f"{values['listening_hours']:,}"),
        ("Listening events", f"{values['listening_events']:,}"),
        ("Unique tracks", f"{values['unique_tracks']:,}"),
        ("Skip rate", f"{values['skip_rate_percent'] or 0}%"),
    )
    for index, (label, value) in enumerate(labels):
        with columns[index % 2]:
            st.metric(label, value)


def _date_filters(summary, prefix):
    minimum = summary["first_date"] or date(2023, 1, 1)
    maximum = summary["last_date"] or date.today()
    selected = st.date_input(
        "Date range (local listening dates)",
        value=(minimum, maximum), min_value=minimum, max_value=maximum,
        key=f"{prefix}_date_range",
    )
    if isinstance(selected, (tuple, list)) and len(selected) == 2:
        return selected[0], selected[1]
    return None, None


def _coverage_notice(summary):
    count = int(summary["listening_events"] or 0)
    dated = int(summary["dated_events"] or 0)
    coverage = (dated * 100 / count) if count else 0
    st.warning(
        f"Date coverage is {coverage:.2f}% ({dated:,} dated, {int(summary['undated_events'] or 0):,} undated events). "
        "Date-filtered and monthly views exclude events without timestamps; their dates are not inferred."
    )


def _safe_query(call, *args, **kwargs):
    try:
        return call(*args, **kwargs)
    except (DashboardConfigurationError, ValueError) as error:
        st.error(str(error))
        return None


def overview():
    st.title("Listening overview")
    st.caption("A read-only summary of the selected analytics dataset.")
    result = _safe_query(queries.summary)
    if result is None:
        return
    mode, summary = result
    if mode == "demo":
        st.info("Synthetic demo data · fictional tracks, events, dates, and device labels.")
    _metric_cards(summary)
    _coverage_notice(summary)
    trend = _safe_query(queries.monthly)
    device_rows = _safe_query(queries.devices)
    track_rows = _safe_query(queries.tracks, order="hours", limit=10)
    if trend is None or device_rows is None or track_rows is None:
        return
    left, right = st.columns(2)
    with left:
        st.subheader("Monthly listening")
        if trend:
            frame = pd.DataFrame(trend)
            st.plotly_chart(px.line(frame, x="listening_month", y="listening_minutes", markers=True,
                                    labels={"listening_month": "Month", "listening_minutes": "Minutes"}),
                            width="stretch")
        else:
            st.info("No dated listening events are available for a monthly chart.")
    with right:
        st.subheader("Listening by device")
        if device_rows:
            st.plotly_chart(px.bar(pd.DataFrame(device_rows), x="device_type", y="listening_hours",
                                   labels={"device_type": "Device", "listening_hours": "Hours"}),
                            width="stretch")
        else:
            st.info("No device analytics are available.")
    st.subheader("Top tracks by listening time")
    st.dataframe(pd.DataFrame(track_rows), hide_index=True, width="stretch")


def listening_analytics():
    st.title("Listening analytics")
    st.caption("Monthly summaries use dated events only. Date boundaries include both selected calendar dates.")
    result = _safe_query(queries.summary)
    if result is None:
        return
    _, summary = result
    _coverage_notice(summary)
    start, end = _date_filters(summary, "analytics")
    devices = _safe_query(queries.devices)
    if devices is None:
        return
    device_options = [None] + [row["device_type"] for row in devices]
    selected_device = st.selectbox("Device", device_options, format_func=lambda value: "All devices" if value is None else value)
    rows = _safe_query(queries.monthly, start, end, selected_device)
    if rows is None:
        return
    if rows:
        frame = pd.DataFrame(rows)
        st.plotly_chart(px.line(frame, x="listening_month", y="listening_minutes", markers=True,
                                labels={"listening_month": "Month", "listening_minutes": "Minutes"}),
                        width="stretch")
        st.dataframe(frame, hide_index=True, width="stretch")
    else:
        st.info("No dated events match this date and device selection.")


def track_explorer():
    st.title("Track explorer")
    result = _safe_query(queries.summary)
    if result is None:
        return
    _, summary = result
    _coverage_notice(summary)
    left, right = st.columns([2, 1])
    with left:
        search = st.text_input("Search track or album", max_chars=100)
    with right:
        order = st.selectbox("Rank by", ["Listening hours", "Event count"])
    start, end = _date_filters(summary, "tracks")
    devices = _safe_query(queries.devices)
    if devices is None:
        return
    device_options = [None] + [row["device_type"] for row in devices]
    device = st.selectbox("Device", device_options, format_func=lambda value: "All devices" if value is None else value)
    rows = _safe_query(
        queries.tracks, search, start, end, device,
        "events" if order == "Event count" else "hours", 100,
    )
    if rows is None:
        return
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else:
        st.info("No tracks match the current filters.")


def device_analytics():
    st.title("Device analytics")
    result = _safe_query(queries.summary)
    if result is None:
        return
    _, summary = result
    _coverage_notice(summary)
    start, end = _date_filters(summary, "devices")
    rows = _safe_query(queries.devices, start, end)
    if rows is None:
        return
    if rows:
        frame = pd.DataFrame(rows)
        st.plotly_chart(px.bar(frame, x="device_type", y="listening_hours",
                               labels={"device_type": "Device", "listening_hours": "Hours"}),
                        width="stretch")
        st.dataframe(frame, hide_index=True, width="stretch")
    else:
        st.info("No device rows match the current date range.")


def assistant(mode):
    st.title("AI music assistant" if mode == "private" else "Offline demo assistant")
    if mode == "demo":
        st.info("Synthetic demo · deterministic responses · no LLM or paid API calls.")
    else:
        st.caption("Private local assistant. The LLM sees the question and approved tool contract, not database results.")
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
        st.session_state.demo_context = None
        st.session_state.agent_context = None
    if st.button("New conversation", key="new_conversation"):
        st.session_state.chat_messages = []
        st.session_state.demo_context = None
        st.session_state.agent_context = None
    if not st.session_state.chat_messages:
        st.caption("Try one of these questions:")
        st.write(" · ".join(SUGGESTIONS))
    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    use_live = False
    if mode == "private":
        has_credentials = bool(os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL"))
        use_live = st.toggle(
            "Enable live OpenAI requests (may incur API usage)",
            value=False, disabled=not has_credentials, key="enable_live_agent",
        )
        if not has_credentials:
            st.caption("Configure OPENAI_API_KEY and OPENAI_MODEL locally to enable the agent.")
    prompt = st.chat_input("Ask one question about listening analytics")
    if not prompt:
        return
    st.session_state.chat_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Checking approved analytics tools…"):
            try:
                if mode == "demo":
                    response, context = demo_respond(prompt, st.session_state.demo_context)
                    st.session_state.demo_context = context
                elif use_live:
                    planner = OpenAIPlanner(os.getenv("OPENAI_API_KEY"), os.getenv("OPENAI_MODEL"))
                    tools = AnalyticsTools(os.getenv("AGENT_DATABASE_URL"))
                    response, context = answer_with_plan(
                        prompt, planner, tools, st.session_state.agent_context
                    )
                    st.session_state.agent_context = context
                else:
                    response = "Live model requests are disabled. Turn them on above to route this question through the approved read-only tools. No API request was made."
                st.write(response)
                st.session_state.chat_messages.append({"role": "assistant", "content": response})
            except (AgentError, DashboardConfigurationError, ValueError) as error:
                st.error(str(error))
                st.session_state.chat_messages.append({"role": "assistant", "content": str(error)})


def pipeline_and_quality(mode):
    st.title("Data pipeline & quality")
    if mode == "demo":
        st.info("Synthetic demonstration data. This page is not a live or monitored ETL pipeline.")
    result = _safe_query(queries.pipeline_runs)
    if result is None:
        return
    current_mode, rows = result
    if current_mode == "demo":
        if not rows:
            st.warning("Demo dataset metadata is not initialized. Run the documented demo database setup.")
            return
        details = rows[0]
        st.metric("Synthetic rows", f"{details['row_count']:,}")
        st.metric("Synthetic date coverage", f"{details['date_coverage_percent']}%")
        st.write({"Fixed random seed": details["seed"], "Dated events": details["dated_events"],
                  "Undated events": details["undated_events"], "Generated at": details["generated_at"]})
        return
    st.caption("Sanitized operational metadata; filenames, hashes, and listening-level rows are not exposed.")
    if not rows:
        st.info("No ETL runs are recorded yet.")
        return
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    latest = rows[0]
    summary = latest["quality_summary"] or {}
    st.subheader("Latest run quality checks")
    st.json(summary)


def main():
    mode = _mode_or_error()
    st.sidebar.title("♫ Music Insights")
    st.sidebar.caption("Read-only personal analytics" if mode == "private" else "Fictional synthetic-data demo")
    page = st.sidebar.radio("Navigate", PAGES, label_visibility="collapsed")
    st.sidebar.divider()
    st.sidebar.caption("Dates without source timestamps remain undated and are excluded from time-filtered analysis.")
    dispatch = {
        "Overview": overview,
        "Listening Analytics": listening_analytics,
        "Track Explorer": track_explorer,
        "Device Analytics": device_analytics,
        "AI Music Assistant": lambda: assistant(mode),
        "Data Pipeline & Quality": lambda: pipeline_and_quality(mode),
    }
    dispatch[page]()


if __name__ == "__main__":
    main()
