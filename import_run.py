"""Audit and re-render an exported TalentScout JSON report without provider calls."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from talentscout.evidence import safe_link
from talentscout.models import Brief, Narrative
from talentscout.report import build_brief, markdown


def rebuild(original):
    b = Brief.model_validate_json(original)
    notes = b.notes
    c = notes["counts"]
    events = notes["events"]
    attempts = sum(
        e["detail"].startswith("Adzuna ") and "page " in e["detail"] for e in events
    )
    if attempts != c["api"] or c["api"] > notes["plan"]["call_cap"]:
        raise ValueError("Inconsistent request trace")
    if len(notes["searches"]) != c["retries"] + 1:
        raise ValueError("Inconsistent search trace")
    state = {
        **notes,
        "model_name": notes["model"],
        "request": b.request.model_dump(),
        "rows": [p.model_dump() for p in b.evidence],
        "status": "partial"
        if c["unclassified"]
        or any("Adzuna" in w or "Tool selection" in w for w in notes["warnings"])
        else "complete",
    }
    for row in state["rows"]:
        if row["url"] and safe_link(row["url"]) != row["url"]:
            raise ValueError("Unexpected source URL")
    summary = Narrative(focus="volume", advice="Verify the budget with local recruiters.")
    out = build_brief(state, b.mode != "LIVE", lambda metrics: summary)
    for key in (
        "median",
        "usable",
        "recent",
        "relevant",
        "coverage",
        "employer_count",
        "predicted",
        "disclosed",
    ):
        if out.metrics[key] != b.metrics[key]:
            raise ValueError("Export metrics do not reconcile")
    out.recommendations.advice = b.recommendations.advice
    out.notes["postprocessing"] = (
        "Offline refresh of the original evidence. Updated skill filtering, summary and pay labels. No new search."
    )
    out.notes["original_sha256"] = sha256(original).hexdigest()
    return out.model_dump(mode="json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    data = args.export.read_bytes()
    out = rebuild(data)
    notes = out["notes"]
    label = "ambiguous" if notes["history"] else "clear"
    root = Path("private") / ("live" if out["mode"] == "LIVE" else "demo-import") / label
    if root.exists() and any(root.iterdir()):
        raise SystemExit("Sample already exists. Existing files left unchanged.")
    root.mkdir(parents=True, exist_ok=True)
    original = Path("private") / (notes["original_sha256"] + ".json")
    original.parent.mkdir(exist_ok=True)
    original.write_bytes(data)
    for filename, value in [("brief.json", out), ("clarification.json", notes["history"])]:
        (root / filename).write_text(
            json.dumps(value, ensure_ascii=False, indent=2), encoding="utf8"
        )
    (root / "brief.md").write_text(markdown(out), encoding="utf8")
    print(out["mode"], root)
    print(notes["counts"])


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, TypeError, OSError, IndexError, AttributeError):
        raise SystemExit(
            "Could not verify export. Check the path and use an original TalentScout JSON file."
        ) from None
