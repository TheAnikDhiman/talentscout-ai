from datetime import UTC, datetime
from math import ceil
from time import perf_counter
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from .evidence import apply_labels, prepare
from .models import Batch, Narrative, Plan, Request, Search, State, Variants
from .providers import StopRun, make_tool
from .report import build_brief


def config():
    return {"configurable": {"thread_id": str(uuid4())}, "recursion_limit": 45}


def resume(answer):
    return Command(resume=answer)


def initial(raw, approve=False):
    if not isinstance(raw, str) or not 1 <= len(raw.strip()) <= 800:
        raise ValueError("Enter 1-800 characters.")
    return State(
        raw=raw.strip(),
        approval=approve,
        history=[],
        events=[],
        warnings=[],
        searches=[],
        rows=[],
        seen=[],
        status="running",
        as_of=datetime.now(UTC).date().isoformat(),
        counts=dict(
            api=0,
            model=0,
            retrieved=0,
            duplicates=0,
            invalid=0,
            rejected=0,
            unclassified=0,
            analysed=0,
            relevant=0,
            retries=0,
        ),
    )


def build_graph(provider, target=30):
    if target not in (30, 100, 250):
        raise ValueError("Unsupported target")
    graph = StateGraph(State)

    def measured(name, fn):
        def run(state):
            start = perf_counter()
            s = {
                **state,
                "events": list(state["events"]),
                "warnings": list(state["warnings"]),
                "counts": state["counts"].copy(),
            }

            def emit(detail):
                event = dict(
                    node=name,
                    detail=detail,
                    ms=round((perf_counter() - start) * 1000),
                    **s["counts"],
                )
                s["events"].append(event)
                get_stream_writer()(event)

            def ask(action, kind):
                for attempt in range(2):
                    if not provider.demo:
                        s["counts"]["model"] += 1
                    try:
                        return action()
                    except Exception:
                        if attempt == 0:
                            emit(
                                kind
                                + " failed validation or provider unavailable. Retrying once."
                            )
                raise StopRun(
                    kind + " failed twice. Check model access, quota and response format."
                )

            emit("Started")
            try:
                fn(s, emit, ask)
            except StopRun as err:
                s["warnings"].append(str(err))
                s["status"] = "partial" if name == "fetch" and s["rows"] else "failed"
                if name == "fetch":
                    s["pending"] = []
            emit(s["warnings"][-1] if s["status"] == "failed" else "Finished")
            if name == "brief" and s.get("brief"):
                s["brief"]["notes"]["events"] = s["events"]
            return s

        graph.add_node(name, run)

    def interpret(s, emit, ask):
        s["model_name"] = (
            "Offline fixtures" if provider.demo else provider.settings.gemini_model
        )
        r = ask(
            lambda: provider.structured(
                Request, {"raw": s["raw"], "history": s["history"]}
            ),
            "Interpretation",
        )
        questions = []
        if not r.role or r.role.lower() in {
            "engineer",
            "developer",
            "analyst",
            "any",
            "unknown",
        }:
            questions.append("What specific role or discipline do you need?")
        if not r.location or not r.country:
            questions.append("Which city and country should we search?")
        elif r.location.lower() == "texas" and not any(
            w in str([s["raw"], *[item["answer"] for item in s["history"]]]).lower()
            for w in ["statewide", "whole state", "all of texas"]
        ):
            questions.append("Which city in Texas, or statewide?")
        r.questions = list(dict.fromkeys(r.questions or questions))[:3]
        s["request"] = r.model_dump()
        if r.questions and len(s["history"]) >= 2:
            s["status"] = "insufficient_information"
            s["warnings"].append(
                "Still ambiguous after two rounds. Restart with a specific title and city."
            )

    def clarify(s):
        qs = s["request"]["questions"]
        answer = interrupt({"kind": "clarify", "questions": qs})
        if not isinstance(answer, str) or not 1 <= len(answer.strip()) <= 500:
            return {
                "status": "failed",
                "warnings": ["Invalid answer. Restart with a specific request."],
            }
        return {"history": s["history"] + [dict(questions=qs, answer=answer.strip())]}

    def plan(s, emit, ask):
        r = s["request"]
        v = ask(lambda: provider.structured(Variants, r), "Search planning")
        s["plan"] = Plan(
            titles=list(dict.fromkeys([r["role"], *v.alternatives])),
            location=r["location"],
            country=r["country"],
            windows=[30, 60, 90],
            target=target,
            minimum=20 if target == 30 else int(target * 0.8),
            call_cap=ceil(target / 50) + 2,
        ).model_dump()
        emit("Plan • " + str(s["plan"]))

    def approve(s):
        ok = interrupt({"kind": "approve", "plan": s["plan"]})
        return {"status": "approved" if ok is True else "cancelled"}

    def fetch(s, emit, ask):
        p = s["plan"]
        c = s["counts"]
        i = len(s["searches"])
        left = p["call_cap"] - c["api"]
        unused = [t for t in p["titles"] if t not in {q["title"] for q in s["searches"]}]
        titles = unused or p["titles"]
        options = [
            Search(
                title=t,
                location=p["location"],
                country=p["country"],
                days=p["windows"][i],
                pages=1 if i else min(left, ceil(target / 50)),
            ).model_dump()
            for t in titles
        ]

        def on_request(page):
            if c["api"] >= p["call_cap"]:
                raise StopRun("Search budget exhausted.")
            c["api"] += 1
            emit(f"Adzuna • page {page}")

        tool = make_tool(provider, options, on_request)

        def choose():
            q = Search.model_validate(provider.select(tool, options))
            if q.model_dump() not in options:
                raise ValueError()
            return q

        q = ask(choose, "Tool selection")
        c["retries"] = i
        s["searches"] = s["searches"] + [q.model_dump()]
        emit("search_jobs • " + str(q.model_dump()))
        rows, warning = tool.invoke(q.model_dump())
        c["retrieved"] += len(rows)
        if warning:
            s["warnings"].append(warning)
            s["status"] = "partial"
            emit(warning)
        seen = set(s["seen"])
        candidates = prepare(rows, q, i + 1, seen, c, s["as_of"])
        s["seen"] = sorted(seen)
        s["pending"] = [p.model_dump() for p in candidates]
        emit(f"{len(candidates)} unique candidates")

    def analyse(s, emit, ask):
        from .models import Posting

        posts = [Posting.model_validate(p) for p in s["pending"]]
        c = s["counts"]
        result = list(s["rows"])
        for j in range(0, len(posts), 20):
            group = posts[j : j + 20]
            emit(f"Batch {j // 20 + 1} of {ceil(len(posts) / 20)} • {len(group)} postings")
            data = {
                "request": s["request"],
                "jobs": [
                    p.model_dump(
                        include={
                            "id",
                            "title",
                            "location",
                            "excerpt",
                            "employer",
                            "date",
                            "annual",
                        }
                    )
                    for p in group
                ],
            }
            try:
                accepted = ask(
                    lambda group=group, data=data: apply_labels(
                        group, provider.structured(Batch, data), s["plan"]["titles"]
                    ),
                    "Batch analysis",
                )
            except StopRun as err:
                c["unclassified"] += len(posts) - j
                s["warnings"].append(str(err))
                s["status"] = "partial"
                break
            c["analysed"] += len(group)
            c["rejected"] += len(group) - len(accepted)
            result.extend(p.model_dump() for p in accepted)
            c["relevant"] = len(result)
        s["rows"] = result
        s["pending"] = []

    def broaden(s, emit, ask):
        emit("Below relevance threshold. Expand date window and allow alternate titles.")

    def brief(s, emit, ask):
        if len(s["rows"]) < s["plan"]["minimum"]:
            s["warnings"].append(
                "Below minimum after available searches. Interpret directionally."
            )

        def compose(metrics):
            try:
                return ask(lambda: provider.structured(Narrative, metrics), "Narrative")
            except StopRun as err:
                s["warnings"].append(str(err) + " Used deterministic summary.")

        report = build_brief(s, provider.demo, compose)
        s["brief"] = report.model_dump(mode="json")
        s["status"] = "complete" if s["status"] != "partial" else "partial"

    for name, fn in [
        ("interpret", interpret),
        ("plan", plan),
        ("fetch", fetch),
        ("analyse", analyse),
        ("broaden", broaden),
        ("brief", brief),
    ]:
        measured(name, fn)
    graph.add_node("clarify", clarify)
    graph.add_node("approve", approve)
    graph.add_edge(START, "interpret")
    graph.add_conditional_edges(
        "interpret",
        lambda s: (
            END
            if s["status"] in ("failed", "insufficient_information")
            else "clarify"
            if s["request"]["questions"]
            else "plan"
        ),
        ["clarify", "plan", END],
    )
    graph.add_conditional_edges(
        "clarify",
        lambda s: END if s["status"] == "failed" else "interpret",
        ["interpret", END],
    )
    graph.add_conditional_edges(
        "plan",
        lambda s: (
            END if s["status"] == "failed" else "approve" if s["approval"] else "fetch"
        ),
        ["approve", "fetch", END],
    )
    graph.add_conditional_edges(
        "approve",
        lambda s: "fetch" if s["status"] == "approved" else END,
        ["fetch", END],
    )
    graph.add_conditional_edges(
        "fetch",
        lambda s: END if s["status"] == "failed" else "analyse",
        ["analyse", END],
    )

    def route(s):
        if (
            s["status"] == "partial"
            or len(s["rows"]) >= s["plan"]["minimum"]
            or len(s["searches"]) >= 3
        ):
            return "brief"
        return "broaden"

    graph.add_conditional_edges("analyse", route, ["broaden", "brief"])
    graph.add_edge("broaden", "fetch")
    graph.add_edge("brief", END)
    return graph.compile(checkpointer=InMemorySaver())
