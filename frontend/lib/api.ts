import type {
  AlertItem,
  CaseStudy,
  CreatorDetail,
  CreatorSummary,
  DashboardSummary,
  HiddenWinner,
  NicheReport,
  NicheSummary,
  Paginated,
  ScanResult,
  VideoItem,
  WatchlistItem,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // ignore
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

function qs(params: Record<string, string | number | boolean | undefined | null>): string {
  const parts = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null && v !== "")
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`);
  return parts.length ? `?${parts.join("&")}` : "";
}

export const api = {
  health: () => request<{ status: string; provider: string }>("/health"),

  dashboard: (limitPerSection = 5) =>
    request<DashboardSummary>(`/api/dashboard${qs({ limit_per_section: limitPerSection })}`),

  listNiches: (params: { category?: string; sort_by?: string; limit?: number; offset?: number } = {}) =>
    request<Paginated<NicheSummary>>(`/api/niches${qs(params)}`),

  getNiche: (id: number) => request<NicheReport>(`/api/niches/${id}`),

  compareNiches: (ids: number[]) =>
    request<{ items: NicheSummary[]; missing: number[] }>(`/api/niches/compare?ids=${ids.join(",")}`),

  scanNiche: (query: string, includeSubNiches: boolean) =>
    request<ScanResult>("/api/niches/scan", {
      method: "POST",
      body: JSON.stringify({ query, include_sub_niches: includeSubNiches }),
    }),

  discoverNiches: (categories: string[] | null, limit: number) =>
    request<{ items: NicheReport[] }>("/api/niches/discover", {
      method: "POST",
      body: JSON.stringify({ categories, limit }),
    }),

  listNicheVideos: (nicheId: number, params: Record<string, string | number | undefined> = {}) =>
    request<Paginated<VideoItem>>(`/api/niches/${nicheId}/videos${qs(params)}`),

  listNicheCreators: (nicheId: number, params: Record<string, string | number | undefined> = {}) =>
    request<Paginated<CreatorSummary>>(`/api/niches/${nicheId}/creators${qs(params)}`),

  listVideos: (params: Record<string, string | number | undefined> = {}) =>
    request<Paginated<VideoItem>>(`/api/videos${qs(params)}`),

  listCreators: (params: Record<string, string | number | undefined> = {}) =>
    request<Paginated<CreatorSummary>>(`/api/creators${qs(params)}`),

  getCreator: (id: string) => request<CreatorDetail>(`/api/creators/${encodeURIComponent(id)}`),

  lookupCreator: (username: string) =>
    request<CreatorDetail>("/api/creators/lookup", { method: "POST", body: JSON.stringify({ username }) }),

  caseStudies: (params: { niche_id?: number; min_videos?: number; limit?: number } = {}) =>
    request<{ items: CaseStudy[] }>(`/api/case-studies${qs(params)}`),

  hiddenWinners: (params: { niche_id?: number; limit?: number } = {}) =>
    request<{ items: HiddenWinner[] }>(`/api/case-studies/hidden-winners${qs(params)}`),

  listAlerts: () => request<{ items: AlertItem[] }>("/api/alerts"),

  createAlert: (payload: { name: string; rule_type: string; params: Record<string, unknown>; niche_id?: number }) =>
    request<AlertItem>("/api/alerts", { method: "POST", body: JSON.stringify(payload) }),

  deleteAlert: (id: number) => request<{ status: string }>(`/api/alerts/${id}`, { method: "DELETE" }),

  checkAlerts: () => request<{ new_events: number; messages: string[] }>("/api/alerts/check", { method: "POST" }),

  watchlist: () => request<{ items: WatchlistItem[] }>("/api/watchlist"),

  watchNiche: (nicheId: number) => request<{ status: string }>(`/api/watchlist/${nicheId}`, { method: "POST" }),

  unwatchNiche: (nicheId: number) => request<{ status: string }>(`/api/watchlist/${nicheId}`, { method: "DELETE" }),

  trendSnapshot: (nicheId: number) => request(`/api/trends/${nicheId}/snapshot`, { method: "POST" }),

  trendHistory: (nicheId: number) => request<{ items: unknown[] }>(`/api/trends/${nicheId}`),

  exportUrl: (nicheId: number, format: string) => `${API_BASE}/api/reports/${nicheId}/export?format=${format}`,

  getReport: (nicheId: number, includeAi = false) =>
    request<NicheReport>(`/api/reports/${nicheId}${qs({ include_ai_analysis: includeAi })}`),
};

export { API_BASE };
