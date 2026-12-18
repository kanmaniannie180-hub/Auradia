import { useEffect, useState } from "react";
import { api, timezone } from "../api/client";

type Item = { id: string; title: string; url: string; summary?: string; reason?: string; helpful?: boolean | null };
type Reflection = {
  status: string; source?: string; summary?: string; questions?: string[];
  resources?: Item[]; evidence_entry_ids?: string[];
};

export function WeeklyReflection() {
  const [result, setResult] = useState<Reflection | null>(null);
  const [error, setError] = useState("");

  return (
    <section className="card">
      <h2>Weekly reflection</h2>
      {!result && (
        <button onClick={() => api<Reflection>(`/reflections?tz=${encodeURIComponent(timezone)}`, "POST")
          .then(setResult).catch((e) => setError(e.message))}>Reflect on my week</button>
      )}
      {error && <p className="error">{error}</p>}
      {result?.status === "insufficient_data" && <p>Not enough entries yet for a reflection.</p>}
      {result?.status === "ok" && (
        <>
          <p>{result.summary}</p>
          <ul>{result.questions?.map((q) => <li key={q}>{q}</li>)}</ul>
          <p className="muted small">
            Based on {result.evidence_entry_ids?.length} entries.{" "}
            {result.source === "llm" ? "Worded by an AI model, numbers checked." : "Written from a template."}
          </p>
        </>
      )}
    </section>
  );
}

export function Recommendations() {
  const [items, setItems] = useState<Item[]>([]);
  const load = () => api<Item[]>("/recommendations").then(setItems).catch(() => setItems([]));
  useEffect(() => { load(); }, []);

  const send = (id: string, action: string) =>
    api(`/recommendations/${id}/feedback`, "POST", { action }).then(load);

  if (!items.length) return null;
  return (
    <>
      <h2>Reading for you</h2>
      {items.map((r) => (
        <section className="card" key={r.id}>
          <a href={r.url} target="_blank" rel="noreferrer"><strong>{r.title}</strong></a>
          <p>{r.summary}</p>
          <p className="muted small">{r.reason}</p>
          <div className="tags">
            <button className="tag" aria-pressed={r.helpful === true}
              onClick={() => send(r.id, "helpful")}>Helpful</button>
            <button className="tag" onClick={() => send(r.id, "not_helpful")}>Not helpful</button>
            <button className="tag" onClick={() => send(r.id, "dismiss")}>Do not show again</button>
          </div>
        </section>
      ))}
    </>
  );
}
