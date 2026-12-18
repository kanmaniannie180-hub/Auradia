import { ChangeEvent, FormEvent, useEffect, useState } from "react";
import { api, Resource, timezone } from "../api/client";
import { CrisisScreen } from "../components/Crisis";
import { FEELINGS } from "../lib/feelings";
import { smallPhoto, useRecorder } from "../lib/media";
import { ago, shortDay } from "../lib/time";

type Item = {
  id: string; text: string | null; locked: boolean; opens_on: string; created_at: string;
  title?: string; feeling?: string; tags?: string[]; image?: string; audio?: string;
  reflection?: string; opened_at?: string;
};
type State = "locked" | "ready" | "opened";
const TAGS = ["Growth", "Gratitude", "Stress", "Milestone", "Hope", "Healing", "Letting Go", "Reflection"];
const PRESETS = [["1 Week", 7], ["30 Days", 30], ["3 Months", 91], ["6 Months", 182], ["1 Year", 365]] as const;
const BADGE = { locked: "🔒", ready: "🔓", opened: "✨" };
const state = (i: Item): State => (i.locked ? "locked" : i.opened_at ? "opened" : "ready");
const inDays = (n: number) => new Date(Date.now() + n * 86_400_000).toLocaleDateString("en-CA");
const tz = encodeURIComponent(timezone);

function Creator({ onClose, onSaved }: { onClose: () => void; onSaved: (help: Resource[] | null) => void }) {
  const [form, setForm] = useState({ title: "", text: "", feeling: "", opens_on: "", tags: [] as string[], image: "", audio: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (part: Partial<typeof form>) => setForm((f) => ({ ...f, ...part }));
  const voice = useRecorder((audio) => set({ audio }));

  async function photo(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) await smallPhoto(file).then((image) => set({ image })).catch(() => setError("That picture could not be read"));
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    try {
      const res = await api<{ crisis: boolean; resources: Resource[] }>("/keepsakes", "POST", {
        kind: "capsule", ...form, feeling: form.feeling || null, image: form.image || null, audio: form.audio || null,
      });
      onSaved(res.crisis ? res.resources : null);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-label="Seal a memory">
      <form className="card" onSubmit={save}>
        <header className="between"><h2>Seal a Memory</h2><button type="button" className="link" onClick={onClose}>✕ Close</button></header>
        <label>Title (optional)<input maxLength={80} value={form.title} onChange={(e) => set({ title: e.target.value })} placeholder="Before my first day…" /></label>
        <label>Write to your future self
          <textarea rows={4} required maxLength={1000} value={form.text} onChange={(e) => set({ text: e.target.value })} placeholder="Dear future me…" /></label>
        <small className="label">CURRENT FEELING</small>
        <div className="tags">
          {Object.entries(FEELINGS).map(([name, f]) => (
            <button type="button" key={name} className="tag" aria-pressed={form.feeling === name} onClick={() => set({ feeling: name })}>{f.emoji} {name}</button>
          ))}
        </div>
        <small className="label">TAG THIS MEMORY</small>
        <div className="tags">
          {TAGS.map((t) => (
            <button type="button" key={t} className="tag" aria-pressed={form.tags.includes(t)}
              onClick={() => set({ tags: form.tags.includes(t) ? form.tags.filter((x) => x !== t) : [...form.tags, t] })}>{t}</button>
          ))}
        </div>
        <label>Add a picture (optional)<input type="file" accept="image/*" onChange={photo} /></label>
        {form.image && <img className="shot" src={form.image} alt="Chosen" />}
        <small className="label">VOICE MEMORY (OPTIONAL, UP TO 30 SECONDS)</small>
        <button type="button" className="secondary" onClick={() => voice.recording ? voice.stop() : voice.start().catch(() => setError("Microphone not available"))}>
          {voice.recording ? "⏹ Stop" : "🎙️ Record"}</button>
        {form.audio && <audio controls src={form.audio} />}
        <small className="label">UNLOCK ON</small>
        <div className="tags">
          {PRESETS.map(([label, n]) => (
            <button type="button" key={label} className="tag" aria-pressed={form.opens_on === inDays(n)} onClick={() => set({ opens_on: inDays(n) })}>{label}</button>
          ))}
        </div>
        <input type="date" aria-label="Opening date" required min={inDays(1)} value={form.opens_on} onChange={(e) => set({ opens_on: e.target.value })} />
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy || voice.recording}>🔒 Seal Memory</button>
      </form>
    </div>
  );
}

function Detail({ item, onClose, onSaved, onDelete }: {
  item: Item; onClose: () => void; onSaved: (i: Item, help: Resource[] | null) => void; onDelete: () => void;
}) {
  const [reflection, setReflection] = useState(item.reflection ?? "");
  const [error, setError] = useState("");
  const daysLeft = Math.ceil((Date.parse(`${item.opens_on}T00:00:00`) - Date.now()) / 86_400_000);
  const feel = item.feeling ? FEELINGS[item.feeling] : null;

  async function send(text: string) {
    try {
      const res = await api<{ item: Item; crisis: boolean; resources: Resource[] }>(`/keepsakes/${item.id}/open?tz=${tz}`, "POST", { reflection: text });
      onSaved(res.item, res.crisis ? res.resources : null);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => { if (state(item) === "ready") send(""); }, []);

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-label="Time capsule">
      <div className="card">
        <header className="between"><strong>✨ A memory from your past</strong><button className="link" onClick={onClose}>✕ Close</button></header>
        <p className="muted small">You wrote this {ago(item.created_at)}{item.title ? ` · ${item.title}` : ""}</p>
        {feel && <p>{feel.emoji} Feeling {item.feeling}</p>}
        {item.locked ? (
          <>
            <p className="blurred" aria-hidden="true">Your words are waiting here for you</p>
            <p><strong>Not yet.</strong> {daysLeft} day(s) to go. Opens {shortDay(item.opens_on)}.</p>
          </>
        ) : (
          <>
            <small className="label">THEN YOU WROTE…</small>
            <p className="card">{item.text}</p>
            {item.image && <img className="shot" src={item.image} alt="Saved with this memory" />}
            {item.audio && <audio controls src={item.audio} />}
            <small className="label">NOW YOU REFLECT…</small>
            <textarea aria-label="Reflection" rows={3} maxLength={1000} value={reflection} onChange={(e) => setReflection(e.target.value)}
              placeholder="How do you feel now compared to then?" />
            <button disabled={!reflection.trim() || reflection === item.reflection} onClick={() => send(reflection)}>
              {reflection && reflection === item.reflection ? "Saved ✓" : "Save reflection ✨"}</button>
          </>
        )}
        <div className="tags">{item.tags?.map((t) => <span key={t} className="tag">{t}</span>)}</div>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="link danger" onClick={onDelete}>Delete this capsule</button>
      </div>
    </div>
  );
}

export function Capsule() {
  const [items, setItems] = useState<Item[]>([]);
  const [filter, setFilter] = useState<State | "all">("all");
  const [creating, setCreating] = useState(false);
  const [open, setOpen] = useState<Item | null>(null);
  const [crisis, setCrisis] = useState<Resource[] | null>(null);

  const load = () => api<Item[]>(`/keepsakes?kind=capsule&tz=${tz}`).then(setItems).catch(() => {});
  useEffect(() => { load(); }, []);

  const count = (s: State) => items.filter((i) => state(i) === s).length;
  async function remove(id: string) {
    if (!window.confirm("Delete this capsule? This cannot be undone.")) return;
    await api(`/keepsakes/${id}`, "DELETE").catch(() => {});
    setOpen(null);
    await load();
  }

  return (
    <>
      <h1>⏳ Time Capsule</h1>
      <p className="muted">Your emotional vault across time</p>
      <div className="trio">
        {(["locked", "ready", "opened"] as const).map((s) => (
          <span key={s}><em>{BADGE[s]}</em><strong>{count(s)}</strong>{s}</span>
        ))}
      </div>
      <button className="begin" onClick={() => setCreating(true)}>＋ Seal a new memory</button>
      <div className="segment">
        {(["all", "locked", "ready", "opened"] as const).map((s) => (
          <button key={s} aria-pressed={filter === s} onClick={() => setFilter(s)}>{s}</button>
        ))}
      </div>
      {count("ready") > 0 && (
        <button className="ready" onClick={() => setOpen(items.find((i) => state(i) === "ready")!)}>
          🔓 {count("ready")} ready to open. Tap to unseal and reflect.</button>
      )}
      <div className="wall">
        {items.filter((i) => filter === "all" || state(i) === filter).map((i) => (
          <section key={i.id} className={`card ${state(i)}`}>
            <button className="link keepsake" onClick={() => setOpen(i)}>
              <span className="big">{BADGE[state(i)]}</span>
              <small>You wrote this {ago(i.created_at)}</small>
              <strong>{i.title || (i.locked ? "Still sealed" : state(i) === "ready" ? "Ready to open!" : i.text?.slice(0, 60))}</strong>
              <small className="muted">{i.locked ? `Opens ${shortDay(i.opens_on)}` : shortDay(i.created_at)}</small>
            </button>
          </section>
        ))}
      </div>
      {creating && <Creator onClose={() => setCreating(false)} onSaved={(help) => { setCreating(false); setCrisis(help); load(); }} />}
      {open && <Detail key={open.id} item={open} onClose={() => setOpen(null)} onDelete={() => remove(open.id)}
        onSaved={(item, help) => { setOpen(item); setCrisis(help); load(); }} />}
      {crisis && <CrisisScreen resources={crisis} onClose={() => setCrisis(null)} />}
    </>
  );
}
