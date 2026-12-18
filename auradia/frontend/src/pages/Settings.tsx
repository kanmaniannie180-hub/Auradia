import { useEffect, useState } from "react";
import { api, Consents, token } from "../api/client";
import { NAME_KEY } from "./Home";

const OPTIONS: { key: keyof Consents; title: string; detail: string }[] = [
  { key: "analysis", title: "Analyse my entries",
    detail: "Finds patterns and emotions. Turning this off deletes stored emotion results." },
  { key: "memory", title: "Keep a memory ledger",
    detail: "Only what you approve. Turning this off deletes all of it." },
  { key: "external_llm", title: "Let an outside AI word my reflection",
    detail: "Sends pattern sentences and approved memories, never journal entries. Emails and phone numbers are removed; names are not." },
];

export function Settings({ onSignOut }: { onSignOut: () => void }) {
  const [consents, setConsents] = useState<Consents | null>(null);
  const [error, setError] = useState("");
  const fail = (e: Error) => setError(e.message);

  useEffect(() => { api<Consents>("/consents").then(setConsents).catch(fail); }, []);

  async function change(key: keyof Consents, granted: boolean) {
    if (!consents) return;
    const previous = consents;
    const next = { ...consents, [key]: granted };
    setConsents(next); // show the choice at once, undo it if saving fails
    try {
      setConsents(await api<Consents>("/consents", "PUT", next));
    } catch (e) {
      setConsents(previous);
      fail(e as Error);
    }
  }

  async function download() {
    const data = await api<unknown>("/me/export");
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    Object.assign(document.createElement("a"), { href: url, download: "auradia-export.json" }).click();
    URL.revokeObjectURL(url);
  }

  async function erase() {
    if (!window.confirm("Permanently delete your account and every entry?")) return;
    await api("/me", "DELETE");
    onSignOut();
  }

  return (
    <>
      <h1>Settings</h1>
      <section className="card">
        <h2>Your consent</h2>
        {consents && OPTIONS.map((o) => (
          <label key={o.key} className="check">
            <input type="checkbox" checked={consents[o.key]}
              onChange={(e) => change(o.key, e.target.checked)} />
            <span><strong>{o.title}</strong><br /><span className="muted small">{o.detail}</span></span>
          </label>
        ))}
      </section>
      <section className="card">
        <label>What should we call you? (kept on this device only)
          <input maxLength={30} defaultValue={localStorage.getItem(NAME_KEY) ?? ""}
            onChange={(e) => localStorage.setItem(NAME_KEY, e.target.value.trim())} />
        </label>
      </section>
      <section className="card">
        <h2>Your data</h2>
        <button className="secondary" onClick={() => download().catch(fail)}>Download my data</button>
        <button className="secondary" onClick={() => { token.clear(); onSignOut(); }}>Sign out</button>
        <button className="link danger" onClick={() => erase().catch(fail)}>Delete my account</button>
        {error && <p className="error" role="alert">{error}</p>}
      </section>
    </>
  );
}
