export type Entry = {
  id: string; text: string; mood: number; activities: string[];
  emotions: string[]; created_at: string; feeling: string | null; intensity: number | null;
  source?: string | null;
};
export type Insight = {
  key: string; type: "trend" | "theme" | "helpful_activity" | "time_of_day" | "weekend" | "weekday"; text: string;
  n: number; window: string; evidence_entry_ids: string[];
};
export type Resource = { name: string; phone: string[] };
export type Consents = { analysis: boolean; memory: boolean; external_llm: boolean };

const KEY = "auradia_token";
export const token = {
  get: () => sessionStorage.getItem(KEY),
  set: (value: string) => sessionStorage.setItem(KEY, value),
  clear: () => sessionStorage.removeItem(KEY),
};

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  const current = token.get();
  if (current) headers.Authorization = `Bearer ${current}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`/api${path}`, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (res.status === 401 && current) {
    token.clear();
    window.location.assign("/");
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    const detail = typeof data?.detail === "string" ? data.detail : "Please check what you entered";
    throw new ApiError(res.status, detail);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

export const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
