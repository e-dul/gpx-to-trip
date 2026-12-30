import { useEffect, useState } from "react";
import { Chat } from "../chat/Chat";
import { RunPanes } from "../layout/RunPanes";
import { START } from "../library/address";
import { MessageBox } from "./MessageBox";
import { PermissionPrompt } from "./PermissionPrompt";
import { backgroundNow, chatNow, liveLine, works } from "./standing";
import { useLive } from "./useLive";

interface Props {
  session: string;
  tiles: string | null;
  /** The planner has made the run: it can be listed. */
  onRun: () => void;
  onPlayBack: (run: string) => void;
}

/** The time, moving each second while something is timed. */
function useNow(moving: boolean): number {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    if (!moving) return;
    setNow(Date.now());
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [moving]);
  return now;
}

/** A trip being planned. Mounted anew for another session. */
export function Live({ session, tiles, onRun, onPlayBack }: Props) {
  const { live, state, text, problem, gone, connected, refresh } = useLive(session);
  const run = state ? (live?.run ?? null) : null;
  const working = live != null && works(live, state);
  const now = useNow(working || !!live?.background.length);

  useEffect(() => {
    if (run) onRun();
  }, [run, onRun]);

  if (gone) {
    return (
      <p className="opening">
        This trip cannot go on: {gone}. <a href={START}>Plan a new trip</a>
      </p>
    );
  }
  if (!live) {
    return (
      <p className="opening">{problem ? `The trip did not open: ${problem}` : "Opening the trip…"}</p>
    );
  }
  return (
    <RunPanes
      name={run}
      state={state}
      tiles={tiles}
      growing
      talk={(inspect) => (
        <Chat
          items={chatNow(state?.chat ?? live.chat, working, now)}
          background={backgroundNow(live, state, now)}
          line={liveLine(live)}
          writing={text}
          onInspect={inspect}
        >
          {!connected && (
            <p className="problem" role="alert">
              The server does not answer. Start it again, and the trip goes on from here.
            </p>
          )}
          {problem && <p className="problem">What is shown may be old: {problem}</p>}
          {live.problem && (
            <p className="problem" role="alert">
              {live.problem}
            </p>
          )}
          {live.prompts.map((prompt) => (
            <PermissionPrompt key={prompt.id} session={session} prompt={prompt} refresh={refresh} />
          ))}
          {live.closed && !live.working ? (
            <div id="say">
              {run && <button onClick={() => onPlayBack(run)}>Play it back</button>}
            </div>
          ) : (
            <MessageBox live={live} connected={connected} refresh={refresh} />
          )}
        </Chat>
      )}
    />
  );
}
