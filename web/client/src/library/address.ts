/**
 * What an address names: `#<run>/<step>`, the run may be left out; `#new`, the start
 * form; `#session/<id>`, a trip being planned, from before its run is made.
 */
export interface Address {
  run: string | null;
  step: number;
  session: string | null;
  start: boolean;
}

export const START = "#new";
const SESSION = /^#session\/([\da-f]+(?:-[\da-f]+)+)$/;

export function readAddress(hash: string): Address {
  const nothing = { run: null, step: 0, session: null, start: false };
  if (hash === START) return { ...nothing, start: true };
  const session = SESSION.exec(hash)?.[1];
  if (session) return { ...nothing, session };
  const [, run, step] = /^#?(?:(.*)\/)?(\d*)$/.exec(hash) ?? [];
  if (run === undefined && step === undefined) {
    return { ...nothing, run: decoded(hash.replace(/^#/, "")) };
  }
  return { ...nothing, run: run ? decoded(run) : null, step: Number(step) || 0 };
}

export const writeAddress = (run: string, step: number) => `#${encodeURIComponent(run)}/${step}`;
export const sessionAddress = (session: string) => `#session/${session}`;

function decoded(run: string): string {
  try {
    return decodeURIComponent(run);
  } catch {
    return run; // written by hand
  }
}
