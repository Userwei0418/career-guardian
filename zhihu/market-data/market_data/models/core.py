from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import false, func, true

from market_data.db import CoreBase


class JobFamily(CoreBase):
    __tablename__ = "market_job_families"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str] = mapped_column(String(30), nullable=False, default="v1")


class City(CoreBase):
    __tablename__ = "market_cities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    province: Mapped[str | None] = mapped_column(String(100), nullable=True)
    version: Mapped[str] = mapped_column(String(30), nullable=False, default="v1")


class Skill(CoreBase):
    __tablename__ = "market_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    aliases: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    version: Mapped[str] = mapped_column(String(30), nullable=False, default="v1")


class RecruitmentType(CoreBase):
    __tablename__ = "market_recruitment_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str] = mapped_column(String(30), nullable=False, default="v1")


class Company(CoreBase):
    __tablename__ = "market_companies"
    __table_args__ = (Index("ix_market_companies_canonical", "canonical_company_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    normalized_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    legacy_company_id: Mapped[int | None] = mapped_column(Integer, nullable=True, unique=True)
    alias_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    short_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    website_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    career_page_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    company_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    size_range: Mapped[str | None] = mapped_column(String(100), nullable=True)
    headquarters: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    canonical_company_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )


class Job(CoreBase):
    __tablename__ = "market_jobs"
    __table_args__ = (
        Index("ix_market_jobs_order", "quality_score", "last_seen_at", "id"),
        Index("ix_market_jobs_clean_list", "is_canonical", "is_announcement", "is_stale", "freshness_at", "id"),
        Index("ix_market_jobs_norm_city_fresh", "norm_city", "freshness_at"),
        Index("ix_market_jobs_norm_category_fresh", "norm_category", "norm_direction", "freshness_at"),
        Index("ix_market_jobs_last_seen", "last_seen_at", "id"),
        Index("ix_market_jobs_dup_group", "dup_group_id"),
        Index("ix_market_jobs_canonical_company", "canonical_company_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("market_companies.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    identity_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    legacy_job_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_title: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    job_family_id: Mapped[int | None] = mapped_column(
        ForeignKey("market_job_families.id", ondelete="SET NULL"), nullable=True, index=True
    )
    city_id: Mapped[int | None] = mapped_column(
        ForeignKey("market_cities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    recruitment_type_id: Mapped[int | None] = mapped_column(
        ForeignKey("market_recruitment_types.id", ondelete="SET NULL"), nullable=True, index=True
    )
    location_text: Mapped[str | None] = mapped_column(String(500), nullable=True)
    department: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_category: Mapped[str | None] = mapped_column(String(255), nullable=True)
    employment_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    province: Mapped[str | None] = mapped_column(String(100), nullable=True)
    district: Mapped[str | None] = mapped_column(String(100), nullable=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    education_requirement: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    education_level: Mapped[str | None] = mapped_column(String(100), nullable=True)
    experience_requirement: Mapped[str | None] = mapped_column(String(255), nullable=True)
    experience_min_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    experience_max_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    responsibilities: Mapped[str | None] = mapped_column(Text, nullable=True)
    benefits: Mapped[str | None] = mapped_column(Text, nullable=True)
    major_requirement: Mapped[str | None] = mapped_column(Text, nullable=True)
    language_requirement: Mapped[str | None] = mapped_column(String(500), nullable=True)
    certificate_requirement: Mapped[str | None] = mapped_column(String(500), nullable=True)
    work_time: Mapped[str | None] = mapped_column(String(255), nullable=True)
    salary_payment: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry_requirement: Mapped[str | None] = mapped_column(String(500), nullable=True)
    job_level: Mapped[str | None] = mapped_column(String(100), nullable=True)
    salary_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_period: Mapped[str] = mapped_column(String(20), nullable=False, default="unknown")
    salary_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_currency: Mapped[str] = mapped_column(String(20), nullable=False, default="CNY")
    apply_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    detail_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    quality_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    quality_grade: Mapped[str] = mapped_column(String(20), nullable=False, default="C")
    quality_reasons: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    gate_policy_version: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    gate_evaluated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    # --- cleaning layer (migration 20261101_0019, filled by scripts/clean_market_jobs.py) ---
    clean_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    norm_city: Mapped[str | None] = mapped_column(String(50), nullable=True)
    norm_province: Mapped[str | None] = mapped_column(String(50), nullable=True)
    norm_salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    norm_salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    norm_salary_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    norm_education: Mapped[str | None] = mapped_column(String(20), nullable=True)
    norm_experience_min_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    norm_category: Mapped[str | None] = mapped_column(String(50), nullable=True)
    norm_direction: Mapped[str | None] = mapped_column(String(50), nullable=True)
    norm_category_path: Mapped[str | None] = mapped_column(String(100), nullable=True)
    norm_recruit_type: Mapped[str | None] = mapped_column(String(10), nullable=True)
    is_announcement: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())
    is_stale: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())
    effective_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    freshness_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    stale_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dup_group_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dup_group_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_canonical: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=true())
    canonical_company_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clean_version: Mapped[str | None] = mapped_column(String(30), nullable=True)
    cleaned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )


class JobSource(CoreBase):
    __tablename__ = "market_job_sources"
    __table_args__ = (
        UniqueConstraint("data_source_id", "raw_record_id", name="uq_market_job_source_raw_record"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("market_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provenance_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="live_raw", index=True
    )
    data_source_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    raw_record_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    legacy_source_record_id: Mapped[int | None] = mapped_column(Integer, nullable=True, unique=True)
    source_job_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str] = mapped_column(String(2000), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_official: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)


class JobSkill(CoreBase):
    __tablename__ = "market_job_skills"
    __table_args__ = (UniqueConstraint("job_id", "skill_id", name="uq_market_job_skill"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("market_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[int] = mapped_column(
        ForeignKey("market_skills.id", ondelete="CASCADE"), nullable=False, index=True
    )


class MarketAdminAuditLog(CoreBase):
    __tablename__ = "market_admin_audit_logs"
    __table_args__ = (
        Index("ix_market_admin_audit_entity", "entity_type", "entity_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    before_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    after_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False, index=True)


class CorePromotionBatch(CoreBase):
    __tablename__ = "market_core_promotion_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    staging_batch_id: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    pipeline_version: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")
    promoted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicate_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class RejectedLegacyJob(CoreBase):
    __tablename__ = "market_rejected_legacy_jobs"
    __table_args__ = (
        UniqueConstraint("promotion_batch_id", "legacy_job_id", name="uq_market_rejected_batch_job"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    promotion_batch_id: Mapped[int] = mapped_column(
        ForeignKey("market_core_promotion_batches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    legacy_job_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    quality_score: Mapped[int] = mapped_column(Integer, nullable=False)
    decision: Mapped[str] = mapped_column(String(20), nullable=False, default="quarantined")
    policy_version: Mapped[str] = mapped_column(String(80), nullable=False)
    reason_codes: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)


class QualityGatePolicy(CoreBase):
    __tablename__ = "market_quality_gate_policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_version: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    configuration: Mapped[dict] = mapped_column(JSON, nullable=False)
    change_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(100), nullable=False)
    published_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    preview_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    previewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )


class MarketInsightSnapshot(CoreBase):
    __tablename__ = "market_insight_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scope_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
