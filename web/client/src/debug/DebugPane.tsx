import { useEffect, useState } from "react";
import {
  getMessageDebug,
  getTurn,
  type MessageDebug,
  type Turn,
  type TurnContent,
} from "../api/client";
import { lasted, shortCall, thousands } from "../format";

const HEADINGS = ["Turn", "Label", "Step", "Calls", "Model", "Output"];

function Content({ turn }: { turn: TurnContent }) {
  return (
    <>
      {turn.text.map((text, i) => (
        <pre key={i}>{text}</pre>
      ))}
      {turn.calls.map((call, i) => (
        <div key={i}>
          <pre>{`${call.tool}\n${call.call}`}</pre>
          <pre>{`→ ${call.error ? "failed: " : ""}${call.result ?? "no result"}`}</pre>
        </div>
      ))}
    </>
  );
}

function Row({ run, turn }: { run: string; turn: Turn }) {
  const [open, setOpen] = useState(false);
  const [content, setContent] = useState<TurnContent | string | null>(null);
  const toggle = () => {
    setOpen(!open);
    if (!open && typeof content !== "object") setContent(null);
    if (!open) getTurn(run, turn.index).then(setContent, (problem) => setContent(String(problem)));
  };
  return (
    <>
      <tr>
        <td>
          <button aria-expanded={open} onClick={toggle}>
            {turn.index}
          </button>
        </td>
        <td>{turn.label}</td>
        <td>{turn.step}</td>
        <td className="calls">
          {turn.calls.map((call, i) => (
            <div key={i}>{shortCall(call)}</div>
          ))}
        </td>
        <td className="n">{lasted(turn.model_s)}</td>
        <td className="n">{thousands(turn.output_tokens)}</td>
      </tr>
      {open && content && (
        <tr className="content">
          <td colSpan={HEADINGS.length}>
            {typeof content === "string" ? content : <Content turn={content} />}
          </td>
        </tr>
      )}
    </>
  );
}

const Fact = ({ name, value }: { name: string; value: string }) => (
  <div>
    <dt>{name}</dt>
    <dd>{value}</dd>
  </div>
);

interface Props {
  run: string;
  message: number;
  /** What the run held when this was asked for: another is asked for again. */
  of?: object | null;
}

/** What the planner did after one rider message. */
export function DebugPane({ run, message, of }: Props) {
  const [found, setFound] = useState<MessageDebug | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let wanted = true;
    setError(null);
    getMessageDebug(run, message).then(
      (answer) => wanted && setFound(answer),
      (problem) => wanted && setError(String(problem)),
    );
    return () => {
      wanted = false;
    };
  }, [run, message, of]);

  if (error) return <div id="debug" className="tab">{error}</div>;
  if (found?.message !== message) {
    return <div id="debug" className="tab quiet">Reading the transcript…</div>;
  }
  return (
    <div id="debug" className="tab">
      <h2>{message ? `After message ${message}` : "After the request"}</h2>
      <blockquote>{found.rider}</blockquote>
      <dl>
        <Fact name="Turns" value={String(found.turns.length)} />
        <Fact name="Model time" value={lasted(found.model_s)} />
        <Fact name="Tool time" value={lasted(found.tool_s)} />
        <Fact name="Output tokens" value={thousands(found.output_tokens)} />
        <Fact name="Context tokens read" value={thousands(found.context_tokens)} />
        <Fact
          name="Planner's cost, estimated"
          value={found.cost_usd == null ? "unknown" : `$${found.cost_usd.toFixed(2)}`}
        />
        {Object.entries(found.labels).map(([name, n]) => (
          <Fact key={name} name={name} value={`${n} ${n === 1 ? "turn" : "turns"}`} />
        ))}
        {found.flags.length > 0 && (
          <Fact name="Beyond the question" value={found.flags.join(", ")} />
        )}
      </dl>
      <table>
        <thead>
          <tr>
            {HEADINGS.map((heading) => (
              <th key={heading}>{heading}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {found.turns.map((turn) => (
            <Row key={turn.index} run={run} turn={turn} />
          ))}
        </tbody>
      </table>
      <details>
        <summary>{found.documents.length} documents written</summary>
        <ul>
          {found.documents.map((path) => (
            <li key={path}>{path}</li>
          ))}
        </ul>
      </details>
    </div>
  );
}
