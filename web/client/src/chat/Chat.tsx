import { useLayoutEffect, useRef } from "react";
import type { ChatItem, State, Worker } from "../api/client";
import { lasted } from "../format";

interface Props {
  state: State;
  closed: boolean;
  onInspect: (message: number) => void;
}

/** The server's Markdown; raw HTML is refused there. */
const Markdown = ({ className, html }: { className: string; html: string }) => (
  <div className={className} dangerouslySetInnerHTML={{ __html: html }} />
);

export function workLine(item: ChatItem): string {
  const count = item.steps.length;
  const latest = item.steps.at(-1);
  if (item.running) {
    return `Working, ${lasted(item.seconds)}${latest ? `: ${latest.toLowerCase()}` : ""}`;
  }
  const steps = count ? `, ${count} ${count === 1 ? "step" : "steps"}` : "";
  return `Worked ${lasted(item.seconds)}${steps}`;
}

function Item({ item, onInspect }: { item: ChatItem; onInspect: Props["onInspect"] }) {
  if (item.kind === "rider") {
    return (
      <>
        <Markdown className="rider" html={item.text} />
        <button className="inspect" onClick={() => onInspect(item.message ?? 0)}>
          What the planner did
        </button>
      </>
    );
  }
  if (item.kind === "planner") return <Markdown className="planner" html={item.text} />;
  return (
    <details className={item.running ? "work running" : "work"}>
      <summary>{workLine(item)}</summary>
      <ol>
        {item.steps.map((step, i) => (
          <li key={i}>{step}</li>
        ))}
      </ol>
      {item.notes.map((html, i) => (
        <Markdown key={i} className="note" html={html} />
      ))}
    </details>
  );
}

const named = (w: Worker) =>
  `${w.topic}${w.day ? `, day ${w.day}` : ""} (${lasted(w.seconds)})`;

export function Chat({ state, closed, onInspect }: Props) {
  const list = useRef<HTMLDivElement>(null);
  const out = state.workers.filter((w) => !w.finished);

  // The newest message from its first line; a short one, with what stands before it.
  useLayoutEffect(() => {
    const chat = list.current;
    if (!chat) return;
    const last = [...chat.querySelectorAll<HTMLElement>(".rider, .planner")].at(-1);
    chat.scrollTop = last
      ? Math.min(chat.scrollHeight, last.offsetTop - chat.offsetTop - 12)
      : 0;
  }, [state]);

  return (
    <section id="talk" aria-label="Conversation">
      <div id="chat" aria-live="polite" ref={list}>
        {state.chat.map((item) => (
          <Item key={`${item.kind}|${item.at}`} item={item} onInspect={onInspect} />
        ))}
      </div>
      {out.length > 0 && (
        <div id="workers">Researching in the background: {out.map(named).join("; ")}</div>
      )}
      <div id="turn">
        {closed ? "The run is closed" : state.working ? "The planner is working" : "Your turn"}
      </div>
    </section>
  );
}
