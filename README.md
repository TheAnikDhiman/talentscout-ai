# TalentScout AI

**From hiring requests to evidence-backed talent intelligence.**

[![Offline quality checks](https://github.com/TheAnikDhiman/talentscout-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/TheAnikDhiman/talentscout-ai/actions/workflows/ci.yml)
![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB)
![React 19](https://img.shields.io/badge/React-19-087EA4)
![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-006B57)

TalentScout AI helps a recruiter decide which skills to emphasize, which employers are hiring and whether enough advertised pay data exists to suggest a salary band. It turns a plain-language request into a market brief with links to supporting job ads.

[Bengaluru brief](samples/live/clear/brief.md) · [Austin brief](samples/live/ambiguous/brief.md) · [Technical write-up](docs/WRITEUP.md) · [Architecture](docs/ARCHITECTURE.md) · [Evaluation](docs/EVALUATION.md)

## Two live searches

| Role and market | Retrieved | Relevant | Employers | Posted in the last 7 days | Pay disclosed |
|---|---:|---:|---:|---:|---:|
| [Data Analyst · Bengaluru](samples/live/clear/brief.md) | 74 | 31 | 26 | 17 | 1 of 31 (3.2%) |
| [Software Engineer · Austin](samples/live/ambiguous/brief.md) | 50 | 25 | 14 | 25 | 3 of 25 (12%) |

Vacancy and salary data from [The Adzuna API](https://www.adzuna.co.uk/), collected on 14 December 2026. These are samples of advertised demand. Neither run reached the four comparable pay ranges needed for a suggested band.

### Clear request · Bengaluru

The recruiter asked for a Data Analyst in Bengaluru, India. The agent skipped clarification and broadened the search once, from Data Analyst over 30 days to Business Intelligence Analyst over 60 days. Business intelligence appeared in 11 of the 31 retained postings.

<details>
<summary><strong>View the live dashboard screenshot</strong></summary>

The original dashboard shows the raw extraction. The published brief removes job titles from skills and flags the single reported pay midpoint as insufficient for benchmarking.

![TalentScout AI dashboard for Bengaluru showing 31 relevant ads, 26 employers and 3.2% pay disclosure](docs/dashboard.png)

</details>

### Ambiguous request · Austin

> **Recruiter** — Engineer in Texas
>
> **Agent** — What type of engineering specialty are you hiring for? Which city in Texas is the position located in?
>
> **Recruiter** — Software Engineer in Austin, open to all seniority levels and work arrangements.

On 14 December 2026, the approved search used **one Adzuna request**. The agent evaluated 50 ads, retained 25 and identified 14 named employers. All 25 retained ads were dated within the previous seven calendar days.

Only **3 of 25** ads had comparable non-predicted pay. Their median annual midpoint was **$109,000**. The agent excluded 22 predictions and withheld the recommended salary band because fewer than four ranges qualified.

Inspect the [clarification history](samples/live/ambiguous/clarification.json) and [JSON evidence](samples/live/ambiguous/brief.json). The public copy omits description excerpts and applies the updated job-title filter to the saved results.

## Run locally

Python 3.11 and Git are sufficient. The React production build ships with the repository. Demo mode needs no API credentials.

### Windows PowerShell

```powershell
git clone https://github.com/TheAnikDhiman/talentscout-ai.git
cd talentscout-ai
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe web.py
```

### macOS or Linux

```bash
git clone https://github.com/TheAnikDhiman/talentscout-ai.git
cd talentscout-ai
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python web.py
```

Open [127.0.0.1:8000](http://127.0.0.1:8000). The first report uses labelled synthetic data. To try the full workflow without spending credits, open the sliders, enable **Review plan before search**, enter **Engineer in Texas** and click **Run research**. Answer **Software Engineer in Austin**, then approve the plan.

- **Overview** shows demand, employers, skills, pay and the reasoning behind the outlook.
- **Evidence** opens the ads behind a metric, skill or confidence finding.
- **Agent activity** shows real graph events, queries, per-node timings, retries and rejected ads.
- **Export brief** downloads Markdown or JSON. Save the files before refreshing. The last five reports live only in browser memory.

## Connect live providers

Create a local `.env` beside `web.py` using [.env.example](.env.example). Keep existing credentials if configured. Restart the server after editing.

| Variable | Purpose |
|---|---|
| `GOOGLE_API_KEY` | [Gemini API key](https://aistudio.google.com/apikey) |
| `GEMINI_MODEL` | Defaults to `gemini-3.5-flash-lite` |
| `ADZUNA_APP_ID` | [Adzuna application ID](https://developer.adzuna.com/) |
| `ADZUNA_APP_KEY` | Key for the same Adzuna application |

Select **Live** and review the plan before approval. Gemini receives the hiring request and job snippets. Adzuna receives the approved search parameters. Avoid personal applicant data. Live failures are reported explicitly. No synthetic results are substituted.

| Target ads | Minimum relevant ads | Maximum Adzuna calls |
|---:|---:|---:|
| 30 | 20 | 3 |
| 100 | 80 | 4 |
| 250 | 200 | 7 |

The target determines how many 50-ad pages to request. The final count can exceed the target. Gemini calls are separate. Check your quota before running live searches. Supported markets are India, the US, the UK, Canada, Australia, Germany and France.

## How the agent works

```mermaid
flowchart TD
    A[Interpret request] -->|Ambiguous| B[Ask recruiter]
    B -->|Resume same thread| A
    A -->|Unresolved after two rounds| Z[Stop]
    A -->|Clear| C[Plan search]
    C -->|Review enabled| D[Review plan]
    D -->|Cancel| Z
    D -->|Approve| E[Call search tool]
    C -->|Automatic| E
    E --> F[Normalize and deduplicate]
    F --> G[Review batches of 20]
    G -->|Too few and budget remains| H[Broaden search]
    H --> E
    G -->|Enough or budget exhausted| I[Validate and export brief]
```

[LangGraph](talentscout/graph.py) checkpoints each run under a unique thread ID. A clarification or approval calls `interrupt()`. The server issues a single-use token and resumes the same graph with `Command(resume=...)`. Tokens expire after 30 minutes.

[Gemini and LangChain](talentscout/providers.py) interpret requests, propose titles, choose a permitted `@tool` call, assess relevance and extract skills. Search windows expand from 30 to 60 to 90 days. The tool accepts only approved combinations and uses a fixed Adzuna endpoint. Rate limits stop further collection and preserve earlier results.

[Python](talentscout/evidence.py) verifies returned IDs, normalizes aliases such as Postgres and PostgreSQL, and counts each skill once per ad. The [brief renderer](talentscout/report.py) computes pay statistics and attaches supporting IDs to each finding. [Pydantic models](talentscout/models.py) validate structured outputs.

## Sample runs

| Request | Input path | Artifacts |
|---|---|---|
| Data Analyst in Bengaluru | Clear, synthetic | [Brief](samples/demo/clear/brief.md) · [JSON](samples/demo/clear/brief.json) · [History](samples/demo/clear/clarification.json) |
| Engineer in Texas | Clarification, synthetic | [Brief](samples/demo/ambiguous/brief.md) · [JSON](samples/demo/ambiguous/brief.json) · [History](samples/demo/ambiguous/clarification.json) |
| Engineer in Texas | Clarification, live | [Brief](samples/live/ambiguous/brief.md) · [JSON](samples/live/ambiguous/brief.json) · [History](samples/live/ambiguous/clarification.json) |
| Data Analyst in Bengaluru | Clear, live | [Brief](samples/live/clear/brief.md) · [JSON](samples/live/clear/brief.json) · [History](samples/live/clear/clarification.json) |

Both live samples include the final brief, supporting posting IDs, source links, execution events and clarification history. The clear request has an empty history. Description excerpts are omitted from the public copies. See [offline preparation](docs/EVALUATION.md#live-sample-audit) and [Adzuna’s terms](https://developer.adzuna.com/docs/terms_of_service) before reusing the data.

## Reproduce and maintain

With the virtual environment activated, run the following commands from the project root.

```bash
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python samples.py
```

The offline suite covers pauses, isolation, a 231-ad workload, salary units, malformed responses, tool restrictions and the dashboard API. CI uses mocked providers. No live keys are required.

- `python samples.py --live` requests two new live runs, with a combined cap of six Adzuna calls. It writes to the ignored `private/live/` directory.
- `python import_run.py path/to/export.json` audits a saved JSON export and rebuilds the report offline. Use an empty destination for each scenario.
- To modify the frontend, install Node.js 22 or newer. Run `npm install` and `npm run build` inside `frontend/`. Commit both the source and the production bundle.
- The optional Streamlit interface runs with `python -m streamlit run app.py`.

## Interpretation and limitations

- Ads measure visible demand. Candidate availability and time to hire require separate evidence. The outlook is a heuristic.
- Adzuna returns [description snippets](https://developer.adzuna.com/docs/search). Skill counts may miss requirements. Reposted ads and staffing agencies can distort employer counts.
- Pay disclosure uses the provider's non-predicted flag as a proxy. Annual pay defaults to the market currency. Hourly values use 2,080 hours per year. No exchange rates are applied.
- Confidence measures support within the sample. See the [thresholds and assumptions](docs/ARCHITECTURE.md#measurement).
- The local server uses one process and in-memory checkpoints. Restarting loses paused runs. Public hosting would require authentication, durable state and shared spending controls.

Built by [Anik Dhiman](https://github.com/TheAnikDhiman).
