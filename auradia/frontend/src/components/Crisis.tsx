import type { Resource } from "../api/client";

export const RESOURCES: Resource[] = [
  { name: "Tele-MANAS (free, 24x7)", phone: ["14416", "1-800-891-4416"] },
  { name: "Emergency", phone: ["112"] },
];

export function Numbers({ resources = RESOURCES }: { resources?: Resource[] }) {
  return (
    <ul className="numbers">
      {resources.map((r) => (
        <li key={r.name}>
          <strong>{r.name}</strong>
          {r.phone.map((p) => <a key={p} href={`tel:${p.replaceAll("-", "")}`}>{p}</a>)}
        </li>
      ))}
    </ul>
  );
}

export function CrisisScreen({ resources, onClose }: { resources: Resource[]; onClose: () => void }) {
  return (
    <div className="overlay" role="alertdialog" aria-modal="true" aria-labelledby="crisis-title">
      <div className="card">
        <h2 id="crisis-title">You don't have to hold this alone</h2>
        <p>Your entry is saved. It sounds like things may be very hard right now.
          Please call someone who can talk with you:</p>
        <Numbers resources={resources} />
        <p>If you can, tell someone you trust how you are feeling and ask them to stay with you.</p>
        <button className="secondary" autoFocus onClick={onClose}>Close</button>
      </div>
    </div>
  );
}
