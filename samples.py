"""Run two graph scenarios. Live is opt-in and limited to six Adzuna requests total."""

import argparse
import json
import logging
import os
from pathlib import Path

from talentscout.graph import build_graph, config, initial, resume
from talentscout.providers import Demo, Live, Settings
from talentscout.report import markdown


def generate(provider, root):
    for name, raw in [
        ("clear", "Data Analyst in Bengaluru, India"),
        ("ambiguous", "Engineer in Texas"),
    ]:
        graph = build_graph(provider)
        cfg = config()
        state = graph.invoke(initial(raw), cfg)
        if name == "ambiguous":
            if not state.get("__interrupt__"):
                raise RuntimeError("Expected clarification")
            state = graph.invoke(
                resume(
                    "Software Engineer in Austin, Texas, US. Any seniority, on-site or hybrid."
                ),
                cfg,
            )
        if not state.get("brief") or state["status"] != "complete":
            print(state.get("warnings", []))
            raise RuntimeError("Missing or partial brief")
        b = state["brief"]
        folder = root / name
        folder.mkdir(exist_ok=True, parents=True)
        for file, data in [("brief.json", b), ("clarification.json", state["history"])]:
            (folder / file).write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8"
            )
        (folder / "brief.md").write_text(markdown(b), encoding="utf8")
        print(name, b["mode"], state["counts"])


if __name__ == "__main__":
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    logging.getLogger("httpx").disabled = True
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    try:
        generate(
            Live(Settings()) if args.live else Demo(),
            Path("private/live" if args.live else "samples/demo"),
        )
    except Exception:
        raise SystemExit(
            "Sample generation stopped. Check configuration, provider access and warnings."
        ) from None
