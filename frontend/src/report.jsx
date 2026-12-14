import React, { useState } from "react";
import {
  BriefcaseBusiness,
  CalendarDays,
  Building2,
  Banknote,
  ArrowUpRight,
  MapPin,
  ArrowDownToLine,
  X,
  Search,
  ChevronRight,
  Radar,
  FileJson,
  FileText,
  ExternalLink,
} from "lucide-react";

const money = (x, c) =>
  x == null
    ? "Unavailable"
    : x.toLocaleString(c === "INR" ? "en-IN" : "en-US", {
        style: "currency",
        currency: c,
        maximumFractionDigits: 2,
        minimumFractionDigits: 0,
      });
const pct = (x, n) => (n ? Math.round((x / n) * 100) + "%" : "—");
const day = (d) =>
  new Date(d + "T00:00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
function save(text, type, name) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function Exports({ result }) {
  const [open, set] = useState(false);
  const base =
    "talentscout-" +
    result.brief.mode.split(" ")[0].toLowerCase() +
    "-" +
    result.as_of;
  return (
    <div
      className="exports"
      onKeyDown={(e) => e.key === "Escape" && set(false)}
    >
      <button
        className="secondary"
        aria-expanded={open}
        onClick={() => set(!open)}
      >
        <ArrowDownToLine /> Export brief
      </button>
      {open && (
        <>
          <button
            className="dismiss"
            aria-label="Close export options"
            onClick={() => set(false)}
          />
          <div className="menu">
            <button
              onClick={() => {
                save(result.markdown, "text/markdown", base + ".md");
                set(false);
              }}
            >
              <FileText />
              Markdown
            </button>
            <button
              onClick={() => {
                save(
                  JSON.stringify(result.brief, null, 2),
                  "application/json",
                  base + ".json",
                );
                set(false);
              }}
            >
              <FileJson />
              JSON evidence
            </button>
          </div>
        </>
      )}
    </div>
  );
}
const ads = (n) => (n === 1 ? "ad" : "ads");
function Pay({ b }) {
  const { metrics: m, evidence } = b;
  const vals = evidence.filter((x) => x.annual != null).map((x) => x.annual);
  const lo = Math.min(...vals),
    hi = Math.max(...vals);
  const size =
    hi === lo ? 1 : Math.min(12, Math.ceil(Math.sqrt(vals.length) * 1.8));
  const step = (hi - lo) / size || 1;
  const bins = Array.from(
    { length: size },
    (_, i) =>
      vals.filter((v) => Math.min(size - 1, Math.floor((v - lo) / step)) === i)
        .length,
  );
  const fmt = (x) => money(x, m.currency);
  const range = m.iqr;
  return (
    <section className="card pay">
      <div className="row">
        <h3>Annual compensation</h3>
        <small>{m.currency} / year</small>
      </div>
      <div className="price">
        {fmt(m.median)}{" "}
        <small>
          {vals.length === 1
            ? "single reported midpoint"
            : vals.length
              ? "median"
              : ""}
        </small>
      </div>
      {vals.length < 4 && (
        <p className="warn">
          Insufficient pay evidence.{" "}
          {vals.length === 1
            ? "One posting cannot establish a market benchmark."
            : "At least four comparable ranges are needed for a band."}
        </p>
      )}
      {vals.length >= 4 && hi > lo && (
        <>
          <div
            className="hist"
            aria-label="Distribution of annual pay midpoints"
          >
            {bins.map((n, i) => (
              <div className="bucket" key={i} tabIndex={0}>
                <span
                  style={{ height: (n / Math.max(...bins)) * 100 + "%" }}
                  className={
                    !range ||
                    lo + (i + 1) * step < range[0] ||
                    lo + i * step > range[1]
                      ? "pale"
                      : ""
                  }
                />
                <em>
                  {fmt(lo + i * step)} –{" "}
                  {fmt(Math.min(hi, lo + (i + 1) * step))} · {n} {ads(n)}
                </em>
              </div>
            ))}
          </div>
          <div className="row axis">
            <small>{fmt(lo)}</small>
            <small>{fmt(hi)}</small>
          </div>
        </>
      )}
      <div className="band">
        <span>Middle 50%</span>
        <b>{range ? range.map(fmt).join(" – ") : "Insufficient data"}</b>
      </div>
      <small>
        {m.usable} comparable {m.usable === 1 ? "range" : "ranges"} ·{" "}
        {m.predicted} predicted excluded
      </small>
    </section>
  );
}
function Ranking({ title, items, n, employers = false, explore }) {
  return (
    <section className="card ranking">
      <div className="row">
        <h3>{title}</h3>
        <small>Postings</small>
      </div>
      {Object.keys(items).length === 0 && <p>Insufficient evidence.</p>}
      {Object.entries(items).map(([name, count], i) => (
        <button
          key={name}
          className={"rank " + (employers ? "company" : "")}
          onClick={() => explore({ [employers ? "employer" : "skill"]: name })}
        >
          {employers && (
            <span className={"initial c" + (i % 4)}>
              {name.replace(/^Example /, "").slice(0, 1)}
            </span>
          )}
          <span className="truncate">{name}</span>
          <span className="track">
            <span style={{ width: pct(count, n) }} />
          </span>
          <b>{count}</b>
          <small>{pct(count, n)}</small>
        </button>
      ))}
    </section>
  );
}
export function Overview({ result, explore }) {
  const b = result.brief,
    m = b.metrics,
    r = b.recommendations;
  return (
    <>
      <div className="heading">
        <div>
          <h2>{b.request.role}</h2>
          <div className="sub">
            <MapPin />
            {b.request.location}, {b.request.country.toUpperCase()} <i />{" "}
            {day(result.as_of)} <i />{" "}
            {b.mode === "LIVE" ? "Adzuna sample" : "Synthetic sample"}
          </div>
        </div>
        <Exports result={result} />
      </div>
      <div className="metrics">
        {[
          [
            BriefcaseBusiness,
            "Relevant postings",
            m.relevant,
            "of " + result.counts.retrieved + " retrieved",
            {},
          ],
          [
            CalendarDays,
            "Last 7 days",
            m.recent,
            "of " + m.dated + " dated " + ads(m.dated),
            { recent: true },
          ],
          [
            Building2,
            "Hiring employers",
            m.employer_count,
            "distinct names",
            { known: true },
          ],
          [
            Banknote,
            "Salary disclosure",
            m.coverage == null ? "—" : m.coverage + "%",
            m.disclosed + " " + ads(m.disclosed) + " with pay",
            { paid: true },
          ],
        ].map(([Icon, title, value, hint, filter], i) => (
          <button
            className="card metric"
            key={title}
            onClick={() => explore(filter)}
          >
            <div className="label">
              <span className={"icon c" + i}>
                <Icon />
              </span>
              {title}
              <ArrowUpRight className="jump" />
            </div>
            <div className="value">
              {value}
              <small>{hint}</small>
            </div>
          </button>
        ))}
      </div>
      <div className="grid">
        <Ranking
          title="Most requested skills"
          n={m.relevant}
          items={m.skills}
          explore={explore}
        />
        <Pay b={b} />
        <Ranking
          title="Top employers"
          employers
          n={m.relevant}
          items={m.employers}
          explore={explore}
        />
        <section className="card outlook">
          <div className="label">
            <Radar /> Hiring outlook
          </div>
          <h2>{b.outlook}</h2>
          <p>{b.reason}</p>
          <hr />
          <b>{r.title}</b>
          <p>{r.advice}</p>
          <div className="chips">
            {r.skills.map((k) => (
              <span key={k}>{k}</span>
            ))}
          </div>
          <p>
            Suggested band ·{" "}
            {r.salary_band
              ? r.salary_band.map((x) => money(x, m.currency)).join(" – ")
              : "Withheld until more pay data is available"}
          </p>
        </section>
      </div>
      <section className="card findings">
        <h3>Evidence & confidence</h3>
        <p>{b.summary}</p>
        {b.insights.map((v, i) => (
          <button key={i} onClick={() => explore({ finding: i })}>
            <span className={"tag " + v.confidence}>{v.confidence}</span>
            <span>{v.finding}</span>
            <small>
              {v.count} {ads(v.count)}
            </small>
            <ChevronRight />
          </button>
        ))}
        <details>
          <summary>How to read these findings</summary>
          <p>
            High requires at least 50 ads and 70% coverage. Medium requires 10
            and 30%. Other findings and incomplete runs are Low.
          </p>
          {b.notes.assumptions.map((t) => (
            <p key={t}>{t}</p>
          ))}
        </details>
      </section>
    </>
  );
}
export function Evidence({ result, filter, explore }) {
  const [q, set] = useState("");
  const b = result.brief;
  const finding = b.insights[filter.finding];
  const label =
    finding?.finding ||
    filter.skill ||
    filter.employer ||
    (filter.recent
      ? "Last 7 days"
      : filter.known
        ? "Named employers"
        : filter.paid
          ? "Reported pay"
          : "");
  const records = b.evidence.filter(
    (p) =>
      (!finding || finding.ids.includes(p.id)) &&
      (!filter.skill || p.skills.includes(filter.skill)) &&
      (!filter.employer || p.employer === filter.employer) &&
      (!filter.recent ||
        (p.date &&
          Date.parse(result.as_of) - Date.parse(p.date) < 7 * 86400000)) &&
      (!filter.known || p.employer !== "Unknown") &&
      (!filter.paid ||
        (p.pay_source === "reported" && (p.salary_min || p.salary_max))) &&
      [p.title, p.id, p.employer, p.location, ...p.skills, p.excerpt]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  return (
    <>
      <div className="heading">
        <div>
          <h2>Evidence explorer</h2>
          <p>
            {records.length} of {b.evidence.length} postings · {b.request.role}{" "}
            in {b.request.location}
          </p>
        </div>
        <Exports result={result} />
      </div>
      <section className="card records">
        <label className="search">
          <Search />
          <input
            placeholder="Filter by employer, skill or posting ID"
            value={q}
            onChange={(e) => set(e.target.value)}
          />
        </label>
        {label && (
          <button className="filter" onClick={() => explore({})}>
            {label} <X />
          </button>
        )}
        {records.length === 0 && <p>No matching postings.</p>}
        {records.map((p) => (
          <details key={p.id}>
            <summary>
              <span>
                <b>{p.title}</b>
                <small>
                  {p.employer} · {p.location}
                </small>
              </span>
              <span>
                {p.annual != null
                  ? money(p.annual, p.currency)
                  : p.pay_source === "predicted"
                    ? "Predicted"
                    : "Unavailable"}
                <small>{p.date || "Undated"}</small>
              </span>
              <ChevronRight />
            </summary>
            <p>{p.excerpt || "No description provided."}</p>
            <div className="chips">
              {p.skills.map((s) => (
                <span key={s}>{s}</span>
              ))}
            </div>
            <p>
              Pay source · {p.pay_source} · {p.currency} {p.salary_min ?? "—"}{" "}
              to {p.salary_max ?? "—"} / {p.period}
            </p>
            <small>
              ID {p.id} · Search {p.query}
            </small>
            {p.url && (
              <a target="_blank" rel="noopener noreferrer" href={p.url}>
                View on Adzuna <ExternalLink />
              </a>
            )}
          </details>
        ))}
      </section>
    </>
  );
}
export function Activity({ events, result, busy }) {
  const c = result?.counts || events.at(-1) || {};
  return (
    <section className="card activity">
      <div className="row">
        <h3>Agent activity</h3>
        <span className="tag Medium">
          {busy
            ? "Running"
            : result?.pause
              ? "Awaiting input"
              : result?.status || "Idle"}
        </span>
      </div>
      <div className="chips">
        {[
          "api",
          "model",
          "retrieved",
          "duplicates",
          "rejected",
          "analysed",
          "relevant",
          "retries",
          "invalid",
          "unclassified",
        ].map((k) => (
          <span key={k}>
            {k === "api"
              ? "Adzuna calls"
              : k === "model"
                ? "Model attempts"
                : k}{" "}
            <b>{c[k] ?? 0}</b>
          </span>
        ))}
      </div>
      {result?.raw && <p>Request · {result.raw}</p>}
      {result?.history.map((a, i) => (
        <p key={i}>
          {a.questions.join(" ")}
          <br />
          <b>{a.answer}</b>
        </p>
      ))}
      {events.map((e, i) => (
        <div className="event" key={i}>
          <b>{e.node}</b>
          <span>{e.detail}</span>
          <small>{e.ms} ms</small>
        </div>
      ))}
      <p>
        Times are measured from the start of each node. Human waiting time is
        excluded.
      </p>
      {result?.brief?.notes.assumptions.map((t) => (
        <small key={t}>{t} </small>
      ))}
    </section>
  );
}
