import re
from collections import Counter
from datetime import date
from html import escape
from statistics import median, quantiles

from .evidence import is_skill, skill
from .models import CURRENCIES, Brief, Insight, Posting, Recommendations


def confidence(n, total):
    if total and n >= 50 and n / total >= 0.7:
        return "High"
    if total and n >= 10 and n / total >= 0.3:
        return "Medium"
    return "Low"


def build_brief(s, demo, compose):
    posts = [Posting.model_validate(p) for p in s["rows"]]
    for post in posts:
        titles = [s["request"].get("role"), post.title, *s["plan"].get("titles", [])]
        post.skills = sorted(
            {
                skill(x) if x.casefold() == "pyspark" else x
                for x in post.skills
                if is_skill(x, titles)
            }
        )
    n = len(posts)
    c = s["counts"]
    if not (
        n == c["relevant"]
        and c["retrieved"]
        == sum(c[k] for k in ("duplicates", "invalid", "analysed", "unclassified"))
        and c["analysed"] == n + c["rejected"]
    ):
        raise ValueError("Unbalanced evidence counts")
    role = s["request"]["role"]
    city = s["request"]["location"]
    currency = CURRENCIES[s["plan"]["country"]]
    employers = Counter(p.employer for p in posts if p.employer != "Unknown")
    skills = Counter(k for p in posts for k in set(p.skills))
    top = dict(sorted(skills.items(), key=lambda x: (-x[1], x[0]))[:10])
    recent = [
        p
        for p in posts
        if p.date
        and 0 <= (date.fromisoformat(s["as_of"]) - date.fromisoformat(p.date)).days < 7
    ]
    paid = [p for p in posts if p.annual is not None]
    disclosed = [
        p for p in posts if p.pay_source == "reported" and (p.salary_min or p.salary_max)
    ]
    values = [p.annual for p in paid]
    mid = median(values) if values else None
    band = None
    if len(values) >= 4:
        a, _, b = quantiles(values, n=4, method="inclusive")
        band = (round(a, 2), round(b, 2))
    metrics = dict(
        relevant=n,
        recent=len(recent),
        dated=sum(bool(p.date) for p in posts),
        employers=dict(employers.most_common(10)),
        employer_count=len(employers),
        skills=top,
        disclosed=len(disclosed),
        coverage=round(len(disclosed) * 100 / n, 1) if n else None,
        usable=len(values),
        predicted=sum(
            p.pay_source == "predicted" and bool(p.salary_min or p.salary_max)
            for p in posts
        ),
        currency=currency,
        median=mid,
        iqr=band,
    )
    narrative = compose(metrics) if n else None
    insights = []

    def add(finding, group):
        ids = [p.id for p in group]
        grade = confidence(len(ids), n)
        if c["unclassified"] or s["status"] in ("failed", "partial"):
            grade = "Low"
        insights.append(Insight(finding=finding, confidence=grade, count=len(ids), ids=ids))

    def noun(k):
        return "posting" if k == 1 else "postings"

    add(f"The sample contains {n} relevant {noun(n)} for {role} in {city}.", posts)
    add(
        f"{len(recent)} {noun(len(recent))} {'is' if len(recent) == 1 else 'are'} dated within the last seven calendar days.",
        recent,
    )
    pay = (
        f"Median annual pay is {currency} {mid:,.2f} using reported range midpoints."
        if values
        else "No comparable reported annual pay is available."
    )
    if len(values) == 1:
        pay = f"One reported range has an annual midpoint of {currency} {mid:,.2f}. This is insufficient for a market benchmark."
    elif 1 < len(values) < 4:
        pay += f" Only {len(values)} comparable ranges are available."
    add(pay, paid)
    add(
        f"{len(disclosed)} {noun(len(disclosed))} {'includes' if len(disclosed) == 1 else 'include'} non-predicted pay.",
        disclosed,
    )
    focus = {"pay": pay, "volume": insights[1].finding}
    for name, count in employers.most_common(3):
        sentence = f"{name} accounts for {count} sampled {noun(count)}."
        focus.setdefault("employers", sentence)
        add(sentence, [p for p in posts if p.employer == name])
    for name, count in top.items():
        sentence = (
            f"{count} {noun(count)} {'mentions' if count == 1 else 'mention'} {name}."
        )
        focus.setdefault("skills", sentence)
        add(sentence, [p for p in posts if name in p.skills])
    summary = (
        insights[0].finding
        + " "
        + (
            focus.get(narrative.focus, pay)
            if narrative
            else (pay if n else "There is insufficient evidence to assess this market.")
        )
    )
    if n < 20 or len(employers) < 3 or s["status"] in ("partial", "failed"):
        outlook = "Competitive"
        reason = "Insufficient evidence to classify pressure. Competitive is a provisional default."
    elif len(recent) >= 30 and len(employers) >= 15:
        outlook = "Hard to fill"
        reason = f"{len(recent)} recent listings and {len(employers)} employers suggest strong competing demand."
    elif len(recent) < 4 and len(employers) <= 5 and metrics["dated"] == n:
        outlook = "Favourable"
        reason = f"Only {len(recent)} recent listings across a sample with {len(employers)} employers suggest limited visible competition."
    else:
        outlook = "Competitive"
        reason = f"{len(employers)} named employers appear in the sample. Differentiate the offer and publish pay."
    assumptions = [
        "Sample of job ads, not total vacancies, candidate supply or time to hire.",
        "Adzuna values assumed annual and in country currency unless explicitly marked. Hourly × 2,080, monthly × 12. No FX.",
        "Only non-predicted complete ranges enter pay statistics. Middle 50% requires four usable ranges.",
        "Skills use literal mentions in snippets. Missing dates do not count as recent.",
        "Outlook uses employer demand only. Sparse or incomplete evidence defaults to Competitive.",
    ]
    if s["request"].get("currency") and s["request"]["currency"].upper() != currency:
        assumptions.append(f"Requested currency unavailable. Reporting {currency}.")
    notes = {
        k: s[k]
        for k in [
            "as_of",
            "raw",
            "history",
            "plan",
            "searches",
            "counts",
            "warnings",
            "events",
            "approval",
        ]
    }
    notes["assumptions"] = assumptions
    notes["source"] = "Synthetic fixtures" if demo else "Adzuna"
    notes["model"] = s.get("model_name", "Offline fixtures")
    return Brief(
        mode="DEMO - SYNTHETIC" if demo else "LIVE",
        request=s["request"],
        summary=summary,
        insights=insights,
        recommendations=Recommendations(
            title=role,
            salary_band=band,
            skills=list(top)[:5],
            advice=(narrative.sentence or narrative.advice)
            if narrative
            else "Verify scope and collect more evidence before pricing.",
        ),
        outlook=outlook,
        reason=reason,
        metrics=metrics,
        notes=notes,
        evidence=posts,
    )


def md(value):
    return re.sub(r"([\\\[\]*_#|!])", r"\\\1", escape(" ".join(str(value).split())))


def markdown(b):
    m = b["metrics"]
    r = b["recommendations"]
    notes = b["notes"]
    lines = [
        "# TalentScout AI · " + b["mode"],
        notes["as_of"]
        + " · "
        + ("Synthetic fixtures only" if b["mode"] != "LIVE" else "Source · Adzuna"),
        md(b["summary"]),
        "## Hiring outlook",
        f"**{b['outlook']}** · {md(b['reason'])}",
        "## Findings",
    ]
    for item in b["insights"]:
        lines.append(
            f"- **{item['confidence']}** (n={item['count']}) {md(item['finding'])}"
        )
    band = r["salary_band"]
    lines += [
        "## Suggested job description",
        md(r["title"])
        + " · "
        + md(", ".join(r["skills"]) or "Insufficient skill evidence"),
        md(r["advice"]),
        f"Annual middle 50% and suggested band · {m['currency']} {band[0]:,.2f} to {band[1]:,.2f}"
        if band
        else "Salary band withheld due to limited evidence.",
        f"Disclosure · {m['coverage']}% | Usable · {m['usable']} | Predicted · {m['predicted']}"
        if m["relevant"]
        else "Disclosure unavailable.",
        "## Run notes",
        md(notes["raw"]),
    ]
    for x in notes["history"]:
        lines.extend([md(" ".join(x["questions"])), md(x["answer"])])
    lines.extend(md(x) for x in notes["warnings"] + notes["assumptions"])
    lines += [
        "### Collection",
        " · ".join(
            f"{md(key.replace('_', ' ').capitalize())} {value}"
            for key, value in notes["counts"].items()
        ),
        "Planned titles · " + md(", ".join(notes["plan"].get("titles", []))),
        *[
            f"- {md(q['title'])} in {md(q['location'])} · {q['days']} days · up to {q['pages']} page(s)"
            for q in notes["searches"]
        ],
        "## Evidence",
    ]
    for p in b["evidence"]:
        label = md(f"{p['id']} · {p['title']} · {p['employer']} · {p['date'] or 'undated'}")
        lines.append(f"- [{label}]({p['url']})" if p["url"] else "- " + label)
    return "\n\n".join(lines) + "\n"
