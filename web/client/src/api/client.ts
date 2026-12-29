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

async function get<T>(path: string): Promise<T> {
  const answer = await fetch(path);
  if (!answer.ok) {
    const said = await answer.json().catch(() => null);
    throw new Error(typeof said?.detail === "string" ? said.detail : `${path}: ${answer.status}`);
  }
  return answer.json() as Promise<T>;
}

const of = (run: string) => `/api/runs/${encodeURIComponent(run)}`;

export const getRuns = () => get<RunList>("/api/runs");
export const getRun = (run: string) => get<RunInfo>(of(run));
export const getState = (run: string, index: number) => get<State>(`${of(run)}/state/${index}`);
export const getMessageDebug = (run: string, message: number) =>
  get<MessageDebug>(`${of(run)}/debug/message/${message}`);
export const getTurn = (run: string, turn: number) =>
  get<TurnContent>(`${of(run)}/debug/turn/${turn}`);
export const reportAddress = (run: string, version: number) =>
  `/report/${encodeURIComponent(run)}/report-v${version}.html`;
