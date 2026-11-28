const RAW_BASE = import.meta.env.VITE_API_BASE || "/api";
export const API_BASE = RAW_BASE.replace(/\/$/, "");
const TOKEN_KEY = "audiomind_token";

export class ApiError extends Error {
  constructor(message, status, payload) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

function formatDetail(detail, fallback) {
  if (!detail) return fallback;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => (typeof item === "string" ? item : item.msg || JSON.stringify(item)))
      .join(" ");
  }
  if (typeof detail === "object") return detail.msg || JSON.stringify(detail);
  return String(detail);
}

async function request(path, { method = "GET", body, headers = {}, raw = false } = {}) {
  const token = getToken();
  const finalHeaders = { ...headers };
  if (token) finalHeaders.Authorization = `Bearer ${token}`;
  let payload = body;
  if (body && !(body instanceof FormData) && typeof body !== "string") {
    finalHeaders["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers: finalHeaders,
      body: payload,
      credentials: "include",
    });
  } catch (error) {
    throw new ApiError(
      "Cannot reach the AudioMind backend. Check that it is running.",
      0,
      error,
    );
  }
  if (raw) {
    if (!response.ok) {
      let detail;
      try {
        detail = (await response.json()).detail;
      } catch {
        detail = response.statusText;
      }
      throw new ApiError(formatDetail(detail, "Request failed."), response.status, detail);
    }
    return response;
  }
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json().catch(() => null)
    : await response.text();
  if (!response.ok) {
    const detail = data && data.detail ? data.detail : data;
    throw new ApiError(formatDetail(detail, `Request failed (${response.status}).`), response.status, data);
  }
  return data;
}

export const api = {
  health: () => request("/health"),
  register: (payload) => request("/auth/register", { method: "POST", body: payload }),
  login: (payload) => request("/auth/login", { method: "POST", body: payload }),
  logout: () => request("/auth/logout", { method: "POST" }),
  me: () => request("/auth/me"),
  updateProfile: (payload) => request("/profile", { method: "PUT", body: payload }),
  changePassword: (payload) => request("/profile/password", { method: "POST", body: payload }),
  resetRequest: (identifier) =>
    request("/auth/password-reset/request", { method: "POST", body: { identifier } }),
  resetVerify: (payload) =>
    request("/auth/password-reset/verify", { method: "POST", body: payload }),
  getSettings: () => request("/settings"),
  updateSettings: (payload) => request("/settings", { method: "PUT", body: payload }),
  uploadAudio: (file, title, source = "upload") => {
    const form = new FormData();
    form.append("file", file, file.name || "recording.wav");
    form.append("title", title || "");
    return request(source === "recording" ? "/audio/record" : "/audio/upload", {
      method: "POST",
      body: form,
    });
  },
  getAudio: (audioId) => request(`/audio/${audioId}`),
  getWaveform: (audioId) => request(`/audio/${audioId}/waveform`),
  getJob: (jobId) => request(`/jobs/${jobId}`),
  getResult: (jobId) => request(`/jobs/${jobId}/result`),
  getStems: (jobId) => request(`/jobs/${jobId}/stems`),
  getHistory: (limit = 50, offset = 0) => request(`/history?limit=${limit}&offset=${offset}`),
  getHistoryDetail: (jobId) => request(`/history/${jobId}`),
  deleteHistory: (jobId) => request(`/history/${jobId}`, { method: "DELETE" }),
  getEmergency: (eventId) => request(`/emergency/${eventId}`),
  acknowledge: (eventId) => request(`/emergency/${eventId}/acknowledge`, { method: "POST" }),
  sendNotification: (eventId, payload) =>
    request(`/notifications/${eventId}/send`, { method: "POST", body: payload }),
  testNotification: (payload) =>
    request("/notifications/test", { method: "POST", body: payload }),
  exportUrl: (jobId, format = "csv") => `${API_BASE}/export/${jobId}.${format}`,
  audioUrl: (audioId) => `${API_BASE}/audio/${audioId}/file`,
  stemUrl: (jobId, name) => `${API_BASE}/jobs/${jobId}/stems/${name}`,
  waveformUrl: (audioId) => `${API_BASE}/audio/${audioId}/waveform`,
};

export function assetUrl(path) {
  if (!path) return "";
  if (/^https?:\/\//i.test(path)) return path;
  if (API_BASE.startsWith("http")) {
    try {
      return new URL(path, API_BASE).toString();
    } catch {
      return path;
    }
  }
  return path;
}

export async function downloadWithAuth(url, filename) {
  const token = getToken();
  const response = await fetch(url, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    credentials: "include",
  });
  if (!response.ok) throw new ApiError("Export failed.", response.status);
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objectUrl);
}
