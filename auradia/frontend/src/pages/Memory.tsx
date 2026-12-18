import { useEffect, useState } from "react";
import { api, timezone } from "../api/client";

type Memory = { id: string; value: string; kind: string; source_entry_ids: string[] };
type Proposal = { key: string; value: string };
const tz = encodeURIComponent(timezone);

export function MemoryPage() {
  const [memories, setMemories] = useState<Memory[]>([]);
  const [proposals, setProposals] = useState<Proposal[]>([]);
  const [value, setValue] = useState("");
  const [error, setError] = useState("");

  async function load() {
    setMemories(await api<Memory[]>("/memories"));
    // Suggestions also need analysis consent; the ledger works without them.
    setProposals(await api<Proposal[]>(`/memories/proposals?tz=${tz}`).catch(() => []));
  }
  const run = (action: () => Promise<unknown>) =>
    action().then(load).then(() => setError("")).catch((e: Error) => setError(e.message));
  useEffect(() => { run(async () => {}); }, []);

  return (
    <>
      <h1>Memory</h1>
      <p className="muted">Everything Auradia remembers about you. You can change or delete any of it.</p>
      {error && <p className="card error" role="alert">{error}</p>}
      <form className="card" onSubmit={(e) => {
        e.preventDefault();
        run(async () => { await api("/memories", "POST", { value }); setValue(""); });
      }}>
        <label>Add something to remember
          <input value={value} maxLength={300} required onChange={(e) => setValue(e.target.value)} />
        </label>
        <button>Remember this</button>
      </form>
      {proposals.length > 0 && <h2>Suggested, not saved</h2>}
      {proposals.map((p) => (
        <section className="card" key={p.key}>
          <p>{p.value}</p>
          <button className="secondary"
            onClick={() => run(() => api(`/memories/proposals?tz=${tz}`, "POST", { key: p.key }))}>
            Approve
          </button>
        </section>
      ))}
      <h2>Saved</h2>
      {memories.length === 0 && <p className="muted">Nothing saved.</p>}
      {memories.map((m) => (
        <section className="card" key={m.id}>
          <p>{m.value}</p>
          <p className="muted small">
            {m.kind === "note" ? "Added by you" : `From ${m.source_entry_ids.length} entries`}
          </p>
          <button className="link" onClick={() => {
            const next = window.prompt("Edit memory", m.value)?.trim();
            if (next) run(() => api(`/memories/${m.id}`, "PATCH", { value: next }));
          }}>Edit</button>{" "}
          <button className="link danger"
            onClick={() => run(() => api(`/memories/${m.id}`, "DELETE"))}>Delete</button>
        </section>
      ))}
    </>
  );
}
