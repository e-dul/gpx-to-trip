import { type ReactNode, useLayoutEffect, useRef } from "react";
import type { ChatItem, Worker } from "../api/client";
import { lasted } from "../format";

interface Props {
  items: ChatItem[];
  /** Work out in the background, a line each. */
  background: string[];
  /** Whose turn it is. */
  line: string;
  /** The message being written, as HTML. */
  writing?: string;
  /** Opens the turns after a rider message; without it there is no run to read them from. */
  onInspect?: (message: number) => void;
  children?: ReactNode;
}

/** The server's Markdown; raw HTML is refused there. */
const Markdown = ({ className, html }: { className: string; html: string }) => (
  <div className={className} dangerouslySetInnerHTML={{ __html: html }} />
);

const keyOf = (item: ChatItem) => `${item.kind}|${item.at}`;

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
      <div data-message>
        <Markdown className="rider" html={item.text} />
        {onInspect && (
          <button className="inspect" onClick={() => onInspect(item.message ?? 0)}>
            What the planner did
          </button>
        )}
      </div>
    );
  }
  if (item.kind === "planner") {
    return (
      <div data-message>
        <Markdown className="planner" html={item.text} />
      </div>
    );
  }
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

/** The research workers out, by the run's documents. */
export const researching = (workers: Worker[]): string[] =>
  workers
    .filter((w) => !w.finished)
    .map((w) => `${w.topic}${w.day ? `, day ${w.day}` : ""} (${lasted(w.seconds)})`);

export function Chat({ items, background, line, writing, onInspect, children }: Props) {
  const list = useRef<HTMLDivElement>(null);
  const placed = useRef({ message: "", at: 0 });
  const newest = items.findLast((item) => item.kind !== "work");
  const message = newest ? keyOf(newest) : "";

  // The newest message from its first line; a short one, with what stands before it. Kept
  // there while text comes after it, unless the reader has scrolled away.
  useLayoutEffect(() => {
    const chat = list.current;
    if (!chat) return;
    const { scrollTop: top } = chat;
    const { message: before, at } = placed.current;
    // Lower than it was put, at the end: the text got shorter, nobody scrolled.
    const shorter = top < at && top + chat.clientHeight >= chat.scrollHeight - 1;
    if (before === message && top !== at && !shorter) return;
    const last = [...chat.querySelectorAll<HTMLElement>("[data-message]")].at(-1);
    chat.scrollTop = last
      ? Math.min(chat.scrollHeight, last.offsetTop - chat.offsetTop - 12)
      : 0;
    placed.current = { message, at: chat.scrollTop };
  }, [items, writing, message]);

  return (
    <section id="talk" aria-label="Conversation">
      <div id="chat" aria-live="polite" ref={list}>
        {items.map((item) => (
          <Item key={keyOf(item)} item={item} onInspect={onInspect} />
        ))}
        {/* Read out once it is whole, as a message. */}
        {writing && (
          <div aria-live="off">
            <Markdown className="planner writing" html={writing} />
          </div>
        )}
      </div>
      {background.length > 0 && <div id="workers">In the background: {background.join("; ")}</div>}
      <div id="turn">{line}</div>
      {children}
    </section>
  );
}
