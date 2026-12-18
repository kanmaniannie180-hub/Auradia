import { FormEvent, useEffect, useState } from "react";
import { api, Entry, Resource } from "../api/client";
import { CrisisScreen } from "../components/Crisis";
import { EntryCard } from "../components/EntryCard";
import { FEELINGS } from "../lib/feelings";
import { Universe } from "../components/Universe";

const ACTIVITIES = ["work", "study", "sleep", "family", "friends", "health", "money", "exercise", "hobbies"];

export function Journal() {
  const [entries, setEntries] = useState<Entry[] | null>(null);
  const [text, setText] = useState("");
  const [feeling, setFeeling] = useState("");
  const [intensity, setIntensity] = useState(3);
  const [tags, setTags] = useState<string[]>([]);
  const [crisis, setCrisis] = useState<Resource[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () => api<Entry[]>("/entries?limit=200").then(setEntries).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api<{ crisis: boolean; resources: Resource[] }>(
        "/entries", "POST", { text, feeling, intensity, activities: tags });
      if (res.crisis) setCrisis(res.resources);
      setText(""); setTags([]); setFeeling(""); setIntensity(3);
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: string) {
    if (!window.confirm("Delete this entry? This cannot be undone.")) return;
    await api(`/entries/${id}`, "DELETE").catch((e) => setError(e.message));
    await load();
  }

  return (
    <>
      <header className="hero">
        <h1>How are you feeling right now?</h1>
        <p>Tap what feels closest to you</p>
      </header>
      <form className="card" onSubmit={save}>
        <div className="moodpick">
          {Object.entries(FEELINGS).map(([name, f]) => (
            <button type="button" key={name} aria-pressed={feeling === name}
              style={{ ["--c" as string]: f.color }} onClick={() => setFeeling(name)}>
              <span className="orb">{f.emoji}</span>
              <small>{name}</small>
            </button>
          ))}
        </div>
        {feeling && (
          <label>How strong is it? {["Barely", "Mildly", "Quite", "Very", "Deeply"][intensity - 1]}
            <input type="range" min={1} max={5} value={intensity}
              onChange={(e) => setIntensity(Number(e.target.value))} />
          </label>
        )}
        <textarea aria-label="Journal entry" placeholder="What's behind this feeling? (optional)"
          maxLength={5000} rows={4} value={text} onChange={(e) => setText(e.target.value)} />
        <div className="tags">
          {ACTIVITIES.map((a) => (
            <button type="button" key={a} className="tag" aria-pressed={tags.includes(a)}
              onClick={() => setTags(tags.includes(a) ? tags.filter((t) => t !== a) : [...tags, a])}>
              {a}
            </button>
          ))}
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy || !feeling}>{busy ? "Saving…" : "Save entry"}</button>
      </form>

      <Universe entries={entries ?? []} />

      <h2>Your entries</h2>
      {entries?.length === 0 && <p className="muted">Nothing here yet. Your first entry will show up here.</p>}
      {entries?.slice(0, 20).map((e) => <EntryCard key={e.id} entry={e} onDelete={() => remove(e.id)} />)}
      {crisis && <CrisisScreen resources={crisis} onClose={() => setCrisis(null)} />}
    </>
  );
}
