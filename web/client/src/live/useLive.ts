import { useCallback, useEffect, useRef, useState } from "react";
import {
  eventsAddress,
  getLive,
  getNewestState,
  Refused,
  type Live,
  type State,
} from "../api/client";

const AGAIN_MS = 1000;
const REOPEN_MS = 2000;

export interface Followed {
  live: Live | null;
  /** What the run holds, null until there is one. */
  state: State | null;
  /** The message being written, as HTML. */
  text: string;
  /** Why what is shown may be old. */
  problem: string | null;
  /** The conversation cannot go on: the server does not know it. */
  gone: string | null;
  connected: boolean;
  /** Ask for the state anew; done once an answer asked for after this call is shown. */
  refresh: () => Promise<void>;
}

/** A trip being planned, as it goes: the server says that something changed, the page asks. */
export function useLive(session: string): Followed {
  const [shown, setShown] = useState<{ live: Live; state: State | null } | null>(null);
  const [text, setText] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [gone, setGone] = useState<string | null>(null);
  const [connected, setConnected] = useState(true);
  const asking = useRef<() => Promise<void>>(async () => {});

  useEffect(() => {
    let over = false;
    let stream: EventSource | null = null;
    const timers: ReturnType<typeof setTimeout>[] = [];
    let heard = 0; // texts streamed so far
    let missed = false;
    const later = (what: () => void, ms: number) => timers.push(setTimeout(what, ms));

    const look = async () => {
      const before = heard;
      try {
        // In this order: a question newer than the ones shown must never be answered.
        const live = await getLive(session).catch((reason) => {
          if (!over && reason instanceof Refused && reason.status === 404) leave(reason.message);
          throw reason;
        });
        const state = live.run ? await getNewestState(live.run) : null;
        if (over) return;
        missed = false;
        setShown({ live, state });
        setProblem(null);
        if (heard === before) setText(live.text);
      } catch (reason) {
        if (over) return;
        if (missed) {
          setProblem((reason as Error).message);
        } else {
          // A run just made is not readable until the transcript names it.
          missed = true;
          later(() => void refresh(), AGAIN_MS);
        }
      }
    };
    const leave = (reason: string) => {
      over = true;
      stream?.close();
      setGone(reason);
    };

    let running: Promise<void> | null = null;
    let next: Promise<void> | null = null;
    const refresh = (): Promise<void> => {
      if (over) return Promise.resolve();
      if (!running) {
        running = look().finally(() => {
          running = null;
        });
        return running;
      }
      next ??= running.then(() => {
        next = null;
        return refresh();
      });
      return next;
    };
    asking.current = refresh;

    const listen = () => {
      if (over) return;
      const opened = new EventSource(eventsAddress(session));
      stream = opened;
      opened.onopen = () => setConnected(true);
      opened.onerror = () => {
        if (over) return;
        setConnected(false);
        // The browser opens it again by itself, but not after an answer that is no stream.
        if (opened.readyState === EventSource.CLOSED) {
          void refresh();
          later(listen, REOPEN_MS);
        }
      };
      opened.addEventListener("text", (event) => {
        const written = JSON.parse(event.data) as string;
        if (!written) return; // it is whole, and comes with the state
        heard += 1;
        setText(written);
      });
      for (const kind of ["changed", "prompt", "ended"]) {
        opened.addEventListener(kind, () => void refresh());
      }
    };
    void refresh();
    listen();

    return () => {
      over = true;
      stream?.close();
      timers.forEach(clearTimeout);
    };
  }, [session]);

  const refresh = useCallback(() => asking.current(), []);
  return {
    live: shown?.live ?? null,
    state: shown?.state ?? null,
    text,
    problem,
    gone,
    connected,
    refresh,
  };
}
