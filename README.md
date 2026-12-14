# TalentScout AI

From hiring requests to evidence-backed talent intelligence.

**Anik Dhiman** · Python 3.11 · LangGraph · Gemini · Adzuna · React

A recruiter can refine a hiring request, inspect the proposed search, follow actual tool events and trace each finding to the postings behind it. Export a client-facing Markdown brief or the full JSON evidence record.

## Run on Windows

Extract the project into a fresh folder. Open that folder in VS Code. Use the terminal in the directory containing web.py. The commands use an explicit interpreter, so PowerShell script activation is unnecessary.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe web.py
```

If the Python launcher cannot find 3.11, select the installed interpreter in VS Code or use `& "$HOME\AppData\Local\Programs\Python\Python311\python.exe" -m venv .venv`. For an existing compatible environment skip creation. On Linux use python3.11 and .venv/bin/python. Open [127.0.0.1:8000](http://127.0.0.1:8000). Stop with Ctrl+C. The React production bundle is included. No Node installation or separate dev server is needed. The original Streamlit interface remains available via `python -m streamlit run app.py`.

### Dashboard

The first page runs an offline Software Engineer sample automatically. Use **Run research** to start another request. The sliders button controls plan review and live budgets. Click a metric, employer, skill or confidence row to inspect its evidence. **Agent activity** shows the real event trace and **Export brief** downloads Markdown or JSON. The history icon stores up to five completed runs in the current page's memory. Reloading clears that history.

For frontend development, use Node 22+ in frontend, then run `npm install` and `npm run build`. Refresh the Python-served page. Source is in frontend/src. Keep frontend/dist in Git for one-command startup. The server uses Starlette for streaming responses and Uvicorn for local HTTP. Both were already installed by the original environment.

### Demo first

No keys required. Select **Engineer in Texas**, click **Run research** and answer **Software Engineer in Austin**. Try the clear Bengaluru example next. Fixtures cover these two role families and cities only. Demo uses real graph execution with deterministic substitutes for both providers. Its employers, ad counts and pay are invented for testing.

### Live research

Place your existing .env beside app.py. The four variable names appear in [.env.example](.env.example). GOOGLE_API_KEY, ADZUNA_APP_ID and ADZUNA_APP_KEY are required. GEMINI_MODEL defaults to gemini-3.5-flash-lite. Other legacy search variables are ignored. Never put keys into the request box, code, screenshots or issues.

Select **Live**, keep the target at 30 and review the title variants, geography and request cap before approving. Cancel and edit the request to change scope. Live sends request details to Gemini, search parameters to Adzuna and job excerpts to Gemini. Avoid personal or confidential information. No synthetic fallback exists in live mode.

| Target | Minimum relevant | Maximum Adzuna calls |
|---:|---:|---:|
|30|20|3|
|100|80|4|
|250|200|7|

The target guides pagination. A full page can exceed the target. Each run is independently capped. Gemini usage is separate and depends on batch count and retries. Check your available quota and billing settings before starting. A 429 stops fetching. A model failure retries once at application level. Look at Run notes before interpreting partial results.

## Reproduce and review

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe samples.py
# Optional live capture, up to six Adzuna requests across both examples
.\.venv\Scripts\python.exe samples.py --live
```

The offline command refreshes [clear](samples/demo/clear/brief.md) and [ambiguous](samples/demo/ambiguous/brief.md) samples. The live command writes samples/live/clear and samples/live/ambiguous separately. Each contains brief.json, brief.md and clarification.json. The script stops on a failed or partial run. Review files and source redistribution terms before sharing. Never relabel a fixture as live.

## Evidence and limitations

- Supported markets are India, US, UK, Canada, Australia, Germany and France. Search location follows Adzuna matching. Inspect suburbs, multi-location ads and workplace requirements manually.
- Counts describe retrieved ads. Syndication, agency names, short snippets, stale ads and relevance errors affect results. The API returns snippets [as described in the search documentation](https://developer.adzuna.com/docs/search).
- Pay uses provider non-predicted flags as a disclosure proxy. Missing flags do not qualify. Currency and annual period default to market conventions. No exchange rates or candidate supply estimates. See [methodology](docs/ARCHITECTURE.md).
- The React server keeps up to 32 paused runs in memory with a 30-minute resume window. A reload loses the browser handle. Restarting discards all checkpoints. For private deployment use Python 3.11, requirements.txt, a single web.py process and environment secrets. Keep the service private until authentication, global spend controls and a data retention policy are in place. This repo has no hosted endpoint.
- Direct dependency versions are pinned. The CI workflow reruns offline checks on Python 3.11. No production accuracy or live latency claim is implied.

[Architecture and routing](docs/ARCHITECTURE.md) · [Evaluation](docs/EVALUATION.md) · [Technical write-up](docs/WRITEUP.md) · [Walkthrough](docs/WALKTHROUGH.md)
