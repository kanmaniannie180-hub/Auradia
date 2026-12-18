import { FormEvent, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api, Resource } from "../api/client";
import { CrisisScreen } from "../components/Crisis";

type Message = { mine: boolean; text: string; link?: string | null };
type Reply = { crisis: boolean; resources: Resource[]; reply: string; link: string | null };
const STARTERS = ["I feel stressed 😰", "I feel really low 💙", "I'm overwhelmed 😮‍💨", "I feel anxious 😟", "I'm angry 😤", "I feel good 🌿"];
const OPEN: Record<string, string> = { "/calm": "Open Calm Zone", "/gratitude": "Open Gratitude Wall", "/ripple": "Check the ripples", "/lessons": "Read a short lesson", "/journal": "Write it down" };

export function Coach() {
  const [messages, setMessages] = useState<Message[]>([{ mine: false, text: "Hi there 💜 I'm the Auradia coach. How are you feeling right now?" }]);
  const [text, setText] = useState("");
  const [crisis, setCrisis] = useState<Resource[] | null>(null);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { if (messages.length > 1) end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages]);

  async function send(words: string) {
    const turn = messages.filter((m) => m.mine).length;
    setMessages((m) => [...m, { mine: true, text: words }]);
    setText("");
    try {
      const res = await api<Reply>("/coach", "POST", { text: words, turn });
      if (res.crisis) {
        setCrisis(res.resources);
        setMessages((m) => [...m, { mine: false, text: "What you wrote matters. Please contact Tele-MANAS on 14416, or 112 in an emergency. You deserve help from a person." }]);
      } else setMessages((m) => [...m, { mine: false, text: res.reply, link: res.link }]);
    } catch (e) {
      setMessages((m) => [...m, { mine: false, text: (e as Error).message }]);
    }
  }

  return (
    <>
      <h1>💜 Auradia Coach</h1>
      <p className="muted small">Replies are prewritten and matched to words you type. It is not a person, therapy or medical advice. This chat is not saved.</p>
      <div className="chat" aria-live="polite">
        {messages.map((m, i) => (
          <p key={i} className={m.mine ? "mine" : ""}>{m.text}{m.link && <Link to={m.link}>{OPEN[m.link]} →</Link>}</p>
        ))}
        <div ref={end} />
      </div>
      <div className="chips">{STARTERS.map((s) => <button key={s} className="tag" onClick={() => send(s)}>{s}</button>)}</div>
      <form className="send" onSubmit={(e: FormEvent) => { e.preventDefault(); if (text.trim()) send(text.trim()); }}>
        <input aria-label="Message" maxLength={600} value={text} onChange={(e) => setText(e.target.value)} placeholder="Share what's on your mind…" />
        <button disabled={!text.trim()}>Send</button>
      </form>
      {crisis && <CrisisScreen resources={crisis} onClose={() => setCrisis(null)} />}
    </>
  );
}
