import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, Entry, Insight, timezone } from "../api/client";
import { EntryCard } from "../components/EntryCard";
import { MoodChart } from "../components/MoodChart";
import { Universe } from "../components/Universe";
import { FEELINGS, look } from "../lib/feelings";

const RANGES = [["Week", 7], ["Month", 30], ["3 Months", 90], ["All", 36500]] as const;
const DAY = 86_400_000;

/** Invented check-ins so an empty map can be previewed. Never saved. */
const SAMPLE: Entry[] = Array.from({ length: 28 }, (_, i) => {
  const feeling = ["calm", "happy", "stressed", "neutral", "anxious", "grateful", "tired"][(i * 3) % 7];
  return {
    id: `sample-${i}`, text: "Sample check-in", feeling, intensity: 2 + (i % 4), activities: [], emotions: [],
    mood: { calm: 4, happy: 5, stressed: 2, neutral: 3, anxious: 2, grateful: 5, tired: 2 }[feeling]!,
    created_at: new Date(Date.now() - i * DAY * 0.8).toISOString(),
  };
});

function summary(entries: Entry[]) {
  const counts: Record<string, number> = {};
  entries.forEach((e) => { counts[look(e).name] = (counts[look(e).name] ?? 0) + 1; });
  const top = Object.entries(counts).sort((a, b) => b[1] - a[1])[0][0];
  const intensity = entries.reduce((sum, e) => sum + (e.intensity ?? 3), 0) / entries.length;
  const steady = entries.slice(1).filter((e, i) => Math.abs(e.mood - entries[i].mood) <= 1).length;
  return { top, intensity, stability: entries.length > 1 ? Math.round((100 * steady) / (entries.length - 1)) : null };
}

function Density({ entries }: { entries: Entry[] }) {
  const days = Array.from({ length: 14 }, (_, i) => new Date(Date.now() - (13 - i) * DAY));
  return (
    <section className="card">
      <small className="label">14-DAY MOOD DENSITY</small>
      <div className="density">
        {days.map((d, i) => {
          const found = entries.filter((e) => new Date(e.created_at).toDateString() === d.toDateString());
          return (
            <span key={i} title={`${d.toLocaleDateString()}: ${found.map((e) => look(e).label).join(", ") || "nothing"}`}>
              <i style={found[0] ? { background: look(found[0]).color, scale: `${Math.min(1.25, 0.85 + found.length * 0.15)}` } : undefined} />
              <small>{i === 13 ? "T" : d.getDate()}</small>
            </span>
          );
        })}
      </div>
    </section>
  );
}

export function MoodMap() {
  const [entries, setEntries] = useState<Entry[] | null>(null);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [note, setNote] = useState("");
  const [tab, setTab] = useState<"timeline" | "insights">("timeline");
  const [days, setDays] = useState(30);
  const [filter, setFilter] = useState("");
  const [sample, setSample] = useState(false);
  const [error, setError] = useState("");

  function load() {
    api<Entry[]>("/entries?limit=200").then(setEntries).catch((e) => setError(e.message));
    api<{ insights: Insight[] }>(`/insights?tz=${encodeURIComponent(timezone)}`)
      .then((r) => { setInsights(r.insights); setNote(r.insights.length ? "" : "Patterns appear after a few more check-ins."); })
      .catch((e) => setNote(e.message));
  }
  useEffect(load, []);

  async function remove(id: string) {
    if (!window.confirm("Delete this entry? This cannot be undone.")) return;
    await api(`/entries/${id}`, "DELETE").catch((e) => setError(e.message));
    load();
  }

  const source = sample ? SAMPLE : entries ?? [];
  const shown = source.filter((e) =>
    Date.now() - Date.parse(e.created_at) <= days * DAY && (!filter || look(e).name === filter));
  const stats = shown.length ? summary(shown) : null;

  return (
    <>
      <div className="segment">
        <button aria-pressed={tab === "timeline"} onClick={() => setTab("timeline")}>🗺️ Timeline</button>
        <button aria-pressed={tab === "insights"} onClick={() => setTab("insights")}>💡 Insights</button>
      </div>
      <h1>🗺️ Emotional Map</h1>
      <p className="muted">Your living emotional history</p>
      <div className="segment">
        {RANGES.map(([label, n]) => (
          <button key={label} aria-pressed={days === n} onClick={() => setDays(n)}>{label}</button>
        ))}
      </div>
      <div className="chips">
        {Object.entries(FEELINGS).map(([name, f]) => (
          <button key={name} className="tag" aria-pressed={filter === name}
            onClick={() => setFilter(filter === name ? "" : name)}>{f.emoji} {name}</button>
        ))}
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {sample && (
        <p className="card small">You are looking at invented sample data. It is not saved.{" "}
          <button className="link" onClick={() => setSample(false)}>Hide sample</button></p>
      )}
      {entries && shown.length === 0 && (
        <div className="empty"><span>🗺️</span><strong>No emotional data here yet</strong>
          <p className="muted small">Tap + to log a feeling, or widen the filters.</p>
          {entries.length === 0 && <button onClick={() => setSample(true)}>Preview with sample data</button>}
        </div>
      )}

      {tab === "insights" && stats && (
        <>
          <div className="trio">
            <span><strong>{FEELINGS[stats.top].emoji} {stats.top}</strong>Top mood</span>
            <span><strong>{stats.intensity.toFixed(1)}/5</strong>Avg intensity</span>
            <span title="How often your mood moved one step or less between check-ins">
              <strong>{stats.stability === null ? "–" : `${stats.stability}%`}</strong>Stability</span>
          </div>
          <Density entries={source} />
          <p className="muted small">Stability is how often your mood moved one step or less between check-ins.</p>
          {!sample && (
            <>
              <small className="label">PATTERN INSIGHTS</small>
              {note && <p className="muted">{note} <Link to="/settings">Settings</Link></p>}
              {insights.map((i) => <Link key={i.key} to="/insights" className="card pattern">{i.text}</Link>)}
            </>
          )}
        </>
      )}

      {tab === "timeline" && (
        <>
          <MoodChart entries={shown} />
          <Universe entries={shown} />
          {shown.slice(0, 30).map((e) => <EntryCard key={e.id} entry={e} onDelete={sample ? undefined : () => remove(e.id)} />)}
        </>
      )}
    </>
  );
}
