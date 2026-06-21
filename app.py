from pathlib import Path

import streamlit as st

from finance_agent.main import list_saved_scripts, load_saved_script, run_discovery, run_script


st.set_page_config(page_title="Finance Script Agent", layout="wide")

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.4rem; max-width: 1180px; }
    .main-title { font-size: 2.15rem; font-weight: 750; margin-bottom: 0.15rem; }
    .subtle { color: #5d6573; font-size: 1rem; margin-bottom: 1.1rem; }
    .topic-box {
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 14px 16px;
        margin-bottom: 10px;
        background: #ffffff;
    }
    .status-box {
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 14px 16px;
        background: #fafafa;
    }
    textarea {
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        line-height: 1.48;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _saved_label(path: Path) -> str:
    return path.stem.replace("-script-package", "").replace("-", " ")


def _show_script_package(package: dict, output_file: Path | None = None) -> None:
    st.subheader(package["topic"])
    if output_file:
        st.caption(f"Saved: {output_file.name}")

    st.markdown(package["content"])
    st.divider()
    st.write("**Copy-ready text**")
    st.text_area(
        "Full script and SEO",
        value=package["content"],
        height=700,
        label_visibility="collapsed",
    )


st.markdown('<div class="main-title">Finance YouTube Script Agent</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtle">Step 1: find 4 trending India personal-finance topics. Step 2: choose one and generate a full 10-minute Hinglish script with SEO.</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Workflow")
    discover = st.button("Step 1: Find Trending Topics", type="primary", use_container_width=True)

    st.divider()
    st.header("Saved Scripts")
    saved_files = list_saved_scripts()
    if saved_files:
        selected_saved = st.selectbox(
            "Open saved script",
            saved_files,
            format_func=_saved_label,
            label_visibility="collapsed",
        )
        if st.button("Load Saved Script", use_container_width=True):
            st.session_state.saved_script = load_saved_script(selected_saved)
            st.session_state.pop("script_result", None)
            st.rerun()
    else:
        st.caption("No saved scripts yet.")

    if st.button("Clear Page", use_container_width=True):
        for key in ["discovery_result", "script_result", "saved_script", "selected_topic_rank"]:
            st.session_state.pop(key, None)
        st.rerun()

if discover:
    try:
        with st.spinner("Searching current India personal-finance trends..."):
            st.session_state.discovery_result = run_discovery()
            st.session_state.pop("script_result", None)
            st.session_state.pop("saved_script", None)
    except Exception as exc:
        st.error(str(exc))
        st.stop()
    st.rerun()

if "saved_script" in st.session_state:
    saved = st.session_state.saved_script
    _show_script_package(saved["package"], Path(saved["output_file"]))
    st.stop()

if "discovery_result" not in st.session_state:
    st.markdown(
        """
        <div class="status-box">
        Add your OpenAI API key in <code>.env</code>, then click <b>Step 1: Find Trending Topics</b>.
        The app will show 4 topic options first, then you choose one for the full script.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

discovery_result = st.session_state.discovery_result
topics = discovery_result["discovery"]["topics"]

st.write("## Step 1 - Trending Topics")
st.caption("Which topic would you like a full script for?")

st.text_area(
    "Topic discovery result",
    value=discovery_result["discovery"]["raw_text"],
    height=360,
    label_visibility="collapsed",
)

for topic in topics:
    st.markdown(
        f"""
        <div class="topic-box">
        <b>#{topic['rank']} {topic['topic']}</b><br>
        {topic['why_trending']}
        </div>
        """,
        unsafe_allow_html=True,
    )

topic_by_label = {f"#{topic['rank']} - {topic['topic']}": topic for topic in topics}
selected_label = st.radio(
    "Choose one topic",
    list(topic_by_label.keys()),
    label_visibility="collapsed",
)
selected_topic = topic_by_label[selected_label]

if st.button("Step 2: Generate Full Script + SEO", type="primary"):
    try:
        with st.spinner("Writing the 10-minute Hinglish script and SEO package..."):
            st.session_state.script_result = run_script(
                topic=selected_topic,
                sources=discovery_result["sources"],
            )
    except Exception as exc:
        st.error(str(exc))
        st.stop()
    st.rerun()

if "script_result" in st.session_state:
    st.write("## Step 2 + Step 3 - Full Script and SEO Package")
    result = st.session_state.script_result
    _show_script_package(result["package"], Path(result["output_file"]))
