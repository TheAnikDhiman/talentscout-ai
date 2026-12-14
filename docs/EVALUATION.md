# Verification record

Local run on Windows with Python 3.11.9. **40 tests passed** using offline fixtures, injected model responses and HTTPX MockTransport. Direct dependency pins installed from local wheels. No paid API requests were made. The tests exercise behavior, not model accuracy.

| Requirement | Implementation | Verification | Result | Remaining limitation |
|---|---|---|---|---|
|Typed state and explicit graph|models.State, graph.build_graph|Invoke compiled graph|Pass|In-memory checkpoints|
|Role, location and optional details|models.Request, providers.PROMPTS|Clear fixture and mocked SDK parse|Pass offline|Open-ended Gemini interpretation needs live review|
|Clarify or skip, one to three questions|graph.interpret and clarify|Clear, ambiguous and repeated vague answers|Pass|Two rounds maximum|
|Interrupt and same-thread resume|graph.resume, app.py|Two UUIDs, genuine interrupt and UI resume|Pass|Browser reload can lose state|
|Plan, dates, targets and review|graph.plan and approve|Approve and cancel tests|Pass|Edit requires restarting|
|Model-bound jobs tool|providers.Live.select and make_tool|SDK function call parsing and unauthorized argument rejection|Pass offline|Two live runs recorded tool selections|
|Adzuna, paging and quotas|providers.Live.fetch|Mock 200, 403, 429, 500, timeout and partial pages|Pass offline|Two live captures available. Source links may expire|
|Relevance, normalization and deduplication|evidence.prepare and apply_labels|ID, fingerprint, invalid dates and rejected ads|Pass|Semantic quality unmeasured|
|Enough ads or broaden twice|graph.route and broaden|Zero and two-ad samples, three windows|Pass|API failures short-circuit|
|Large batches and extraction|graph.analyse|231 postings in 12 batches|Pass offline|No parallel Send or live throughput measurement|
|Demand, freshness and employers|report.build_brief|Known counts and recency fixtures|Pass|Ads only|
|Pay, median, IQR, coverage|evidence.normalize and report|Hourly, monthly, annual, missing, reversed, foreign, predicted, known quartiles|Pass|Market currency and annual default are assumptions|
|Normalized skill counts|evidence.skill|Duplicate Postgres aliases and absent skill|Pass|Limited aliases and snippets|
|Evidence, confidence and outlook|models.Brief and report|Invalid ID rejection, confidence rules and three outlooks|Pass|Heuristic thresholds|
|Summary, recommendations, notes, JSON and Markdown|report, samples.py|Generate and inspect both fixture runs|Pass offline|One usable Bengaluru range and three Austin ranges|
|Malformed output, failures and injection|graph.ask, providers.messages, evidence|Invalid output, disallowed tool payload and malicious excerpt tests|Pass for controls|No guarantee against semantic manipulation|
|React dashboard|web.py, frontend/src|Static assets, NDJSON, approval, clarification, token replay rejection, cancellation, validation|Pass offline|Desktop screenshots reviewed, mobile unverified|
|Compiled React interactions|frontend/dist|Local DOM harness with demo API packets, clarification, skill drill-down and activity|Pass offline|No real network in harness|
|Streamlit fallback|app.py|Streamlit AppTest, metrics and two download controls|Pass|No manual browser layout audit|
|Setup, docs, secrets, CI|README, .gitignore, .github/workflows|Local Ruff, pytest, pip check and ignore check|Pass locally|See Actions for hosted status|
|Two sample runs|samples/demo and samples.py|Clear and paused, history, Markdown and JSON|Complete live and demo briefs for both paths|Public copies omit description excerpts|
|One-page write-up|docs/WRITEUP.md|Reviewed sections|Complete|Markdown pagination depends on renderer|
|Public repository, walkthrough|Git history, docs/WALKTHROUGH.md|Published source and walkthrough guide|Repository available|Recording is separate|
|Optional deployment and memory|.streamlit/config.toml|Local app test|Local only|No hosted link, persistent preferences or fallback model|

## Live sample audit

Both captures are dated 14 December 2026. Vacancy and salary data come from [The Adzuna API](https://www.adzuna.co.uk/). The figures below are recorded in the saved JSON. Model counts measure application attempts, not billable units.

| Evidence | [Bengaluru · clear](../samples/live/clear/brief.json) | [Austin · ambiguous](../samples/live/ambiguous/brief.json) |
|---|---:|---:|
| Clarification rounds | 0 | 1 |
| Adzuna requests | 2 | 1 |
| Recorded model attempts | 12 | 11 |
| Search broadening retries | 1 | 0 |
| Retrieved | 74 | 50 |
| Duplicates | 2 | 0 |
| Analysed | 72 | 50 |
| Rejected | 41 | 25 |
| Relevant | 31 | 25 |
| Distinct named employers | 26 | 14 |
| Posted within seven days | 17 | 25 |
| Pay disclosed | 1 (3.2%) | 3 (12%) |

### Bengaluru

The [clear request](../samples/live/clear/brief.md) required no clarification. The two searches returned 74 records. Removing two duplicates left 72 for relevance review. The agent rejected 41 and retained 31. One salary range cannot establish a benchmark.

For publication, the original JSON and Markdown were reconciled by source ID and finding. The existing skill filter was applied offline after ignoring the level suffixes in “Clinical Data Analyst II” and “Business Intelligence Analyst IV”. Nine title labels across eight distinct spellings were removed from skill lists. PySpark capitalization was normalized and the skill ranking, supporting IDs and recommended skills were recomputed. Original job titles remain in the evidence.

All 31 evidence IDs, source links, dates, employers, pay fields, search arguments, counters and 31 event records were preserved. The published JSON includes the original file digest and a processing note. The [screenshot](dashboard.png) predates this cleanup. The offline pass did not change the agent or its prompts.

### Austin

The [ambiguous request](../samples/live/ambiguous/brief.md) paused for the engineering specialty and city. The [answers](../samples/live/ambiguous/clarification.json) narrowed the search to software engineering in Austin. Three reported ranges qualified. The remaining 22 predictions were excluded from the median.

Both public samples omit job descriptions. Source references may expire. No live searches were repeated for this documentation update.
