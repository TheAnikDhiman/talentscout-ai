# Architecture and evidence rules

## React client and local API

React posts a validated request to /api/start. Starlette streams newline-delimited JSON event packets from the synchronous graph iterator, then a result with the brief or pause. The browser never supplies graph state or credentials. A random single-use token references each paused graph. /api/resume consumes it under a lock and passes the stored thread configuration back to LangGraph. A second pause gets a new token. Tokens expire after 30 minutes, with lazy cleanup and a 32-entry limit. Four concurrent execution streams are allowed. Use one local process bound to loopback. This is a private dashboard without public authentication.

Completed reports stay in browser memory, with at most five reports accessible through history. Both interfaces share the same graph and exports. The initial React sample uses the demo provider even if live credentials are present. Changing the mode does not make a live request.

## Graph

```mermaid
flowchart TD
  A[Interpret] -->|Missing details| B[Clarify]
  B -->|Resume| A
  A -->|Resolved| C[Plan]
  A -->|Two unresolved rounds| Z[Stop]
  C -->|Review enabled| D[Approve]
  D -->|Decline| Z
  D -->|Accept| E[Fetch]
  C -->|Automatic| E
  E --> F[Analyse batches]
  F -->|Thin sample and budget left| G[Broaden]
  G --> E
  F -->|Enough, partial or exhausted| H[Brief]
```

Interrupt nodes only request input and return updates. LangGraph replays the node on resume, so network calls belong in separate nodes. A new UUID and in-memory checkpointer isolate each new run. The app passes Command with the same config on both pauses. Events use the custom stream writer, and the final state retains elapsed milliseconds within each node. User waiting time is excluded.

## State fields

| Field | Meaning |
|---|---|
|raw, as_of|Original prompt and UTC calendar date|
|history, request|Question groups with answers and validated interpretation|
|approval, plan|Review toggle and allowed titles, country, city, dates, thresholds and cap|
|status, warnings|Routing state and sanitized limitations|
|searches, seen|Executed arguments and accumulated ID, URL and content keys|
|pending, rows|Unclassified candidates and accepted normalized evidence|
|counts, events|Counters and timestamp offsets for the live trace|
|model_name, brief|Configured model label and validated export|

## Trust boundary

```mermaid
flowchart TD
  P[Approved plan] --> L[Gemini tool call]
  L --> V{Exact allowed arguments?}
  V -->|No| R[Retry once or stop]
  V -->|Yes| T[LangChain search_jobs]
  T --> J[Fixed Adzuna endpoint]
  J --> N[Normalize and deduplicate]
  N --> B[Tool-free model batches]
  B --> S[Check IDs and literal skills]
  S --> M[Compute statistics]
  M --> O[Select focus and draft advice]
  O --> Q[Validate brief]
```

The model selects a query from permitted combinations. Each round uses the next 30, 60 or 90 day window and prefers unused titles. Only one validated tool invocation per round. HTTPX sends credentials only to the fixed HTTPS endpoint, disables redirects and uses connect/read limits. Tool records contain no URL query credentials. Model output never controls a network destination. A job description can bias extraction but has no tool privileges. Batch size is 20 and excerpts are limited to 900 characters. Sequential batches avoid request bursts. Invalid IDs, missing rows and duplicate labels invalidate a whole batch. Two failures stop further classification and mark unclassified rows. The final prose combines model-selected findings and a constrained action sentence with deterministic facts.

## Measurement

Each normalized row has a source ID or content hash, search index and optional sanitized link. Reject out-of-window or future known dates. Undated ads remain eligible. Deduplicate by source ID, sanitized URL or identical employer, title, location and excerpt where available. Distinct jobs with identical copy may collapse. Employer counts use the displayed name and omit unknowns.

Retrieved equals duplicates plus invalid plus analysed plus unclassified. Analysed equals rejected plus relevant. Each skill counts once per posting after literal matching and alias mapping. Seven-day recency includes today and the previous six days. Skills and employer rankings show up to ten entries each.

Disclosure counts non-predicted ads with at least one positive bound. Only same-market, ordered, complete ranges enter the median. Annualize hourly by 2,080 or monthly by 12. Discard unknown periods and implausible annual midpoints outside 1,000 to one billion. The band uses inclusive 25th and 75th percentiles of midpoints when at least four values exist. Small samples remain sensitive to outliers. A midpoint represents advertised pay, not accepted offers.

Confidence measures support within this sample. High needs at least 50 supporting ads and 70% coverage. Medium needs 10 and 30%. Otherwise Low. Incomplete collection forces Low. These thresholds penalize thin or narrowly supported findings. They are heuristics, not statistical intervals.

Demand proxy rules run in order. Below 20 ads, below three named employers or partial data gives a provisional Competitive label. At least 30 recent ads and 15 employers gives Hard to fill. Fewer than four recent ads, at most five employers and complete dates gives Favourable. Otherwise Competitive. Larger search budgets can change this proxy. Validate it with applicant conversion and time-to-fill before operational use.
