const TOKEN_KEY = "workos_access_token";

/** Fired when access token is set or cleared so layout hooks can re-fetch `/auth/me`. */
export const AUTH_CHANGED_EVENT = "workos:auth-changed";

function notifyAuthChanged(): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new Event(AUTH_CHANGED_EVENT));
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setAccessToken(token: string): void {
  window.localStorage.setItem(TOKEN_KEY, token);
  notifyAuthChanged();
}

export function clearAccessToken(): void {
  window.localStorage.removeItem(TOKEN_KEY);
  notifyAuthChanged();
}
