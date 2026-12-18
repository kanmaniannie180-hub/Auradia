import type { Entry } from "../api/client";
import { look } from "../lib/feelings";

export function EntryCard({ entry, onDelete }: { entry: Entry; onDelete?: () => void }) {
  const feel = look(entry);
  return (
    <article className="card entry" style={{ ["--c" as string]: feel.color }}>
      <header>
        <span className="mood" title={feel.label}>{feel.emoji}</span>
        <time>{new Date(entry.created_at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}</time>
        {onDelete && <button className="link danger" onClick={onDelete}>Delete</button>}
      </header>
      <p>{entry.text || <span className="muted">Felt {feel.name}</span>}</p>
      <div className="tags">
        {entry.activities.map((a) => <span key={a} className="tag">{a}</span>)}
        {entry.emotions.map((e) => <span key={e} className="tag emotion">{e.replaceAll("_", " or ")}</span>)}
      </div>
    </article>
  );
}
