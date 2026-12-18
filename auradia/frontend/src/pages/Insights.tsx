import { useEffect, useState } from "react";
import { api, ApiError, Entry, Insight, timezone } from "../api/client";
import { Recommendations, WeeklyReflection } from "../components/Guide";
import { EntryCard } from "../components/EntryCard";
import { MoodChart } from "../components/MoodChart";

const TITLES = { trend: "Mood trend", theme: "Recurring theme", helpful_activity: "Often appears together",
  time_of_day: "Time of day",
  weekend: "Weekends", weekday: "Day of the week" };

function Card({ insight }: { insight: Insight }) {
  const [evidence, setEvidence] = useState<Entry[] | null>(null);
  const [error, setError] = useState("");
  const tz = encodeURIComponent(timezone);

  async function toggle() {
    if (evidence) return setEvidence(null);
    try {
      setEvidence(await api<Entry[]>(`/insights/${encodeURIComponent(insight.key)}/evidence?tz=${tz}`));
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <section className="card">
      <h2>{TITLES[insight.type]}</h2>
      <p>{insight.text}</p>
      <p className="muted small">Based on {insight.n} entries, {insight.window}.</p>
      <button className="link" aria-expanded={!!evidence} onClick={toggle}>
        {evidence ? "Hide the entries" : "Why am I seeing this?"}
      </button>
      {error && <p className="error">{error}</p>}
      {evidence?.map((e) => <EntryCard key={e.id} entry={e} />)}
    </section>
  );
}

export function Insights() {
  const [insights, setInsights] = useState<Insight[] | null>(null);
  const [entries, setEntries] = useState<Entry[]>([]);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    api<{ insights: Insight[] }>(`/insights?tz=${encodeURIComponent(timezone)}`)
      .then((r) => setInsights(r.insights)).catch(setError);
    api<Entry[]>("/entries?limit=200").then(setEntries).catch(setError);
  }, []);

  return (
    <>
      <h1>Insights</h1>
      {error && <p className="card" role="alert">{error.message}</p>}
      {!error && !insights && <p className="muted">Loading…</p>}
      {insights && <MoodChart entries={entries} />}
      {insights?.length === 0 && (
        <p className="card">Not enough entries yet. A pattern needs a few entries spread across
          different days before it is worth showing.</p>
      )}
      {insights?.map((i) => <Card key={i.key} insight={i} />)}
      {!!insights?.length && <WeeklyReflection />}
      {insights && <Recommendations />}
    </>
  );
}
