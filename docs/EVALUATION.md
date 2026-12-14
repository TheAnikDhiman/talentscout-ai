# Verification record

Local run on Windows with Python 3.11.9. **40 tests passed** using offline fixtures, injected model responses and HTTPX MockTransport. Direct dependency pins installed from local wheels. No paid API requests were made. The tests exercise behavior, not model accuracy.

| Requirement | Implementation | Verification | Result | Remaining limitation |
|---|---|---|---|---|
|Typed state and explicit graph|models.State, graph.build_graph|Invoke compiled graph|Pass|In-memory checkpoints|
|Role, location and optional details|models.Request, providers.PROMPTS|Clear fixture and mocked SDK parse|Pass offline|Open-ended Gemini interpretation needs live review|
|Clarify or skip, one to three questions|graph.interpret and clarify|Clear, ambiguous and repeated vague answers|Pass|Two rounds maximum|
|Interrupt and same-thread resume|graph.resume, app.py|Two UUIDs, genuine interrupt and UI resume|Pass|Browser reload can lose state|
|Plan, dates, targets and review|graph.plan and approve|Approve and cancel tests|Pass|Edit requires restarting|
|Model-bound jobs tool|providers.Live.select and make_tool|SDK function call parsing and unauthorized argument rejection|Pass offline|Live tool selection unverified|
|Adzuna, paging and quotas|providers.Live.fetch|Mock 200, 403, 429, 500, timeout and partial pages|Pass offline|Live authentication and links unverified|
|Relevance, normalization and deduplication|evidence.prepare and apply_labels|ID, fingerprint, invalid dates and rejected ads|Pass|Semantic quality unmeasured|
|Enough ads or broaden twice|graph.route and broaden|Zero and two-ad samples, three windows|Pass|API failures short-circuit|
|Large batches and extraction|graph.analyse|231 postings in 12 batches|Pass offline|No parallel Send or live throughput measurement|
|Demand, freshness and employers|report.build_brief|Known counts and recency fixtures|Pass|Ads only|
|Pay, median, IQR, coverage|evidence.normalize and report|Hourly, monthly, annual, missing, reversed, foreign, predicted, known quartiles|Pass|Market currency and annual default are assumptions|
|Normalized skill counts|evidence.skill|Duplicate Postgres aliases and absent skill|Pass|Limited aliases and snippets|
|Evidence, confidence and outlook|models.Brief and report|Invalid ID rejection, confidence rules and three outlooks|Pass|Heuristic thresholds|
|Summary, recommendations, notes, JSON and Markdown|report, samples.py|Generate and inspect both fixture runs|Pass offline|Live Austin pay sample has only three ranges|
|Malformed output, failures and injection|graph.ask, providers.messages, evidence|Invalid output, disallowed tool payload and malicious excerpt tests|Pass for controls|No guarantee against semantic manipulation|
|React dashboard|web.py, frontend/src|Static assets, NDJSON, approval, clarification, token replay rejection, cancellation, validation|Pass offline|Desktop screenshots reviewed, mobile unverified|
|Compiled React interactions|frontend/dist|Local DOM harness with demo API packets, clarification, skill drill-down and activity|Pass offline|No real network in harness|
|Streamlit fallback|app.py|Streamlit AppTest, metrics and two download controls|Pass|No manual browser layout audit|
|Setup, docs, secrets, CI|README, .gitignore, .github/workflows|Local Ruff, pytest, pip check and ignore check|Pass locally|See Actions for hosted status|
|Two sample runs|samples/demo and samples.py|Clear and paused, history, Markdown and JSON|Two complete demo exports and a live Austin export|Bengaluru live overview only|
|One-page write-up|docs/WRITEUP.md|Reviewed sections|Complete|Markdown pagination depends on renderer|
|Public repository, walkthrough|Git history, docs/WALKTHROUGH.md|Local preparation|Pending|Recording is separate|
|Optional deployment and memory|.streamlit/config.toml|Local app test|Local only|No hosted link, persistent preferences or fallback model|

## Live acceptance check

Run the live samples command in the README with the local environment configured. Confirm that the first run skips clarification, the second records a real question and answer, and both outputs say LIVE. Check a few links, employer names, dates and job titles against the source. Trace one finding by ID. Recompute the pay midpoint median if any usable ranges exist. Verify that low coverage and sparse results are flagged. Record the observed counts and any issues before sharing. Do not retry a quota error automatically.
