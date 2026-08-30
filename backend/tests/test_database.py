import datetime as dt

import pytest
from sqlalchemy.exc import IntegrityError

from app.database.models import Creator, Niche, NicheMetrics, Video


def test_creator_id_is_unique(db_session):
    db_session.add(Creator(creator_id="dup:1", username="a", source="mock"))
    db_session.commit()
    db_session.add(Creator(creator_id="dup:1", username="b", source="mock"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_video_id_is_unique(db_session):
    creator = Creator(creator_id="c:1", username="a", source="mock")
    db_session.add(creator)
    db_session.flush()
    now = dt.datetime.now(dt.timezone.utc)
    db_session.add(Video(video_id="v:1", creator_id="c:1", source="mock", posted_at=now, views=100))
    db_session.commit()
    db_session.add(Video(video_id="v:1", creator_id="c:1", source="mock", posted_at=now, views=200))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_creator_video_relationship(db_session):
    creator = Creator(creator_id="c:2", username="b", source="mock", followers=1000)
    db_session.add(creator)
    db_session.flush()
    now = dt.datetime.now(dt.timezone.utc)
    db_session.add_all([
        Video(video_id="v:2a", creator_id="c:2", source="mock", posted_at=now, views=10),
        Video(video_id="v:2b", creator_id="c:2", source="mock", posted_at=now, views=20),
    ])
    db_session.commit()
    db_session.refresh(creator)
    assert len(creator.videos) == 2
    assert {v.video_id for v in creator.videos} == {"v:2a", "v:2b"}


def test_niche_metrics_unique_per_day(db_session):
    niche = Niche(slug="test-niche", name="Test Niche")
    db_session.add(niche)
    db_session.flush()
    today = dt.date.today()
    db_session.add(NicheMetrics(niche_id=niche.id, snapshot_date=today, opportunity_score=50.0))
    db_session.commit()
    db_session.add(NicheMetrics(niche_id=niche.id, snapshot_date=today, opportunity_score=60.0))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_niche_self_referential_parent_child(db_session):
    parent = Niche(slug="parent-niche", name="Parent")
    db_session.add(parent)
    db_session.flush()
    child = Niche(slug="parent-niche__child", name="Child", parent_niche_id=parent.id, is_sub_niche=True)
    db_session.add(child)
    db_session.commit()
    db_session.refresh(parent)
    assert len(parent.children) == 1
    assert parent.children[0].slug == "parent-niche__child"
