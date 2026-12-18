import { FormEvent, useEffect, useState } from "react";
import { api, Resource, timezone } from "../api/client";
import { CrisisScreen } from "../components/Crisis";
import { shortDay, streak } from "../lib/time";

type Note = { id: string; text: string; created_at: string };
const BLOOMS = ["🌸", "🌱", "💜", "🌙", "🌻", "✨"];

export function Gratitude() {
  const [notes, setNotes] = useState<Note[]>([]);
  const [text, setText] = useState("");
  const [open, setOpen] = useState("");
  const [crisis, setCrisis] = useState<Resource[] | null>(null);
  const [error, setError] = useState("");

  const load = () => api<Note[]>(`/keepsakes?kind=gratitude&tz=${encodeURIComponent(timezone)}`)
    .then(setNotes).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  async function save(event: FormEvent) {
    event.preventDefault();
    try {
      const res = await api<{ crisis: boolean; resources: Resource[] }>("/keepsakes", "POST", { kind: "gratitude", text });
      if (res.crisis) setCrisis(res.resources);
      setText(""); setError("");
      await load();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  async function remove(id: string) {
    if (!window.confirm("Delete this note? This cannot be undone.")) return;
    await api(`/keepsakes/${id}`, "DELETE").catch((e) => setError(e.message));
    await load();
  }

  const week = notes.filter((n) => Date.now() - Date.parse(n.created_at) < 7 * 86_400_000).length;

  return (
    <>
      <h1>🌱 Gratitude Wall</h1>
      <p className="muted">{notes.length} moments you've collected</p>
      <div className="trio">
        <span><strong>{notes.length}</strong>Total</span>
        <span><strong>{week}</strong>This week</span>
        <span><strong>{streak(notes) || "—"}</strong>Streak</span>
      </div>
      <form className="card" onSubmit={save}>
        <textarea aria-label="Something you are grateful for" rows={2} maxLength={1000} required
          value={text} onChange={(e) => setText(e.target.value)} placeholder="Today I'm grateful for…" />
        {error && <p className="error" role="alert">{error}</p>}
        <button>Add to wall</button>
      </form>
      <div className="wall">
        {notes.map((n, i) => (
          <section className={`card tint${i % 5}`} key={n.id}>
            <button className="link keepsake" aria-expanded={open === n.id} onClick={() => setOpen(open === n.id ? "" : n.id)}>
              <span className="big">{BLOOMS[i % BLOOMS.length]}</span>{n.text}
              <small className="muted">{shortDay(n.created_at)}</small>
            </button>
            {open === n.id && <button className="link danger" onClick={() => remove(n.id)}>Delete</button>}
          </section>
        ))}
      </div>
      {crisis && <CrisisScreen resources={crisis} onClose={() => setCrisis(null)} />}
    </>
  );
}
