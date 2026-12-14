import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  Layers3,
  Activity as Pulse,
  ArrowRight,
  SlidersHorizontal,
  Search,
  Check,
  LoaderCircle,
  ArrowUpRight,
  Compass,
  ShieldCheck,
  History,
} from "lucide-react";
import { Overview, Evidence, Activity } from "./report";
import "./style.css";

const examples = [
  "Software Engineer in Austin",
  "Data Analyst in Bengaluru",
  "Engineer in Texas",
];
const tabs = [
  ["Overview", LayoutDashboard],
  ["Evidence", Layers3],
  ["Agent activity", Pulse],
];
function Pause({ pause, send }) {
  const [answer, set] = useState("");
  const p = pause.plan;
  return (
    <section className="card pause">
      <h3>{p ? "Approve search plan" : "A little more context"}</h3>
      {p ? (
        <>
          <p>{p.titles.join(" · ")}</p>
          <p>
            {p.location}, {p.country.toUpperCase()} · {p.windows.join(" → ")}{" "}
            days · Target {p.target} · Minimum {p.minimum} · Up to {p.call_cap}{" "}
            requests in live mode
          </p>
          <div className="actions">
            <button className="primary" onClick={() => send(true)}>
              <Check /> Approve search
            </button>
            <button className="secondary" onClick={() => send(false)}>
              Cancel
            </button>
          </div>
        </>
      ) : (
        <>
          {pause.questions.map((q) => (
            <p key={q}>{q}</p>
          ))}
          <form
            className="actions"
            onSubmit={(e) => {
              e.preventDefault();
              if (answer.trim()) send(answer);
            }}
          >
            <input
              autoFocus
              maxLength={500}
              placeholder="Enter your answer"
              value={answer}
              onChange={(e) => set(e.target.value)}
            />
            <button className="primary" disabled={!answer.trim()}>
              Continue <ArrowRight />
            </button>
          </form>
        </>
      )}
    </section>
  );
}
function App() {
  const [mode, setMode] = useState("demo"),
    [query, setQuery] = useState(examples[0]),
    [target, setTarget] = useState(30),
    [approve, setApprove] = useState(false);
  const [tab, setTab] = useState(0),
    [filter, setFilter] = useState({}),
    [settings, show] = useState(false);
  const [result, setResult] = useState(null),
    [events, setEvents] = useState([]),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const [history, setHistory] = useState([]),
    [past, setPast] = useState(false);
  const input = useRef(null);
  function reset() {
    setResult(null);
    setTab(0);
    setEvents([]);
    setError("");
    setFilter({});
    setPast(false);
  }
  function switchMode(m) {
    if (m === mode) return;
    reset();
    setMode(m);
    setApprove(m === "live");
    show(m === "live");
  }
  async function run(answer) {
    if (busy) return;
    const continuing = answer !== undefined;
    const body = continuing
      ? { token: result.token, answer }
      : { query, mode, target, approve };
    if (!continuing) reset();
    setTab(0);
    setBusy(true);
    setError("");
    setResult(null);
    show(false);
    try {
      const resp = await fetch("/api/" + (continuing ? "resume" : "start"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!resp.ok) throw new Error();
      const reader = resp.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "",
        donePacket = false;
      for (;;) {
        const chunk = await reader.read();
        if (chunk.done) break;
        buffer += chunk.value;
        const lines = buffer.split("\n");
        buffer = lines.pop();
        for (const line of lines) {
          if (!line) continue;
          const packet = JSON.parse(line);
          if (packet.error) {
            setError(packet.error);
            return;
          }
          if (packet.event) setEvents((prev) => [...prev, packet.event]);
          if (packet.result) {
            const data = packet.result;
            donePacket = true;
            setResult(data);
            setEvents(data.events);
            if (data.brief) setHistory((prev) => [data, ...prev].slice(0, 5));
          }
        }
      }
      if (!donePacket) throw new Error();
    } catch {
      setError(
        "Connection interrupted. Check that python web.py is running and start a new search.",
      );
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    run();
  }, []);
  function explore(f) {
    setFilter(f);
    setTab(1);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  const demo = mode === "demo",
    paused = result?.pause;
  const cap = Math.ceil(target / 50) + 2;
  const current = events.at(-1);
  return (
    <>
      <header>
        <div className="wrap nav">
          <button className="brand" onClick={() => setTab(0)}>
            <span>
              <Compass />
            </span>
            TalentScout <strong>AI</strong>
          </button>
          <nav>
            {tabs.map(([name, Icon], i) => (
              <button
                key={name}
                className={i === tab ? "active" : ""}
                disabled={i === 1 && !result?.brief}
                onClick={() => setTab(i)}
              >
                <Icon />
                {name}
              </button>
            ))}
          </nav>
          <div className="tools">
            <div className="exports">
              <button
                className="square"
                title="Recent reports"
                aria-label="Recent reports"
                disabled={busy}
                onClick={() => setPast(!past)}
              >
                <History />
              </button>
              {past && (
                <>
                  <button
                    className="dismiss"
                    aria-label="Close reports"
                    onClick={() => setPast(false)}
                  />
                  <div className="menu history">
                    <b>Recent reports</b>
                    {history.length === 0 && <p>No reports yet.</p>}
                    {history.map((r, i) => (
                      <button
                        key={i}
                        onClick={() => {
                          const live = r.brief.mode === "LIVE";
                          reset();
                          setMode(live ? "live" : "demo");
                          setApprove(live);
                          setQuery(r.raw);
                          setTarget(r.plan.target);
                          setResult(r);
                          setEvents(r.events);
                          show(false);
                        }}
                      >
                        {r.request.role} · {r.request.location}
                        <small>{r.brief.mode}</small>
                      </button>
                    ))}
                    <button
                      onClick={() => {
                        setHistory([]);
                        setPast(false);
                      }}
                    >
                      Clear history
                    </button>
                  </div>
                </>
              )}
            </div>
            <span className="avatar" title="Anik Dhiman">
              AD
            </span>
          </div>
        </div>
      </header>
      <main className="wrap">
        <div className="row intro">
          <h1>Market intelligence</h1>
          <div className="switch">
            {["demo", "live"].map((m) => (
              <button
                key={m}
                disabled={busy}
                aria-pressed={mode === m}
                onClick={() => switchMode(m)}
              >
                {m === "demo" ? "Demo" : "Live"}
              </button>
            ))}
          </div>
        </div>
        <div className="composer">
          <form
            className="query"
            onSubmit={(e) => {
              e.preventDefault();
              if (query.trim()) run();
            }}
          >
            <Search />
            <input
              ref={input}
              aria-label="Hiring request"
              maxLength={800}
              disabled={busy}
              value={query}
              placeholder="Enter a role, location and any hiring constraints"
              onChange={(e) => setQuery(e.target.value)}
            />
            <button
              type="button"
              aria-label="Search settings"
              title="Search settings"
              aria-expanded={settings}
              className="square"
              disabled={busy}
              onClick={() => show(!settings)}
            >
              <SlidersHorizontal />
            </button>
            <button className="primary" disabled={busy || !query.trim()}>
              {busy ? (
                <>
                  <LoaderCircle className="spin" /> Running
                </>
              ) : (
                <>
                  Run research <ArrowRight />
                </>
              )}
            </button>
          </form>
          {settings && (
            <div className="prefs">
              <label>
                <input
                  type="checkbox"
                  checked={approve}
                  onChange={(e) => setApprove(e.target.checked)}
                />{" "}
                Review plan before search
              </label>
              {!demo && (
                <label>
                  Target{" "}
                  <select
                    value={target}
                    onChange={(e) => setTarget(Number(e.target.value))}
                  >
                    {[30, 100, 250].map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                  </select>
                </label>
              )}
              <small>
                {demo
                  ? "Demo supports the two example roles and cities."
                  : "Markets · IN, US, GB, CA, AU, DE, FR. Request and job snippets are sent to Gemini."}
              </small>
            </div>
          )}
        </div>
        <div className="hints">
          <div>
            Try{" "}
            {examples.slice(1).map((x) => (
              <button
                key={x}
                disabled={busy}
                onClick={() => {
                  setQuery(x);
                  input.current?.focus();
                }}
              >
                {x} <ArrowUpRight />
              </button>
            ))}
          </div>
          <span className={demo ? "demo" : "live"}>
            {demo
              ? "Synthetic data · No API calls"
              : "Live data · Up to " + cap + " Adzuna calls"}
          </span>
        </div>
        {error && (
          <p role="alert" className="warn">
            {error}
          </p>
        )}
        {result?.warnings.map((w, i) => (
          <p key={i} className="warn">
            {w}
          </p>
        ))}
        {busy && (
          <section className="card progress" aria-live="polite">
            <div>
              <LoaderCircle className="spin" />
              <b>{current?.node || "Starting"}</b> {current?.detail}
            </div>
            <small>
              {current?.retrieved || 0} retrieved · {current?.relevant || 0}{" "}
              relevant · {current?.api || 0} Adzuna calls
            </small>
          </section>
        )}
        {paused && <Pause key={result.token} pause={paused} send={run} />}
        {result?.status === "cancelled" && (
          <p>Search cancelled. No posting requests were made.</p>
        )}
        {tab === 2 || busy ? (
          <Activity events={events} result={result} busy={busy} />
        ) : result?.brief ? (
          tab === 1 ? (
            <Evidence result={result} filter={filter} explore={explore} />
          ) : (
            <Overview result={result} explore={explore} />
          )
        ) : (
          !paused &&
          !error &&
          !result && (
            <section className="card empty">
              <ShieldCheck />
              <h2>{demo ? "Explore an example" : "Ready for live research"}</h2>
              <p>
                {demo
                  ? "Run a sample request above."
                  : "Review your request and search budget above. No live calls have been made for this search."}
              </p>
            </section>
          )
        )}
        <footer>
          <span>TalentScout AI · Anik Dhiman</span>
          <span>Postings measure employer demand, not candidate supply.</span>
        </footer>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
