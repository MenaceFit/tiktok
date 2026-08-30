"""Provider -> normalizer -> database ingestion.

Deliberately creator-centric (spec section 4): rather than pulling
whatever videos rank highest, it samples the niche's creator roster
across follower buckets first, then pulls each creator's own videos —
the only way to see whether small accounts are punching above their
weight, rather than just seeing which videos are biggest.
"""
from __future__ import annotations

import datetime as dt
import logging
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.analytics.hooks_formats import classify_format, classify_hook
from app.config import get_settings
from app.database.models import Creator, DataSource, Niche, Video
from app.providers.base import CreatorRecord, TikTokDataProvider, VideoRecord
from app.providers.factory import get_provider
from app.taxonomy import NicheContext, resolve_niche_context

logger = logging.getLogger("viral_niches.ingestion")


@dataclass
class IngestionSummary:
    niche_id: int
    niche_slug: str
    creators_seen: int
    videos_seen: int
    videos_created: int
    videos_updated: int


def get_or_create_niche(db: Session, ctx: NicheContext) -> Niche:
    niche = db.query(Niche).filter_by(slug=ctx.key).one_or_none()
    if niche is not None:
        return niche

    parent_id = None
    if ctx.parent_key:
        parent = db.query(Niche).filter_by(slug=ctx.parent_key).one_or_none()
        if parent is None:
            parent = Niche(slug=ctx.parent_key, name=ctx.parent_key.replace("_", " ").title(), category=ctx.category)
            db.add(parent)
            db.flush()
        parent_id = parent.id

    niche = Niche(
        slug=ctx.key, name=ctx.label, category=ctx.category, parent_niche_id=parent_id,
        is_sub_niche=ctx.parent_key is not None, keywords=ctx.keywords, hashtags=ctx.hashtags,
    )
    db.add(niche)
    db.flush()
    return niche


def upsert_creator(db: Session, record: CreatorRecord, niche_id: int, existing: dict[str, Creator] = None) -> Creator:
    existing = existing if existing is not None else {}
    creator = existing.get(record.creator_id)
    if creator is None:
        creator = Creator(creator_id=record.creator_id, username=record.username, source=record.source)
        db.add(creator)
        existing[record.creator_id] = creator

    creator.username = record.username
    creator.display_name = record.display_name
    creator.followers = record.followers
    creator.following = record.following
    creator.likes_total = record.likes_total
    creator.videos_count = record.videos_count
    creator.verified = record.verified
    creator.bio = record.bio
    creator.region = record.region
    creator.account_created_at = record.account_created_at
    if creator.primary_niche_id is None:
        creator.primary_niche_id = niche_id
    creator.updated_at = dt.datetime.now(dt.timezone.utc)
    return creator


def upsert_video(db: Session, record: VideoRecord, niche: Niche, existing: dict[str, Video] = None) -> tuple[Video, bool]:
    existing = existing if existing is not None else {}
    video = existing.get(record.video_id)
    created = video is None
    if video is None:
        video = Video(video_id=record.video_id, creator_id=record.creator_id, source=record.source)
        db.add(video)
        existing[record.video_id] = video

    video.caption = record.caption
    video.hook_text = record.hook_text
    video.hashtags = record.hashtags
    video.views = record.views
    video.likes = record.likes
    video.comments = record.comments
    video.shares = record.shares
    video.duration_seconds = record.duration_seconds
    video.posted_at = record.posted_at
    video.url = record.url
    video.music_name = record.music_name
    video.language = record.language
    video.region = record.region
    video.niche_id = niche.id
    video.format = record.true_format or classify_format(record.caption, record.duration_seconds)
    video.hook_type = record.true_hook_type or classify_hook(record.hook_text or record.caption)
    video.collected_at = dt.datetime.now(dt.timezone.utc)
    return video, created


def _record_data_source_sync(db: Session, provider_name: str) -> None:
    source = db.query(DataSource).filter_by(name=provider_name).one_or_none()
    if source is None:
        source = DataSource(name=provider_name, provider=provider_name)
        db.add(source)
    source.status = "ok"
    source.last_sync_at = dt.datetime.now(dt.timezone.utc)


def ingest_niche(
    db: Session,
    query: str,
    provider: TikTokDataProvider = None,
    max_creators: int = None,
    max_videos_per_creator: int = None,
) -> IngestionSummary:
    settings = get_settings()
    provider = provider or get_provider()
    max_creators = max_creators or settings.max_creators_per_niche
    max_videos_per_creator = max_videos_per_creator or settings.max_videos_per_creator

    ctx = resolve_niche_context(query)
    niche = get_or_create_niche(db, ctx)

    logger.info("Ingestion started: niche=%s provider=%s max_creators=%s", ctx.key, provider.name, max_creators)

    creators = provider.search_creators(query, limit=max_creators)
    videos_seen = created = updated = 0

    # Preload everything that might already exist in bulk (spec section 56:
    # never do one query/insert per record) instead of a SELECT per row.
    creator_ids = [c.creator_id for c in creators]
    existing_creators = (
        {c.creator_id: c for c in db.query(Creator).filter(Creator.creator_id.in_(creator_ids)).all()}
        if creator_ids else {}
    )

    for creator_record in creators:
        upsert_creator(db, creator_record, niche.id, existing_creators)
        creator_videos = provider.get_creator_videos(creator_record.username, limit=max_videos_per_creator)

        video_ids = [v.video_id for v in creator_videos]
        existing_videos = (
            {v.video_id: v for v in db.query(Video).filter(Video.video_id.in_(video_ids)).all()}
            if video_ids else {}
        )
        for video_record in creator_videos:
            _, was_created = upsert_video(db, video_record, niche, existing_videos)
            videos_seen += 1
            created += int(was_created)
            updated += int(not was_created)

    _record_data_source_sync(db, provider.name)
    db.commit()

    logger.info(
        "Ingestion completed: niche=%s creators=%s videos_seen=%s created=%s updated=%s",
        ctx.key, len(creators), videos_seen, created, updated,
    )

    return IngestionSummary(
        niche_id=niche.id, niche_slug=niche.slug, creators_seen=len(creators),
        videos_seen=videos_seen, videos_created=created, videos_updated=updated,
    )
