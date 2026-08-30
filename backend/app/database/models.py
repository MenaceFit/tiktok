"""SQLAlchemy models for the Viral Niches Intelligence data layer.

Table layout follows the spec's recommended set: creators, videos, hashtags,
niches, creator_metrics, video_metrics, niche_metrics, trend_snapshots,
monetization_models, case_studies, alerts, data_sources — plus a small
alert_events log so alerts have a visible trigger history.
"""
from __future__ import annotations

import datetime as dt
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    provider: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="idle")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_sync_at: Mapped[Optional[dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Niche(Base):
    __tablename__ = "niches"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    category: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    parent_niche_id: Mapped[Optional[int]] = mapped_column(ForeignKey("niches.id"), nullable=True, index=True)
    is_sub_niche: Mapped[bool] = mapped_column(Boolean, default=False)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    hashtags: Mapped[list] = mapped_column(JSON, default=list)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    parent: Mapped[Optional["Niche"]] = relationship(remote_side=[id], back_populates="children")
    children: Mapped[list["Niche"]] = relationship(back_populates="parent")


class Creator(Base):
    __tablename__ = "creators"

    id: Mapped[int] = mapped_column(primary_key=True)
    creator_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(255), index=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    followers: Mapped[int] = mapped_column(Integer, default=0, index=True)
    following: Mapped[int] = mapped_column(Integer, default=0)
    likes_total: Mapped[int] = mapped_column(Integer, default=0)
    videos_count: Mapped[int] = mapped_column(Integer, default=0)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    region: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    account_created_at: Mapped[Optional[dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    primary_niche_id: Mapped[Optional[int]] = mapped_column(ForeignKey("niches.id"), nullable=True, index=True)
    primary_sub_niche_id: Mapped[Optional[int]] = mapped_column(ForeignKey("niches.id"), nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(64), index=True)
    collected_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    videos: Mapped[list["Video"]] = relationship(back_populates="creator")
    metrics: Mapped[Optional["CreatorMetrics"]] = relationship(back_populates="creator", uselist=False)


class Video(Base):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    creator_id: Mapped[str] = mapped_column(ForeignKey("creators.creator_id"), index=True)
    caption: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    hook_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    hashtags: Mapped[list] = mapped_column(JSON, default=list)
    views: Mapped[int] = mapped_column(Integer, default=0, index=True)
    likes: Mapped[int] = mapped_column(Integer, default=0)
    comments: Mapped[int] = mapped_column(Integer, default=0)
    shares: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    posted_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), index=True)
    url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    music_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    language: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    region: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    niche_id: Mapped[Optional[int]] = mapped_column(ForeignKey("niches.id"), nullable=True, index=True)
    sub_niche_id: Mapped[Optional[int]] = mapped_column(ForeignKey("niches.id"), nullable=True, index=True)
    format: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    hook_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(64), index=True)
    collected_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    creator: Mapped["Creator"] = relationship(back_populates="videos")
    metrics: Mapped[Optional["VideoMetrics"]] = relationship(back_populates="video", uselist=False)

    __table_args__ = (
        Index("ix_videos_niche_views", "niche_id", "views"),
        Index("ix_videos_creator_views", "creator_id", "views"),
    )


class CreatorMetrics(Base):
    __tablename__ = "creator_metrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    creator_id: Mapped[str] = mapped_column(ForeignKey("creators.creator_id"), unique=True, index=True)

    videos_analyzed: Mapped[int] = mapped_column(Integer, default=0)
    median_views: Mapped[float] = mapped_column(Float, default=0.0)
    mean_views: Mapped[float] = mapped_column(Float, default=0.0)
    p25_views: Mapped[float] = mapped_column(Float, default=0.0)
    p75_views: Mapped[float] = mapped_column(Float, default=0.0)
    p90_views: Mapped[float] = mapped_column(Float, default=0.0)
    p95_views: Mapped[float] = mapped_column(Float, default=0.0)
    p99_views: Mapped[float] = mapped_column(Float, default=0.0)
    max_views: Mapped[float] = mapped_column(Float, default=0.0)
    mean_likes: Mapped[float] = mapped_column(Float, default=0.0)
    median_likes: Mapped[float] = mapped_column(Float, default=0.0)
    mean_comments: Mapped[float] = mapped_column(Float, default=0.0)
    mean_shares: Mapped[float] = mapped_column(Float, default=0.0)
    mean_engagement_rate: Mapped[float] = mapped_column(Float, default=0.0)
    views_per_follower_avg: Mapped[float] = mapped_column(Float, default=0.0)

    rate_100k: Mapped[float] = mapped_column(Float, default=0.0)
    rate_500k: Mapped[float] = mapped_column(Float, default=0.0)
    rate_1m: Mapped[float] = mapped_column(Float, default=0.0)
    rate_5m: Mapped[float] = mapped_column(Float, default=0.0)
    rate_10m: Mapped[float] = mapped_column(Float, default=0.0)

    outlier_score_max: Mapped[float] = mapped_column(Float, default=0.0)
    consistency_score: Mapped[float] = mapped_column(Float, default=0.0)
    small_creator_virality_score: Mapped[float] = mapped_column(Float, default=0.0)
    is_hidden_winner: Mapped[bool] = mapped_column(Boolean, default=False)

    computed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    creator: Mapped["Creator"] = relationship(back_populates="metrics")


class VideoMetrics(Base):
    __tablename__ = "video_metrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.video_id"), unique=True, index=True)

    views_per_follower: Mapped[float] = mapped_column(Float, default=0.0)
    viral_multiple: Mapped[float] = mapped_column(Float, default=0.0)
    likes_per_view: Mapped[float] = mapped_column(Float, default=0.0)
    comments_per_view: Mapped[float] = mapped_column(Float, default=0.0)
    shares_per_view: Mapped[float] = mapped_column(Float, default=0.0)
    engagement_rate: Mapped[float] = mapped_column(Float, default=0.0)
    age_days: Mapped[float] = mapped_column(Float, default=0.0)
    views_per_day: Mapped[float] = mapped_column(Float, default=0.0)
    velocity_category: Mapped[str] = mapped_column(String(32), default="steady")
    is_outlier: Mapped[bool] = mapped_column(Boolean, default=False)
    outlier_score: Mapped[float] = mapped_column(Float, default=0.0)
    duration_bucket: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    computed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    video: Mapped["Video"] = relationship(back_populates="metrics")


class NicheMetrics(Base):
    __tablename__ = "niche_metrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    niche_id: Mapped[int] = mapped_column(ForeignKey("niches.id"), index=True)
    snapshot_date: Mapped[dt.date] = mapped_column(default=lambda: utcnow().date())

    creators_analyzed: Mapped[int] = mapped_column(Integer, default=0)
    videos_analyzed: Mapped[int] = mapped_column(Integer, default=0)

    mean_views: Mapped[float] = mapped_column(Float, default=0.0)
    median_views: Mapped[float] = mapped_column(Float, default=0.0)
    p90_views: Mapped[float] = mapped_column(Float, default=0.0)
    p95_views: Mapped[float] = mapped_column(Float, default=0.0)
    p99_views: Mapped[float] = mapped_column(Float, default=0.0)
    max_views: Mapped[float] = mapped_column(Float, default=0.0)
    mean_likes: Mapped[float] = mapped_column(Float, default=0.0)
    median_likes: Mapped[float] = mapped_column(Float, default=0.0)
    mean_comments: Mapped[float] = mapped_column(Float, default=0.0)
    mean_shares: Mapped[float] = mapped_column(Float, default=0.0)
    mean_engagement_rate: Mapped[float] = mapped_column(Float, default=0.0)
    views_per_follower_ratio: Mapped[float] = mapped_column(Float, default=0.0)

    viral_video_rate: Mapped[float] = mapped_column(Float, default=0.0)
    million_view_rate: Mapped[float] = mapped_column(Float, default=0.0)

    small_creators_count: Mapped[int] = mapped_column(Integer, default=0)
    small_creators_with_1m_video: Mapped[int] = mapped_column(Integer, default=0)

    growth_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    competition_score: Mapped[float] = mapped_column(Float, default=0.0)
    small_creator_success_score: Mapped[float] = mapped_column(Float, default=0.0)
    content_depth_score: Mapped[float] = mapped_column(Float, default=0.0)
    monetization_score: Mapped[float] = mapped_column(Float, default=0.0)
    trend_stability_score: Mapped[float] = mapped_column(Float, default=0.0)

    opportunity_score: Mapped[float] = mapped_column(Float, default=0.0)
    opportunity_components: Mapped[dict] = mapped_column(JSON, default=dict)

    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    confidence_label: Mapped[str] = mapped_column(String(16), default="insufficient")
    sample_size_label: Mapped[str] = mapped_column(String(16), default="insufficient")
    warnings: Mapped[list] = mapped_column(JSON, default=list)

    computed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (UniqueConstraint("niche_id", "snapshot_date", name="uq_niche_snapshot_day"),)


class TrendSnapshot(Base):
    __tablename__ = "trend_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    niche_id: Mapped[int] = mapped_column(ForeignKey("niches.id"), index=True)
    snapshot_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    new_creators_count: Mapped[int] = mapped_column(Integer, default=0)
    new_hashtags: Mapped[list] = mapped_column(JSON, default=list)
    new_viral_videos: Mapped[list] = mapped_column(JSON, default=list)
    new_sounds: Mapped[list] = mapped_column(JSON, default=list)
    new_formats_detected: Mapped[list] = mapped_column(JSON, default=list)

    views_total: Mapped[float] = mapped_column(Float, default=0.0)
    views_delta_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    competition_score: Mapped[float] = mapped_column(Float, default=0.0)
    trend_status: Mapped[str] = mapped_column(String(16), default="stable")

    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Hashtag(Base):
    __tablename__ = "hashtags"

    id: Mapped[int] = mapped_column(primary_key=True)
    tag: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    niche_id: Mapped[Optional[int]] = mapped_column(ForeignKey("niches.id"), nullable=True, index=True)

    videos_count: Mapped[int] = mapped_column(Integer, default=0)
    creators_count: Mapped[int] = mapped_column(Integer, default=0)
    median_views: Mapped[float] = mapped_column(Float, default=0.0)
    growth_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    competition_score: Mapped[float] = mapped_column(Float, default=0.0)
    small_creator_performance: Mapped[float] = mapped_column(Float, default=0.0)
    opportunity_score: Mapped[float] = mapped_column(Float, default=0.0)

    first_seen: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    computed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class MonetizationModel(Base):
    __tablename__ = "monetization_models"

    id: Mapped[int] = mapped_column(primary_key=True)
    niche_id: Mapped[int] = mapped_column(ForeignKey("niches.id"), index=True)
    model_type: Mapped[str] = mapped_column(String(32))
    fit_score: Mapped[float] = mapped_column(Float, default=0.0)
    certainty: Mapped[str] = mapped_column(String(16), default="unknown")
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    examples: Mapped[list] = mapped_column(JSON, default=list)
    computed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    __table_args__ = (UniqueConstraint("niche_id", "model_type", name="uq_niche_model_type"),)


class CaseStudy(Base):
    __tablename__ = "case_studies"

    id: Mapped[int] = mapped_column(primary_key=True)
    creator_id: Mapped[str] = mapped_column(ForeignKey("creators.creator_id"), index=True)
    niche_id: Mapped[Optional[int]] = mapped_column(ForeignKey("niches.id"), nullable=True, index=True)
    sub_niche_id: Mapped[Optional[int]] = mapped_column(ForeignKey("niches.id"), nullable=True)

    followers: Mapped[int] = mapped_column(Integer, default=0)
    videos_analyzed: Mapped[int] = mapped_column(Integer, default=0)
    median_views: Mapped[float] = mapped_column(Float, default=0.0)
    p90_views: Mapped[float] = mapped_column(Float, default=0.0)
    best_video_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    best_video_views: Mapped[float] = mapped_column(Float, default=0.0)
    videos_above_100k: Mapped[int] = mapped_column(Integer, default=0)
    videos_above_1m: Mapped[int] = mapped_column(Integer, default=0)
    viral_multiple: Mapped[float] = mapped_column(Float, default=0.0)
    avg_engagement_rate: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_growth: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    dominant_format: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    dominant_hook: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    avg_duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    posting_frequency_per_week: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    opportunity_level: Mapped[str] = mapped_column(String(16), default="MEDIUM")
    is_hidden_winner: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    generated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    rule_type: Mapped[str] = mapped_column(String(32))
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    niche_id: Mapped[Optional[int]] = mapped_column(ForeignKey("niches.id"), nullable=True, index=True)
    creator_id: Mapped[Optional[str]] = mapped_column(ForeignKey("creators.creator_id"), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_checked_at: Mapped[Optional[dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_triggered_at: Mapped[Optional[dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    trigger_count: Mapped[int] = mapped_column(Integer, default=0)


class AlertEvent(Base):
    __tablename__ = "alert_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id"), index=True)
    message: Mapped[str] = mapped_column(Text)
    context: Mapped[dict] = mapped_column(JSON, default=dict)
    triggered_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
