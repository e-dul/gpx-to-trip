import { useState } from "react";
import { answerPrompt, type Prompt } from "../api/client";

const WANTS: Record<string, string> = {
  Write: "write a file outside its folder",
  Edit: "change a file outside its folder",
  Read: "read a file",
  Bash: "run a command",
  WebFetch: "open a web page",
  WebSearch: "search the web",
};

interface Props {
  session: string;
  prompt: Prompt;
  refresh: () => Promise<void>;
}

/** A call the rules ask about: allowed this once, or refused. */
export function PermissionPrompt({ session, prompt, refresh }: Props) {
  const [answered, setAnswered] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const answer = async (allowed: boolean) => {
    setAnswered(true);
    setProblem(null);
    try {
      await answerPrompt(session, prompt.id, allowed);
    } catch (reason) {
      setProblem((reason as Error).message);
      setAnswered(false);
    }
    await refresh();
  };
  return (
    <div className="prompt" role="alert">
      <p>
        {prompt.worker ? "A research worker" : "The planner"} asks to{" "}
        {WANTS[prompt.tool] ?? `use ${prompt.tool}`}:
      </p>
      <pre>{prompt.subject}</pre>
      {problem && <p className="problem">{problem}</p>}
      <div className="choices">
        <button disabled={answered} onClick={() => void answer(true)}>
          Allow once
        </button>
        <button disabled={answered} onClick={() => void answer(false)}>
          Refuse
        </button>
      </div>
    </div>
  );
}
