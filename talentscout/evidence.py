import math
import re
from datetime import date, datetime
from hashlib import sha256
from urllib.parse import urlsplit

from .models import CURRENCIES, Posting

ALIASES = {
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "js": "JavaScript",
    "javascript": "JavaScript",
    "py": "Python",
    "python": "Python",
    "powerbi": "Power BI",
    "aws": "AWS",
    "pyspark": "PySpark",
    "sql": "SQL",
    "excel": "Excel",
    "k8s": "Kubernetes",
    "kubernetes": "Kubernetes",
    "ms excel": "Excel",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "reactjs": "React",
    "react": "React",
}


def skill(value):
    key = value.casefold().strip()
    return ALIASES.get(key, ALIASES.get(key.replace(" ", "").replace(".", ""), key.title()))


def clean(value, n=100):
    if not isinstance(value, str):
        return ""
    return " ".join(re.sub(r"<[^>]*>", " ", value).split())[:n]


def safe_link(value):
    try:
        u = urlsplit(value)
        domains = (
            "adzuna.com",
            "adzuna.co.uk",
            "adzuna.in",
            "adzuna.ca",
            "adzuna.com.au",
            "adzuna.de",
            "adzuna.fr",
        )
        if (
            u.scheme in ("http", "https")
            and u.hostname
            and any(u.hostname == d or u.hostname.endswith("." + d) for d in domains)
            and re.fullmatch(r"/[a-zA-Z0-9_./%-]+", u.path)
        ):
            return f"https://{u.hostname}{u.path}"
    except (ValueError, TypeError, AttributeError):
        pass
    return None


def amount(x):
    try:
        v = float(x)
        if type(x) is not bool and math.isfinite(v) and 0 < v < 1e9:
            return v
    except (TypeError, ValueError, OverflowError):
        pass
    return None


def normalize(row, country, index):
    if not isinstance(row, dict) or not (title := clean(row.get("title"))):
        return None

    def name(k):
        item = row.get(k)
        return (
            clean(item.get("display_name") if isinstance(item, dict) else item) or "Unknown"
        )

    employer, location = name("company"), name("location")
    excerpt = clean(row.get("description"), 900)
    fingerprint = sha256(
        "|".join((title, employer, location, excerpt)).casefold().encode()
    ).hexdigest()
    source = str(row.get("id") or "")
    pid = source if re.fullmatch(r"[\w-]{1,64}", source) else fingerprint[:20]
    try:
        created = datetime.fromisoformat(row.get("created")).date().isoformat()
    except (ValueError, TypeError):
        created = None
    flag = str(row.get("salary_is_predicted")).lower()
    kind = (
        "reported"
        if flag in ("0", "false")
        else "predicted"
        if flag in ("1", "true")
        else "unknown"
    )
    lo, hi = amount(row.get("salary_min")), amount(row.get("salary_max"))
    currency = clean(row.get("currency", CURRENCIES[country]), 8).upper()
    period = clean(row.get("salary_period", "annual"), 20).lower()
    factor = {
        "hourly": 2080,
        "hour": 2080,
        "annual": 1,
        "year": 1,
        "yearly": 1,
        "monthly": 12,
    }.get(period)
    annual = None
    if (
        kind == "reported"
        and currency == CURRENCIES[country]
        and factor
        and lo
        and hi
        and lo <= hi
    ):
        mid = factor * (lo + hi) / 2
        if 1000 <= mid <= 1e9:
            annual = round(mid, 2)
    post = Posting(
        id=pid,
        title=title,
        employer=employer,
        location=location,
        excerpt=excerpt,
        date=created,
        url=safe_link(row.get("redirect_url")),
        salary_min=lo,
        salary_max=hi,
        period=period,
        currency=currency,
        pay_source=kind,
        annual=annual,
        query=index,
    )
    return post, fingerprint


def prepare(rows, search, index, seen, counts, today):
    candidates = []
    for raw in rows:
        item = normalize(raw, search.country, index)
        if not item:
            counts["invalid"] += 1
            continue
        p, fp = item
        if (
            p.date
            and not 0
            <= (date.fromisoformat(today) - date.fromisoformat(p.date)).days
            <= search.days
        ):
            counts["invalid"] += 1
            continue
        keys = {"id:" + p.id}
        if p.excerpt and p.employer != "Unknown":
            keys.add("fp:" + fp)
        if p.url:
            keys.add("url:" + p.url)
        if keys & seen:
            counts["duplicates"] += 1
            continue
        seen.update(keys)
        candidates.append(p)
    return candidates


def is_skill(value, titles):
    key = " ".join(value.casefold().split())
    if key in {" ".join(t.casefold().split()) for t in titles if t}:
        return False
    return not re.search(
        r"\b(analyst|engineer|developer|scientist|manager|specialist|consultant|architect|administrator|designer|recruiter)s?$",
        key,
    )


def apply_labels(posts, batch, titles=()):
    labels = {label.id: label for label in batch.rows}
    if len(labels) != len(batch.rows) or set(labels) != {p.id for p in posts}:
        raise ValueError("Mismatched IDs")
    accepted = []
    for p in posts:
        label = labels[p.id]
        if not label.relevant:
            continue
        text = p.title + " " + p.excerpt
        skills = {
            skill(s)
            for s in label.skills
            if is_skill(s, (*titles, p.title))
            and re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", text, re.IGNORECASE)
        }
        accepted.append(p.model_copy(update={"skills": sorted(skills)}))
    return accepted
