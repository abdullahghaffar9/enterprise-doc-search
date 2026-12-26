/** The two calls the page makes. In development they go through the proxy in vite.config.ts. */
const BASE = import.meta.env.PROD ? (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '') : '';

export interface Upload { session: string; filename: string; pages: number; passages: number }
export interface Source { text: string; filename: string; page: number; cited: boolean }
export interface Answer { status: 'answered' | 'not_found' | 'unavailable'; answer: string | null; sources: Source[] }

export const SAMPLE_URL = `${BASE}/api/sample.pdf`;

/** An error whose message can be shown as it is. */
export class ApiError extends Error {
  constructor(message: string, readonly gone = false) { super(message); }
}

async function post<T>(path: string, init: RequestInit): Promise<T> {
  let reply: Response;
  try {
    reply = await fetch(BASE + path, { ...init, method: 'POST', signal: AbortSignal.timeout(180_000) });
  } catch {
    throw new ApiError("The server didn't answer. Try again in a minute.");
  }
  const body = await reply.json().catch(() => null);
  if (!reply.ok) throw new ApiError(typeof body?.detail === 'string' ? body.detail : "That didn't work. Try again.", reply.status === 410);
  return body as T;
}

export function upload(file: File, session?: string): Promise<Upload> {
  const form = new FormData();
  form.append('file', file);
  if (session) form.append('session', session);
  return post('/api/upload', { body: form });
}

export const ask = (query: string, session?: string): Promise<Answer> =>
  post('/api/query', { body: JSON.stringify({ query, session }), headers: { 'Content-Type': 'application/json' } });

/** The free server sleeps when nobody uses it. Knocking as the page opens hides most of the wait. */
export const wake = () => void fetch(`${BASE}/health`).catch(() => undefined);
