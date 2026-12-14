import json

import pytest

from import_run import rebuild
from talentscout.evidence import is_skill, skill
from talentscout.graph import build_graph, config, initial
from talentscout.providers import Demo
from talentscout.report import markdown


def test_job_title_filter():
    assert not is_skill("Data Analyst", ["Senior Data Analyst"])
    assert not is_skill("Business Data Analyst", [])
    assert is_skill("Data Analytics", ["Data Analyst"])
    assert skill("pyspark") == "PySpark"


def test_single_salary_and_import():
    class Thin(Demo):
        def fetch(self, s, on_request):
            jobs, _ = super().fetch(s, on_request)
            return [jobs[1]], None

    b = build_graph(Thin()).invoke(initial("Data Analyst in Bengaluru"), config())["brief"]
    assert b["metrics"]["usable"] == 1 and b["metrics"]["median"] > 0
    assert "insufficient for a market benchmark" in markdown(b)
    assert " 1 postings" not in markdown(b) and "1 posting includes" in markdown(b)
    b["evidence"][0]["skills"].extend(["Data Analyst", "Pyspark"])
    refreshed = rebuild(json.dumps(b).encode())
    assert "Data Analyst" not in refreshed["metrics"]["skills"]
    assert refreshed["metrics"]["skills"]["PySpark"] == 1
    assert refreshed["mode"] == b["mode"]
    b["notes"]["counts"]["api"] = 2
    with pytest.raises(ValueError):
        rebuild(json.dumps(b).encode())
