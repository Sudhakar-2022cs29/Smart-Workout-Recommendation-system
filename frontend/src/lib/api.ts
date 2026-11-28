import type {
  AnalyticsSummary,
  ModelInfo,
  Paginated,
  PlanResponse,
  PredictResponse,
  ProfilePayload,
  ProfilePublic,
  RecommendationRecord,
  RecommenderInput,
  TokenResponse,
  UserPublic,
  WorkoutSession,
} from "../types";

const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const V1 = `${API_BASE}/api/v1`;
const TOKEN_KEY = "smartfit.token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  details?: unknown;
  constructor(status: number, message: string, details?: unknown) {
    super(message);
    this.status = status;
    this.details = details;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  auth = false,
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (auth) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  let response: Response;
  try {
    response = await fetch(`${V1}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(0, "Cannot reach the SmartFit AI server. Is the backend running?");
  }

  const text = await response.text();
  const body = text ? JSON.parse(text) : null;

  if (!response.ok) {
    const detail =
      body && typeof body === "object" && "detail" in body
        ? (body as { detail: unknown }).detail
        : `Request failed (${response.status})`;
    const message = Array.isArray(detail)
      ? detail.map((d: { msg?: string }) => d.msg ?? "Invalid value").join(", ")
      : String(detail);
    throw new ApiError(response.status, message, body);
  }
  return body as T;
}

export const api = {
  health: () => request<{ status: string; model_available: boolean }>("/health"),
  modelInfo: () => request<ModelInfo>("/model/info"),

  register: (email: string, password: string, full_name: string) =>
    request<TokenResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name }),
    }),
  login: (email: string, password: string) =>
    request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<UserPublic>("/auth/me", {}, true),
  logout: () => request<{ detail: string }>("/auth/logout", { method: "POST" }, true),

  getProfile: () => request<ProfilePublic>("/profile", {}, true),
  saveProfile: (payload: ProfilePayload) =>
    request<ProfilePublic>("/profile", { method: "PUT", body: JSON.stringify(payload) }, true),

  predict: (payload: RecommenderInput) =>
    request<PredictResponse>("/recommendations/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  plan: (payload: RecommenderInput) =>
    request<PlanResponse>("/recommendations/plan", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  saveRecommendation: (payload: {
    category: string;
    source: string;
    confidence: number | null;
    profile: RecommenderInput;
  }) =>
    request<RecommendationRecord>(
      "/recommendations/history",
      { method: "POST", body: JSON.stringify(payload) },
      true,
    ),
  recommendationHistory: (page = 1, pageSize = 10, category?: string) => {
    const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
    if (category) params.set("category", category);
    return request<Paginated<RecommendationRecord>>(`/recommendations/history?${params}`, {}, true);
  },

  logSession: (payload: {
    category: string;
    title: string;
    duration_min: number;
    intensity: "low" | "moderate" | "high";
    recommendation_id?: string | null;
    calories_burned?: number | null;
    calories_estimated?: boolean;
    notes?: string | null;
  }) =>
    request<WorkoutSession>(
      "/workouts/history",
      { method: "POST", body: JSON.stringify(payload) },
      true,
    ),
  sessionHistory: (page = 1, pageSize = 10, category?: string, sort = "performed_at", order = "desc") => {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
      sort,
      order,
    });
    if (category) params.set("category", category);
    return request<Paginated<WorkoutSession>>(`/workouts/history?${params}`, {}, true);
  },

  analytics: (weeks = 8, trendDays = 30) =>
    request<AnalyticsSummary>(`/analytics/summary?weeks=${weeks}&trend_days=${trendDays}`, {}, true),
};
