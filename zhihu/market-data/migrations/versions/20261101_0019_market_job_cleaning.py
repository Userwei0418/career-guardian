"""Add cleaning/normalisation flags to market_jobs and market_companies.

Columns are filled by zhihu-backend/scripts/clean_market_jobs.py (idempotent).
Nothing is deleted; duplicates/announcements/stale rows are only flagged.

Revision ID: 20261101_0019
Revises: 20260819_0018
"""

from alembic import context, op
import sqlalchemy as sa


revision = "20261101_0019"
down_revision = "20260819_0018"
branch_labels = None
depends_on = None

JOB_COLUMNS = [
    sa.Column("clean_title", sa.String(255), nullable=True),
    sa.Column("norm_city", sa.String(50), nullable=True),
    sa.Column("norm_province", sa.String(50), nullable=True),
    sa.Column("norm_salary_min", sa.Integer, nullable=True),
    sa.Column("norm_salary_max", sa.Integer, nullable=True),
    sa.Column("norm_salary_months", sa.Integer, nullable=True),
    sa.Column("norm_education", sa.String(20), nullable=True),
    sa.Column("norm_experience_min_years", sa.Integer, nullable=True),
    sa.Column("norm_category", sa.String(50), nullable=True),
    sa.Column("norm_direction", sa.String(50), nullable=True),
    sa.Column("norm_category_path", sa.String(100), nullable=True),
    sa.Column("norm_recruit_type", sa.String(10), nullable=True),
    sa.Column("is_announcement", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("is_stale", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("effective_status", sa.String(20), nullable=True),
    sa.Column("freshness_at", sa.DateTime, nullable=True),
    sa.Column("stale_days", sa.Integer, nullable=True),
    sa.Column("dup_group_id", sa.Integer, nullable=True),
    sa.Column("dup_group_size", sa.Integer, nullable=True),
    sa.Column("is_canonical", sa.Boolean, nullable=False, server_default=sa.true()),
    sa.Column("canonical_company_id", sa.Integer, nullable=True),
    sa.Column("clean_version", sa.String(30), nullable=True),
    sa.Column("cleaned_at", sa.DateTime, nullable=True),
]
JOB_INDEXES = [
    ("ix_market_jobs_clean_list", ["is_canonical", "is_announcement", "is_stale", "freshness_at", "id"]),
    ("ix_market_jobs_norm_city_fresh", ["norm_city", "freshness_at"]),
    ("ix_market_jobs_norm_category_fresh", ["norm_category", "norm_direction", "freshness_at"]),
    ("ix_market_jobs_dup_group", ["dup_group_id"]),
    ("ix_market_jobs_canonical_company", ["canonical_company_id"]),
    ("ix_market_jobs_last_seen", ["last_seen_at", "id"]),
]


def selected_domain() -> str:
    domain = context.get_x_argument(as_dictionary=True).get("domain")
    if domain not in {"staging", "raw", "core"}:
        raise RuntimeError("Migration requires -x domain=staging|raw|core")
    return domain


def upgrade(**_: object) -> None:
    if selected_domain() != "core":
        return
    insp = sa.inspect(op.get_bind())
    existing = {c["name"] for c in insp.get_columns("market_jobs")}
    for column in JOB_COLUMNS:
        if column.name not in existing:
            op.add_column("market_jobs", column)
    idx = {i["name"] for i in insp.get_indexes("market_jobs")}
    for name, cols in JOB_INDEXES:
        if name not in idx:
            op.create_index(name, "market_jobs", cols)
    ccols = {c["name"] for c in insp.get_columns("market_companies")}
    if "canonical_company_id" not in ccols:
        op.add_column("market_companies", sa.Column("canonical_company_id", sa.Integer, nullable=True))
        op.create_index("ix_market_companies_canonical", "market_companies", ["canonical_company_id"])


def downgrade(**_: object) -> None:
    if selected_domain() != "core":
        return
    op.drop_index("ix_market_companies_canonical", table_name="market_companies")
    op.drop_column("market_companies", "canonical_company_id")
    for name, _cols in JOB_INDEXES:
        op.drop_index(name, table_name="market_jobs")
    for column in JOB_COLUMNS:
        op.drop_column("market_jobs", column.name)
