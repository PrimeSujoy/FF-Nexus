"""Complete ORM schema for FF Nexus."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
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

from backend.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(24), default="viewer")  # admin | operator | viewer
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_username: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(64), index=True)
    resource_type: Mapped[str] = mapped_column(String(64))
    resource_id: Mapped[str] = mapped_column(String(128), default="")
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    ip_address: Mapped[str] = mapped_column(String(64), default="127.0.0.1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class Region(Base):
    __tablename__ = "regions"

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    cluster: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="active")
    supported_editions_json: Mapped[str] = mapped_column(Text, default="[]")
    shared_infra_with: Mapped[str] = mapped_column(String(64), default="")
    isolation_policy: Mapped[str] = mapped_column(String(128), default="strict")
    notes: Mapped[str] = mapped_column(Text, default="")


class Player(Base):
    __tablename__ = "players"
    __table_args__ = (UniqueConstraint("uid", "region_code", name="uq_player_uid_region"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uid: Mapped[str] = mapped_column(String(32), index=True)
    region_code: Mapped[str] = mapped_column(ForeignKey("regions.code"), index=True)
    nickname: Mapped[str] = mapped_column(String(64))
    level: Mapped[int] = mapped_column(Integer, default=1)
    exp: Mapped[int] = mapped_column(Integer, default=0)
    current_likes: Mapped[int] = mapped_column(Integer, default=0)
    previous_likes: Mapped[int] = mapped_column(Integer, default=0)
    guild_uid: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    guild_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    rank_br: Mapped[int] = mapped_column(Integer, default=0)
    rank_cs: Mapped[int] = mapped_column(Integer, default=0)
    data_source: Mapped[str] = mapped_column(String(32), default="simulated")
    last_synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    likes_history: Mapped[list["PlayerLikesHistory"]] = relationship(
        back_populates="player", cascade="all, delete-orphan"
    )


class PlayerLikesHistory(Base):
    __tablename__ = "player_likes_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    likes_count: Mapped[int] = mapped_column(Integer)
    delta: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String(32), default="simulated")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    player: Mapped["Player"] = relationship(back_populates="likes_history")


class VirtualGuestAccount(Base):
    """Strictly isolated local simulated guest accounts used only in sandbox simulations."""

    __tablename__ = "virtual_guest_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guest_uid: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    identity_hash: Mapped[str] = mapped_column(String(64), unique=True)
    region_code: Mapped[str] = mapped_column(String(16), index=True)
    status: Mapped[str] = mapped_column(String(24), default="ready")  # ready | active | cooldown | retired
    likes_sent_count: Mapped[int] = mapped_column(Integer, default=0)
    last_active_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LikeSimulationRun(Base):
    __tablename__ = "like_simulation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target_uid: Mapped[str] = mapped_column(String(32), index=True)
    region_code: Mapped[str] = mapped_column(String(16))
    requested_likes: Mapped[int] = mapped_column(Integer)
    accepted_likes: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_blocked: Mapped[int] = mapped_column(Integer, default=0)
    rate_limited_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    concurrency: Mapped[int] = mapped_column(Integer, default=10)
    status: Mapped[str] = mapped_column(String(24), default="completed")
    duration_ms: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LikeSimulationEvent(Base):
    __tablename__ = "like_simulation_events"
    __table_args__ = (
        Index("ix_like_sim_lookup", "guest_uid", "target_uid", "region_code", "event_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("like_simulation_runs.id", ondelete="CASCADE"), index=True
    )
    guest_uid: Mapped[str] = mapped_column(String(32))
    target_uid: Mapped[str] = mapped_column(String(32))
    region_code: Mapped[str] = mapped_column(String(16))
    event_status: Mapped[str] = mapped_column(String(24))  # accepted | duplicate | rate_limited | failed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ManagedAccount(Base):
    __tablename__ = "managed_accounts"
    __table_args__ = (
        UniqueConstraint("account_uid", "region_code", "account_kind", name="uq_managed_account"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_uid: Mapped[str] = mapped_column(String(32), index=True)
    region_code: Mapped[str] = mapped_column(ForeignKey("regions.code"), index=True)
    account_kind: Mapped[str] = mapped_column(String(24), default="simulated")  # simulated | authorized
    label: Mapped[str] = mapped_column(String(64), default="")
    nickname: Mapped[str] = mapped_column(String(64), default="")
    level: Mapped[int] = mapped_column(Integer, default=1)
    exp: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(24), default="active")  # active | paused | expired | disabled
    health_score: Mapped[int] = mapped_column(Integer, default=100)
    encrypted_secret: Mapped[str] = mapped_column(Text, default="")
    session_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    group_tag: Mapped[str] = mapped_column(String(64), default="default")
    guild_id: Mapped[Optional[int]] = mapped_column(ForeignKey("guilds.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Guild(Base):
    __tablename__ = "guilds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_uid: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(64))
    region_code: Mapped[str] = mapped_column(ForeignKey("regions.code"), index=True)
    level: Mapped[int] = mapped_column(Integer, default=1)
    activity_points: Mapped[int] = mapped_column(Integer, default=0)
    weekly_activity_target: Mapped[int] = mapped_column(Integer, default=10000)
    glory_points: Mapped[int] = mapped_column(Integer, default=0)
    daily_glory_cap: Mapped[int] = mapped_column(Integer, default=2000)
    daily_glory_earned: Mapped[int] = mapped_column(Integer, default=0)
    guild_wars_points: Mapped[int] = mapped_column(Integer, default=0)
    dog_tags_total: Mapped[int] = mapped_column(Integer, default=0)
    max_members: Mapped[int] = mapped_column(Integer, default=30)
    data_source: Mapped[str] = mapped_column(String(32), default="simulated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class GuildMember(Base):
    __tablename__ = "guild_members"
    __table_args__ = (UniqueConstraint("guild_id", "player_uid", name="uq_guild_member"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(ForeignKey("guilds.id", ondelete="CASCADE"), index=True)
    player_uid: Mapped[str] = mapped_column(String(32), index=True)
    nickname: Mapped[str] = mapped_column(String(64))
    role: Mapped[str] = mapped_column(String(24), default="member")  # leader | officer | member
    is_veteran: Mapped[bool] = mapped_column(Boolean, default=False)
    daily_activity: Mapped[int] = mapped_column(Integer, default=0)
    weekly_activity: Mapped[int] = mapped_column(Integer, default=0)
    glory_contributed: Mapped[int] = mapped_column(Integer, default=0)
    personal_dog_tags: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class GuildContribution(Base):
    __tablename__ = "guild_contributions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(ForeignKey("guilds.id", ondelete="CASCADE"), index=True)
    player_uid: Mapped[str] = mapped_column(String(32), index=True)
    period_type: Mapped[str] = mapped_column(String(16))  # daily | weekly
    period_key: Mapped[str] = mapped_column(String(24), index=True)
    activity_points: Mapped[int] = mapped_column(Integer, default=0)
    glory_points: Mapped[int] = mapped_column(Integer, default=0)
    guild_wars_points: Mapped[int] = mapped_column(Integer, default=0)
    dog_tags: Mapped[int] = mapped_column(Integer, default=0)
    matches_played: Mapped[int] = mapped_column(Integer, default=0)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Squad(Base):
    __tablename__ = "squads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64))
    guild_id: Mapped[int] = mapped_column(ForeignKey("guilds.id", ondelete="CASCADE"), index=True)
    region_code: Mapped[str] = mapped_column(ForeignKey("regions.code"))
    status: Mapped[str] = mapped_column(String(32), default="IDLE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SquadMember(Base):
    __tablename__ = "squad_members"
    __table_args__ = (UniqueConstraint("squad_id", "slot_number", name="uq_squad_slot"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    squad_id: Mapped[int] = mapped_column(ForeignKey("squads.id", ondelete="CASCADE"), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("managed_accounts.id", ondelete="CASCADE"))
    slot_number: Mapped[int] = mapped_column(Integer)  # 1..4
    role: Mapped[str] = mapped_column(String(16), default="member")  # leader | member
    is_ready: Mapped[bool] = mapped_column(Boolean, default=True)
    is_connected: Mapped[bool] = mapped_column(Boolean, default=True)


class MatchSimulation(Base):
    __tablename__ = "match_simulations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    squad_id: Mapped[int] = mapped_column(ForeignKey("squads.id", ondelete="CASCADE"), index=True)
    guild_id: Mapped[int] = mapped_column(ForeignKey("guilds.id", ondelete="CASCADE"), index=True)
    state: Mapped[str] = mapped_column(String(32), default="IDLE")
    cycle_number: Mapped[int] = mapped_column(Integer, default=1)
    cycles_target: Mapped[int] = mapped_column(Integer, default=1)
    match_duration_sec: Mapped[float] = mapped_column(Float, default=2.0)
    continuous: Mapped[bool] = mapped_column(Boolean, default=False)
    simulate_disconnect: Mapped[bool] = mapped_column(Boolean, default=False)
    simulate_inactivity: Mapped[bool] = mapped_column(Boolean, default=False)
    exp_awarded: Mapped[int] = mapped_column(Integer, default=0)
    activity_awarded: Mapped[int] = mapped_column(Integer, default=0)
    glory_awarded: Mapped[int] = mapped_column(Integer, default=0)
    dog_tags_awarded: Mapped[int] = mapped_column(Integer, default=0)
    failure_reason: Mapped[str] = mapped_column(String(256), default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BackgroundTaskRecord(Base):
    __tablename__ = "background_tasks"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    task_type: Mapped[str] = mapped_column(String(32), index=True)
    name: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    progress_pct: Mapped[float] = mapped_column(Float, default=0.0)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    error_message: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(32), index=True)
    level: Mapped[str] = mapped_column(String(16), default="info")
    message: Mapped[str] = mapped_column(Text)
    context_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
