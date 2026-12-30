/** The run and the step an address names: `#<run>/<step>`; the run may be left out. */
export interface Address {
  run: string | null;
  step: number;
}

export function readAddress(hash: string): Address {
  const [, run, step] = /^#?(?:(.*)\/)?(\d*)$/.exec(hash) ?? [];
  if (run === undefined && step === undefined) {
    return { run: decoded(hash.replace(/^#/, "")), step: 0 };
  }
  return { run: run ? decoded(run) : null, step: Number(step) || 0 };
}

export const writeAddress = (run: string, step: number) => `#${encodeURIComponent(run)}/${step}`;

function decoded(run: string): string {
  try {
    return decodeURIComponent(run);
  } catch {
    return run; // written by hand
  }
}
