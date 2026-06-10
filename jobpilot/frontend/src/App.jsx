import { useEffect, useState } from "react";
import { api } from "./api.js";

const csv = (s) => s.split(",").map((x) => x.trim()).filter(Boolean);
const join = (a) => (a || []).join(", ");

const STATUS_TABS = [
  { key: "new", label: "New" },
  { key: "tailored", label: "Tailored" },
  { key: "applied", label: "Applied" },
  { key: "dismissed", label: "Dismissed" },
];

export default function App() {
  const [health, setHealth] = useState(null);
  const [profile, setProfile] = useState(null);
  const [tab, setTab] = useState("new");
  const [matches, setMatches] = useState([]);
  const [ingesting, setIngesting] = useState(false);
  const [notice, setNotice] = useState("");

  // Load health + first profile on mount.
  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
    api.listProfiles().then((ps) => ps[0] && setProfile(ps[0])).catch(() => {});
  }, []);

  useEffect(() => {
    if (profile) loadMatches(profile.id, tab);
  }, [profile?.id, tab]);

  function loadMatches(pid, status) {
    api.listMatches(pid, status).then(setMatches).catch((e) => setNotice(String(e)));
  }

  async function runSearch() {
    if (!profile) return;
    setIngesting(true);
    setNotice("Searching boards and scoring against your resume…");
    try {
      const r = await api.ingest(profile.id);
      setNotice(`Fetched ${r.fetched} · scored ${r.scored} · kept ${r.kept} new matches.`);
      setTab("new");
      loadMatches(profile.id, "new");
    } catch (e) {
      setNotice("Ingest failed: " + e.message);
    } finally {
      setIngesting(false);
    }
  }

  return (
    <div className="shell">
      <header className="masthead">
        <div className="brand">
          <span className="kicker">candidate-side · human in the loop</span>
          <h1>JobPilot<span className="dot">.</span></h1>
        </div>
        <div className="status-strip">
          <SourceLights health={health} />
          <button className="btn primary" disabled={!profile || ingesting} onClick={runSearch}>
            {ingesting ? "Searching…" : "Run job search"}
          </button>
        </div>
      </header>

      {notice && <div className="notice">{notice}</div>}

      <main className="layout">
        <section className="panel profile-panel">
          <ProfileForm profile={profile} onSaved={setProfile} />
        </section>

        <section className="panel queue-panel">
          <nav className="tabs">
            {STATUS_TABS.map((t) => (
              <button
                key={t.key}
                className={"tab" + (tab === t.key ? " active" : "")}
                onClick={() => setTab(t.key)}
              >
                {t.label}
              </button>
            ))}
          </nav>

          {!profile && <Empty>Create a profile to start matching.</Empty>}
          {profile && matches.length === 0 && (
            <Empty>No {tab} matches yet. Hit “Run job search”.</Empty>
          )}

          <div className="queue">
            {matches.map((m) => (
              <MatchCard
                key={m.id}
                match={m}
                onChange={() => loadMatches(profile.id, tab)}
              />
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}

function SourceLights({ health }) {
  if (!health) return <span className="lights muted">connecting…</span>;
  const all = ["adzuna", "usajobs", "themuse"];
  return (
    <span className="lights">
      {all.map((s) => (
        <span key={s} className={"light " + (health.enabled_sources?.includes(s) ? "on" : "off")}>
          {s}
        </span>
      ))}
      <span className={"light " + (health.llm_configured ? "on" : "off")}>llm</span>
    </span>
  );
}

function ProfileForm({ profile, onSaved }) {
  const [f, setF] = useState({
    full_name: "", email: "", headline: "", resume_text: "",
    skills: "", locations: "", keywords: "", remote_only: false, min_salary: "",
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (profile) {
      setF({
        full_name: profile.full_name || "",
        email: profile.email || "",
        headline: profile.headline || "",
        resume_text: profile.resume_text || "",
        skills: join(profile.skills),
        locations: join(profile.locations),
        keywords: join(profile.keywords),
        remote_only: !!profile.remote_only,
        min_salary: profile.min_salary || "",
      });
    }
  }, [profile?.id]);

  const set = (k) => (e) => {
    const v = e.target.type === "checkbox" ? e.target.checked : e.target.value;
    setF((s) => ({ ...s, [k]: v }));
  };

  async function save() {
    setSaving(true);
    const body = {
      full_name: f.full_name,
      email: f.email || null,
      headline: f.headline || null,
      resume_text: f.resume_text,
      skills: csv(f.skills),
      locations: csv(f.locations),
      keywords: csv(f.keywords),
      remote_only: f.remote_only,
      min_salary: f.min_salary ? Number(f.min_salary) : null,
    };
    try {
      const saved = profile
        ? await api.updateProfile(profile.id, body)
        : await api.createProfile(body);
      onSaved(saved);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="form">
      <h2 className="panel-title">Your profile</h2>
      <label>Name<input value={f.full_name} onChange={set("full_name")} /></label>
      <label>Headline<input value={f.headline} onChange={set("headline")}
        placeholder="Senior Data Engineer" /></label>
      <label>Email<input value={f.email} onChange={set("email")} /></label>
      <label>Search keywords (comma-sep)
        <input value={f.keywords} onChange={set("keywords")}
          placeholder="python, sql, data engineer" /></label>
      <label>Skills (comma-sep, used for scoring)
        <input value={f.skills} onChange={set("skills")}
          placeholder="Python, SQL, Airflow, dbt" /></label>
      <label>Locations (comma-sep)
        <input value={f.locations} onChange={set("locations")}
          placeholder="Chicago, Remote" /></label>
      <div className="row">
        <label className="check">
          <input type="checkbox" checked={f.remote_only} onChange={set("remote_only")} />
          Remote only
        </label>
        <label className="grow">Min salary
          <input type="number" value={f.min_salary} onChange={set("min_salary")} /></label>
      </div>
      <label>Master resume (plain text)
        <textarea rows={12} value={f.resume_text} onChange={set("resume_text")}
          placeholder="Paste your full resume here…" /></label>
      <button className="btn primary block" disabled={saving} onClick={save}>
        {saving ? "Saving…" : profile ? "Update profile" : "Create profile"}
      </button>
    </div>
  );
}

function MatchCard({ match, onChange }) {
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);
  const j = match.job;

  async function doTailor() {
    setBusy(true);
    try { await api.tailor(match.id); onChange(); setOpen(true); }
    finally { setBusy(false); }
  }
  async function mark(status) {
    setBusy(true);
    try { await api.setStatus(match.id, status); onChange(); }
    finally { setBusy(false); }
  }

  return (
    <article className="card">
      <div className="card-head">
        <div className="score" data-band={band(match.score)}>{match.score}</div>
        <div className="title-wrap">
          <h3>{j.title}</h3>
          <p className="meta">
            {j.company || "—"} · {j.location || "—"} · <span className="src">{j.source}</span>
            {j.salary_min ? ` · $${j.salary_min.toLocaleString()}+` : ""}
          </p>
        </div>
      </div>

      {match.rationale && <p className="rationale">{match.rationale}</p>}

      <div className="card-actions">
        <button className="btn" disabled={busy} onClick={doTailor}>
          {match.tailored_resume ? "Re-tailor" : "Tailor docs"}
        </button>
        {(match.tailored_resume || match.cover_letter) && (
          <button className="btn ghost" onClick={() => setOpen((o) => !o)}>
            {open ? "Hide docs" : "View docs"}
          </button>
        )}
        <a className="btn link" href={j.apply_url} target="_blank" rel="noreferrer"
           onClick={() => mark("applied")}>
          Open posting ↗
        </a>
        <span className="spacer" />
        {match.status !== "applied" && (
          <button className="btn quiet" disabled={busy} onClick={() => mark("applied")}>
            Mark applied
          </button>
        )}
        {match.status !== "dismissed" && (
          <button className="btn quiet" disabled={busy} onClick={() => mark("dismissed")}>
            Dismiss
          </button>
        )}
      </div>

      {open && (
        <div className="docs">
          <DocBlock label="Tailored resume" text={match.tailored_resume} />
          <DocBlock label="Cover letter" text={match.cover_letter} />
        </div>
      )}
    </article>
  );
}

function DocBlock({ label, text }) {
  if (!text) return null;
  return (
    <div className="doc">
      <div className="doc-head">
        <span>{label}</span>
        <button className="btn tiny" onClick={() => navigator.clipboard.writeText(text)}>copy</button>
      </div>
      <pre>{text}</pre>
    </div>
  );
}

const band = (s) => (s >= 80 ? "high" : s >= 60 ? "mid" : "low");
const Empty = ({ children }) => <div className="empty">{children}</div>;
