export interface NicheSummary {
  id: number;
  slug: string;
  name: string;
  category: string | null;
  is_sub_niche: boolean;
  opportunity_score: number;
  confidence_label: string;
  creators_analyzed: number;
  videos_analyzed: number;
  growth_rate: number | null;
  million_view_rate: number;
  viral_video_rate: number;
  small_creator_success_score: number;
  monetization_score: number;
  competition_advantage_score: number;
  is_hidden_opportunity: boolean;
  computed_at: string;
}

export interface Paginated<T> {
  total: number;
  offset: number;
  limit: number;
  items: T[];
}

export interface OpportunityComponent {
  value: number;
  weight: number;
}

export interface SubNicheCluster {
  label: string;
  video_count: number;
  median_views: number;
  top_terms: string[];
}

export interface FormatOrHookStat {
  name: string;
  count: number;
  median_views: number;
}

export interface MonetizationModelScore {
  model_type: string;
  fit_score: number;
  certainty: "observed" | "estimated" | "inferred" | "unknown";
  rationale: string;
}

export interface SmallCreatorProofEntry {
  username: string;
  followers: number;
  median_views: number;
  p90_views: number;
  viral_video_rate: number;
  million_view_rate: number;
  small_creator_virality_score: number;
  is_hidden_winner: boolean;
}

export interface BiasFlag {
  kind: string;
  severity: "info" | "warning";
  message: string;
}

export interface DetectedPattern {
  format: string;
  hook_type: string;
  duration_bucket: string;
  sample_size: number;
  median_views: number;
  lift_vs_niche_median: number;
}

export interface HashtagOpportunity {
  tag: string;
  videos_count: number;
  creators_count: number;
  median_views: number;
  competition_score: number;
  small_creator_performance: number;
  opportunity_score: number;
}

export interface NicheReport {
  niche: { id: number; slug: string; name: string; category: string | null; is_sub_niche: boolean };
  opportunity_score: number;
  opportunity_components: { components: Record<string, OpportunityComponent>; missing: string[] };
  market_status: string;
  dataset: { creators_analyzed: number; videos_analyzed: number };
  virality: {
    median_views: number; p90: number; p95: number; p99: number; max_views: number; mean_views: number;
    viral_video_rate: number; million_view_rate: number;
  };
  small_creator_success: {
    small_creators_count: number; small_creators_with_1m_video: number; score: number;
    proof: SmallCreatorProofEntry[];
  };
  growth: { rate: number | null; label: string; trend_stability_score: number };
  competition: { advantage_score: number };
  content_depth: { score: number; top_sub_niches: SubNicheCluster[] };
  monetization: { overall_score: number; models: MonetizationModelScore[] };
  best_formats: FormatOrHookStat[];
  best_hooks: FormatOrHookStat[];
  detected_patterns: DetectedPattern[];
  top_hashtags: HashtagOpportunity[];
  content_ideas: string[];
  warnings: BiasFlag[];
  confidence: { score: number; label: string };
  computed_at: string;
  ai_analysis?: AiAnalysis;
}

export interface AiAnalysis {
  available: boolean;
  reason?: string;
  why?: string;
  what?: string;
  how?: string;
  monetization?: string;
  content_opportunity?: string;
  content_ideas?: string[];
  risks?: string[];
  confidence_note?: string;
  narrative?: string;
}

export interface ScanResult {
  niche: NicheReport;
  sub_niches: NicheReport[];
}

export interface CreatorSummary {
  creator_id: string;
  username: string;
  followers: number;
  videos_count: number;
  verified: boolean;
  median_views: number;
  p90_views: number;
  viral_video_rate: number;
  million_view_rate: number;
  views_per_follower_avg: number;
  small_creator_virality_score: number;
  is_hidden_winner: boolean;
}

export interface CreatorDetail {
  creator_id: string;
  username: string;
  display_name: string | null;
  followers: number;
  following: number;
  likes_total: number;
  videos_count: number;
  verified: boolean;
  bio: string | null;
  region: string | null;
  primary_niche: string | null;
  source: string;
  metrics: CreatorSummary | null;
  recent_videos: VideoItem[];
}

export interface VideoItem {
  video_id: string;
  url: string | null;
  caption: string | null;
  creator: string;
  followers: number;
  views: number;
  likes: number;
  comments: number;
  shares: number;
  posted_at: string;
  niche: string | null;
  format: string | null;
  hook_type: string | null;
  viral_multiple: number | null;
  engagement_rate: number | null;
  velocity_category: string | null;
  is_outlier: boolean | null;
}

export interface CaseStudy {
  creator_id: string;
  username: string;
  followers: number;
  videos_analyzed: number;
  median_views: number;
  p90_views: number;
  best_video_id: string | null;
  best_video_views: number;
  videos_above_100k: number;
  videos_above_1m: number;
  viral_multiple: number;
  avg_engagement_rate: number;
  dominant_format: string | null;
  dominant_hook: string | null;
  avg_duration_seconds: number;
  posting_frequency_per_week: number | null;
  opportunity_level: "HIGH" | "MEDIUM" | "LOW";
  is_hidden_winner: boolean;
  summary: string | null;
}

export interface HiddenWinner {
  username: string;
  followers: number;
  best_video_views: number | null;
  follower_multiple: number;
  median_views: number;
  small_creator_virality_score: number;
}

export interface AlertItem {
  id: number;
  name: string;
  rule_type: string;
  params: Record<string, unknown>;
  niche_id: number | null;
  creator_id: string | null;
  active: boolean;
  trigger_count: number;
  last_checked_at: string | null;
  last_triggered_at: string | null;
}

export interface WatchlistItem {
  watch_id: number;
  niche_id: number;
  niche_name: string | null;
  opportunity_score: number | null;
  growth_rate: number | null;
  added_at: string;
}

export interface DashboardSummary {
  top_emerging_niches: NicheSummary[];
  best_small_creator_niches: NicheSummary[];
  best_monetizable_niches: NicheSummary[];
  fastest_growing_niches: NicheSummary[];
  most_viral_niches: NicheSummary[];
  hidden_opportunities: NicheSummary[];
}
