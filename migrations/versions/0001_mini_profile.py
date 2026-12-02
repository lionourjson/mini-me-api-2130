"""Create mini profile, enterprise, upload and audit tables."""
from alembic import op
import sqlalchemy as sa

revision = "0001_mini_profile"
down_revision = None
branch_labels = None
depends_on = None


def _common_columns():
    return [
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    ]


def upgrade() -> None:
    op.create_table("mini_enterprises", *_common_columns(),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("short_name", sa.String(80)), sa.Column("logo_url", sa.Text()),
        sa.Column("industry_tags", sa.JSON(), nullable=False), sa.Column("street_name", sa.String(200)),
        sa.Column("member_level", sa.String(60)))
    op.create_table("mini_member_profiles", *_common_columns(),
        sa.Column("nickname", sa.String(20)), sa.Column("avatar_url", sa.Text()),
        sa.Column("position", sa.String(20)), sa.Column("bio", sa.String(200)),
        sa.Column("auth_status", sa.String(30), nullable=False), sa.Column("enterprise_role", sa.String(60)),
        sa.Column("phone_bound", sa.Boolean(), nullable=False),
        sa.Column("has_pending_enterprise_change", sa.Boolean(), nullable=False),
        sa.Column("enterprise_id", sa.Uuid(), sa.ForeignKey("mini_enterprises.id")))
    op.create_table("mini_uploaded_files", *_common_columns(),
        sa.Column("owner_id", sa.Uuid(), nullable=False), sa.Column("url", sa.Text(), nullable=False, unique=True))
    op.create_index("ix_mini_uploaded_files_owner_id", "mini_uploaded_files", ["owner_id"])
    op.create_table("mini_profile_audit_logs", *_common_columns(),
        sa.Column("actor_id", sa.Uuid(), nullable=False), sa.Column("field_name", sa.String(40), nullable=False),
        sa.Column("old_value", sa.Text()), sa.Column("new_value", sa.Text()))
    op.create_index("ix_mini_member_profiles_org_id", "mini_member_profiles", ["org_id"])
    op.create_index("ix_mini_member_profiles_site_id", "mini_member_profiles", ["site_id"])
    op.create_index("ix_mini_profile_audit_logs_org_id", "mini_profile_audit_logs", ["org_id"])
    op.create_index("ix_mini_profile_audit_logs_site_id", "mini_profile_audit_logs", ["site_id"])


def downgrade() -> None:
    op.drop_index("ix_mini_profile_audit_logs_site_id", table_name="mini_profile_audit_logs")
    op.drop_index("ix_mini_profile_audit_logs_org_id", table_name="mini_profile_audit_logs")
    op.drop_table("mini_profile_audit_logs")
    op.drop_index("ix_mini_uploaded_files_owner_id", table_name="mini_uploaded_files")
    op.drop_table("mini_uploaded_files")
    op.drop_table("mini_member_profiles")
    op.drop_table("mini_enterprises")
