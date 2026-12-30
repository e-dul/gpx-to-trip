import { type FormEvent, type KeyboardEvent, useState } from "react";
import { type Live, sendMessage, stopTurn } from "../api/client";

interface Props {
  live: Live;
  connected: boolean;
  refresh: () => Promise<void>;
}

/** The rider's side: a message, *Go on* after a turn cut short, and a stop. */
export function MessageBox({ live, connected, refresh }: Props) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);
  const free = connected && !busy && !live.working && !live.elsewhere;

  const ask = async (what: () => Promise<void>, failed: string) => {
    setBusy(true);
    setRefused(null);
    try {
      await what();
    } catch (problem) {
      setRefused(`${failed}: ${(problem as Error).message}`);
    }
    await refresh(); // a refusal is shown with what the planner wrote meanwhile
    setBusy(false);
  };
  const send = (event?: FormEvent) => {
    event?.preventDefault();
    if (!free || !text.trim()) return;
    void ask(async () => {
      await sendMessage(live.session, text, live.question);
      setText("");
    }, "Not sent");
  };
  const enter = (event: KeyboardEvent) => {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    event.preventDefault();
    send();
  };

  return (
    <form id="say" onSubmit={send}>
      {refused && (
        <p className="problem" role="alert">
          {refused}
        </p>
      )}
      <textarea
        aria-label="Your message"
        placeholder={live.working ? "You can write now and send at your turn" : "Your message"}
        rows={3}
        value={text}
        readOnly={busy}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={enter}
      />
      <div className="choices">
        <button type="submit" className="main" disabled={!free || !text.trim()}>
          Send
        </button>
        {live.cut && (
          <button
            type="button"
            disabled={!free}
            onClick={() =>
              void ask(() => sendMessage(live.session, "Go on.", live.question), "Not sent")
            }
          >
            Go on
          </button>
        )}
        {live.working && (
          <button
            type="button"
            disabled={!connected || busy}
            onClick={() => void ask(() => stopTurn(live.session), "Not stopped")}
          >
            Stop
          </button>
        )}
        {live.working && live.background.some((task) => task.worker) && (
          <span className="quiet">Stopping loses the research under way.</span>
        )}
      </div>
    </form>
  );
}
