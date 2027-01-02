// The server's answers. Their types are generated (`npm run types`), never written here (D-114).
import type { components } from "./schema";

type Schemas = components["schemas"];
export type RunList = Schemas["RunList"];
export type RunEntry = Schemas["RunEntry"];
export type RunInfo = Schemas["RunInfo"];
export type Moment = Schemas["Moment"];
export type State = Schemas["State"];
export type ChatItem = Schemas["ChatItem"];
export type Worker = Schemas["Worker"];
export type MapView = Schemas["MapView"];
export type Stop = Schemas["Stop"];
export type MessageDebug = Schemas["MessageDebug"];
export type Turn = Schemas["Turn"];
export type TurnContent = Schemas["TurnContent"];
export type Live = Schemas["Live"];
export type Prompt = Schemas["Prompt"];
export type Track = Schemas["Track"];

/** The server refused or did not find; the message is its reason. */
export class Refused extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function get<T>(path: string, request?: RequestInit): Promise<T> {
  const answer = await fetch(path, request);
  if (!answer.ok) {
    const said = await answer.json().catch(() => null);
    throw new Refused(
      typeof said?.detail === "string" ? said.detail : `${path}: ${answer.status}`,
      answer.status,
    );
  }
  return (answer.status === 204 ? undefined : await answer.json()) as T;
}

const post = <T = void>(path: string, body?: object) =>
  get<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
  });

const of = (run: string) => `/api/runs/${encodeURIComponent(run)}`;

export const getRuns = () => get<RunList>("/api/runs");
export const getRun = (run: string) => get<RunInfo>(of(run));
export const getState = (run: string, index: number) => get<State>(`${of(run)}/state/${index}`);
export const getNewestState = (run: string) => get<State>(`${of(run)}/state`);
export const getMessageDebug = (run: string, message: number) =>
  get<MessageDebug>(`${of(run)}/debug/message/${message}`);
export const getTurn = (run: string, turn: number) =>
  get<TurnContent>(`${of(run)}/debug/turn/${turn}`);
export const reportAddress = (run: string, version: number) =>
  `/report/${encodeURIComponent(run)}/report-v${version}.html`;

export const getTracks = () => get<Track[]>("/api/tracks");
export const keepTrack = (file: File) =>
  get<Track>(`/api/tracks?name=${encodeURIComponent(file.name)}`, {
    method: "POST",
    headers: { "Content-Type": "application/gpx+xml" },
    body: file,
  });

const held = (session: string) => `/api/sessions/${encodeURIComponent(session)}`;

export const startSession = (text: string) =>
  post<Schemas["Started"]>("/api/sessions", { text });
export const getLive = (session: string) => get<Live>(held(session));
/** `answers`: the number of the planner message it answers, the one shown when it was sent. */
export const sendMessage = (session: string, text: string, answers: number) =>
  post(`${held(session)}/message`, { text, answers });
export const stopTurn = (session: string) => post(`${held(session)}/stop`);
export const answerPrompt = (session: string, prompt: string, allowed: boolean) =>
  post(`${held(session)}/prompt/${encodeURIComponent(prompt)}`, { allowed });
export const eventsAddress = (session: string) => `${held(session)}/events`;
