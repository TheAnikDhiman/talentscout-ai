import json
import logging
import os

import plotly.graph_objects as go
import streamlit as st

from talentscout.graph import build_graph, config, initial, resume
from talentscout.providers import Demo, Live, Settings
from talentscout.report import markdown

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
logging.getLogger("httpx").disabled = True
st.set_page_config(page_title="TalentScout AI", page_icon="◈", layout="wide")
st.html("""<style>
.block-container{max-width:1280px;padding-top:2.7rem}
[data-testid="stMetric"]{background:white;border:1px solid #dde6e9;border-radius:15px;padding:16px}
[data-testid="stMetricValue"]{font-size:1.6rem;font-weight:650}
h1,h2,h3{letter-spacing:-.035em}
.mast{background:linear-gradient(115deg,#092d40,#075b57);color:white;border-radius:20px;padding:30px 35px;margin-bottom:18px}
.mast span{color:#9befcf;letter-spacing:3px;font-size:12px;font-weight:700}
.mast b{display:block;font-size:38px;letter-spacing:-1.5px;margin:5px 0}
</style><div class="mast"><span>◈ &nbsp; RECRUITING INTELLIGENCE</span><b>TalentScout AI</b>From hiring requests to evidence-backed talent intelligence.</div>""")
ss = st.session_state


def reset():
    for k in ("graph", "cfg", "result", "pause", "events", "error"):
        ss.pop(k, None)


with st.sidebar:
    st.subheader("Research settings")
    mode = st.radio("Data source", ["Demo", "Live"], on_change=reset)
    demo = mode == "Demo"
    target = (
        30 if demo else st.selectbox("Target postings", [30, 100, 250], on_change=reset)
    )
    approve = st.toggle(
        "Review plan before search",
        value=not demo,
        key="approval" + mode,
        on_change=reset,
    )
    if demo:
        st.info("Synthetic fixtures only. No external calls. Try either example.")
    else:
        st.warning(
            f"Up to {((target + 49) // 50) + 2} Adzuna requests per run. Gemini usage is separate."
        )
    st.caption("Markets · India, US, UK, Canada, Australia, Germany, France")
    st.button("Clear session", on_click=reset, width="stretch")
    st.divider()
    st.caption("Built by Anik Dhiman  /  TalentScout AI")
st.badge(
    "DEMO  /  SYNTHETIC DATA" if demo else "LIVE  /  ADZUNA + GEMINI",
    color="orange" if demo else "green",
)


def fill(x):
    reset()
    ss["query"] = x


st.subheader("Who are you hiring?")
with st.container(horizontal=True):
    for ex in ["Data Analyst in Bengaluru", "Engineer in Texas"]:
        st.button(ex, on_click=fill, args=(ex,))
raw = st.text_input(
    "Hiring request",
    key="query",
    max_chars=800,
    placeholder="e.g. Senior software engineer in Austin, Texas, hybrid",
)
start = st.button("Start research", type="primary", disabled=not raw.strip())
command = None
if start:
    reset()
    try:
        ss.graph = build_graph(Demo() if demo else Live(Settings()), target)
        ss.cfg = config()
        ss.events = []
        command = initial(raw, approve)
    except Exception:
        st.error("Cannot initialize. Check the local .env keys, model and dependencies.")
if ss.get("pause"):
    pause = ss.pause
    if pause["kind"] == "clarify":
        with st.form("clarify", clear_on_submit=True):
            st.subheader("Refine the request")
            for q in pause["questions"]:
                st.text(q)
            answer = st.text_input(
                "Your answer",
                max_chars=500,
                placeholder="Software Engineer in Austin, Texas",
            )
            if st.form_submit_button("Continue", type="primary") and answer.strip():
                command = resume(answer)
    else:
        st.subheader("Review search scope")
        st.json(pause["plan"])
        a, b = st.columns(2)
        if a.button("Approve search", type="primary"):
            command = resume(True)
        if b.button("Cancel search"):
            command = resume(False)
if command is not None:
    try:
        with st.status("Running agent", expanded=True) as status:
            live = st.empty()
            trail = st.empty()
            for event in ss.graph.stream(command, ss.cfg, stream_mode="custom"):
                ss.events.append(event)
                status.update(label="Agent  /  " + event["node"].capitalize())
                live.text(
                    f"{event['api']} API requests    ·    {event['retrieved']} retrieved    ·    {event['relevant']} relevant    ·    {event['duplicates']} duplicates"
                )
                trail.text(
                    "\n".join(
                        f"{x['node']}  ·  {x['detail']}  ({x['ms']} ms)"
                        for x in ss.events[-5:]
                    )
                )
            snap = ss.graph.get_state(ss.cfg)
            ss.result = snap.values
            ss.pause = snap.interrupts[0].value if snap.interrupts else None
    except Exception:
        reset()
        ss.error = (
            "Execution stopped safely. Check configuration or retry with a smaller sample."
        )
    st.rerun()
if ss.get("error"):
    st.error(ss.error)
s = ss.get("result")
if not s:
    st.divider()
    for col, (heading, body) in zip(
        st.columns(3),
        [
            (
                "01   Define",
                "Resolve role and location before spending search credits.",
            ),
            (
                "02   Inspect",
                "Follow searches, rejected postings and analysis batches.",
            ),
            ("03   Share", "Export a brief with source IDs and confidence levels."),
        ],
        strict=False,
    ):
        with col.container(border=True):
            st.markdown("**" + heading + "**")
            st.caption(body)
    st.stop()
st.text("Research request  /  " + s["raw"])
for w in s["warnings"]:
    st.warning(w)
if s["status"] == "cancelled":
    st.info("Search cancelled before fetching.")
with st.expander(
    "Execution timeline  /  " + ("Waiting for input" if ss.pause else s["status"]),
    expanded=not s.get("brief"),
):
    if s["history"]:
        st.json(s["history"])
    if s.get("plan"):
        st.json(s["plan"], expanded=False)
    st.dataframe(ss.events, width="stretch", hide_index=True)
    st.caption(
        "Milliseconds elapsed within each node. Model counter tracks application attempts."
    )
if not s.get("brief"):
    st.stop()
b = s["brief"]
m = b["metrics"]
r = b["recommendations"]
st.divider()
st.subheader("Market overview")
st.text(b["summary"])
for col, label, value in zip(
    st.columns(4),
    ["Relevant ads", "Last 7 days", "Employers", "Pay disclosed"],
    [
        m["relevant"],
        m["recent"],
        m["employer_count"],
        str(m["coverage"]) + "%" if m["coverage"] is not None else "N/A",
    ],
    strict=False,
):
    col.metric(label, value)
st.caption("Sample only. Employer demand does not establish talent availability.")
overview, evidence, notes = st.tabs(["Market brief", "Evidence explorer", "Run notes"])


def chart(data, color):
    if not data:
        st.info("Insufficient evidence.")
        return
    names = list(data)[::-1]
    fig = go.Figure(
        go.Bar(
            y=names,
            x=[data[k] for k in names],
            orientation="h",
            marker_color=color,
            text=[data[k] for k in names],
            textposition="auto",
        )
    )
    fig.update_layout(
        height=300,
        margin=dict(l=0, r=15, t=10, b=20),
        xaxis_title="Postings",
        yaxis_type="category",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


with overview:
    a, c = st.columns(2)
    with a:
        st.subheader("Skills mentioned")
        chart(m["skills"], "#067767")
    with c:
        st.subheader("Hiring employers")
        chart(m["employers"], "#235473")
    with st.container(border=True):
        st.subheader("Compensation  /  " + m["currency"])
        band = m["iqr"]
        st.write("Annual median", f"{m['median']:,.2f}" if m["median"] else "Unavailable")
        st.write(
            "Middle 50% · suggested band",
            f"{band[0]:,.2f} to {band[1]:,.2f}"
            if band
            else "Withheld · fewer than four comparable ranges",
        )
        st.caption(
            f"{m['usable']} usable ranges · {m['predicted']} predicted amounts excluded"
        )
    st.subheader("Hiring outlook  /  " + b["outlook"])
    st.text(b["reason"])
    st.text(
        "Suggested title · "
        + r["title"]
        + "\nLead skills · "
        + (", ".join(r["skills"]) or "Unavailable")
        + "\n"
        + r["advice"]
    )
    st.subheader("Confidence by finding")
    for i in b["insights"]:
        a, c = st.columns([1, 4])
        a.badge(
            f"{i['confidence']} · {i['count']}",
            color={"High": "green", "Medium": "blue", "Low": "orange"}[i["confidence"]],
        )
        c.text(i["finding"])
with evidence:
    options = ["All postings"] + [i["finding"] for i in b["insights"]]
    which = st.selectbox(
        "Trace a finding", range(len(options)), format_func=lambda i: options[i]
    )
    rows = [
        p for p in b["evidence"] if not which or p["id"] in b["insights"][which - 1]["ids"]
    ]
    st.dataframe(
        rows,
        column_config={
            "url": st.column_config.LinkColumn("Source", display_text="Open ad")
        },
        hide_index=True,
        width="stretch",
    )
    if not demo:
        st.link_button("Jobs by Adzuna", "https://www.adzuna.com/")
with notes:
    st.json(b["notes"])
with st.container(horizontal=True):
    st.download_button(
        "Download Markdown", markdown(b), "brief.md", "text/markdown", type="primary"
    )
    st.download_button(
        "Download JSON",
        json.dumps(b, indent=2, ensure_ascii=False),
        "brief.json",
        "application/json",
    )
