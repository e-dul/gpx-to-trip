import { Chat } from "../chat/Chat";
import { underWay } from "../chat/underWay";
import { RunPanes } from "../layout/RunPanes";
import type { Address } from "../library/address";
import { Transport } from "./Transport";
import { turnLine } from "./turnLine";
import { usePlayback } from "./usePlayback";

interface Props {
  name: string;
  address: Address;
  tiles: string | null;
}

/** One run played back. Mounted anew for another run, so nothing of the last one stays. */
export function Playback({ name, address, tiles }: Props) {
  const { run, state, index, last, playing, setPlaying, step, error } = usePlayback(name, address);

  if (!run || !state) {
    return (
      <p className="opening">{error ? `The run did not open: ${error}` : "Opening the run…"}</p>
    );
  }
  const now = index < last ? "later steps" : run.closed ? "closed" : "open";
  return (
    <>
      {error && <p className="opening">This step did not load: {error}</p>}
      <RunPanes
        name={name}
        state={state}
        tiles={tiles}
        talk={(inspect) => (
          <Chat
            items={state.chat}
            background={underWay(state)}
            line={turnLine(state, now)}
            onInspect={inspect}
          />
        )}
      />
      <Transport run={run} index={index} playing={playing} onStep={step} onPlay={setPlaying} />
    </>
  );
}
