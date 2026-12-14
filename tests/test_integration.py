from unittest.mock import patch

import httpx
from google.genai import types

from talentscout.evidence import prepare
from talentscout.graph import initial
from talentscout.models import Request, Search
from talentscout.providers import Live, Settings, make_tool
from talentscout.report import build_brief


def provider(transport=None):
    return Live(
        Settings(
            _env_file=None,
            google_api_key="offline",
            adzuna_app_id="offline",
            adzuna_app_key="offline",
        ),
        transport=transport,
    )


def test_sdk_parser():
    live = provider()
    client = live.model.client
    response = types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(
                    role="model",
                    parts=[
                        types.Part(
                            text='{"role":"Data Analyst","location":"London","country":"gb","questions":[]}'
                        )
                    ],
                ),
                finish_reason="STOP",
            )
        ]
    )
    with patch.object(type(client.models), "generate_content", return_value=response):
        assert live.structured(Request, {"raw": "Data Analyst in London"}).country == "gb"
    args = Search(
        title="Data Analyst", country="gb", location="London", days=30, pages=1
    ).model_dump()
    response.candidates[0].content.parts = [
        types.Part.from_function_call(name="search_jobs", args=args)
    ]
    with patch.object(type(client.models), "generate_content", return_value=response):
        assert live.select(make_tool(live, [args], None), [args]) == args


def test_partial_pages():
    def handle(request):
        if request.url.path.endswith("/1"):
            return httpx.Response(
                200,
                json={
                    "results": [{"title": "Data Analyst", "id": str(i)} for i in range(50)]
                },
            )
        return httpx.Response(429)

    pages = []
    q = Search(title="Data Analyst", country="gb", location="London", days=30, pages=5)
    rows, warning = provider(httpx.MockTransport(handle)).fetch(q, pages.append)
    assert "quota" in warning and len(rows) == 50 and pages == [1, 2]


def test_dedupe_salary_and_outlook():
    for n, employers, day, expected in [
        (20, 4, 1, "Favourable"),
        (50, 16, 13, "Hard to fill"),
    ]:
        s = initial("Data Analyst London")
        s["as_of"] = "2026-12-14"
        q = Search(title="Data Analyst", country="gb", location="London", days=30, pages=1)
        rows = [
            {
                "id": str(i),
                "company": {"display_name": f"Company {i % employers}"},
                "title": "Data Analyst",
                "description": f"Python {i}",
                "created": f"2026-12-{day:02d}",
                "salary_is_predicted": 0,
                "salary_min": 20000 + i * 1000,
                "salary_max": 30000 + i * 1000,
            }
            for i in range(n)
        ]
        rows.extend(
            [dict(rows[0], id="copy"), {}, None, dict(rows[1], created="2000-01-01")]
        )
        posts = prepare(rows, q, 1, set(), s["counts"], s["as_of"])
        assert (
            len(posts) == n
            and s["counts"]["duplicates"] == 1
            and s["counts"]["invalid"] == 3
        )
        s.update(
            rows=[p.model_dump() for p in posts],
            request={"role": q.title, "location": q.location, "country": "gb"},
            plan=q.model_dump(),
        )
        s["counts"].update(retrieved=len(rows), relevant=n, analysed=n)
        brief = build_brief(s, True, lambda _: None)
        assert brief.outlook == expected
        assert brief.metrics["median"] == 25000 + (n - 1) * 500
        assert brief.metrics["iqr"] == (25000 + (n - 1) * 250, 25000 + (n - 1) * 750)
