"""Create the FAP Copilot initial schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-05
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("roll_number", sa.String(30), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table(
        "families",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_code", sa.String(30), nullable=False),
        sa.Column("village_name", sa.String(120), nullable=False),
        sa.Column("head_of_family", sa.String(120), nullable=False),
        sa.Column("assigned_student_id", sa.Integer(), nullable=False),
        sa.Column("faculty_mentor_id", sa.Integer(), nullable=False),
        sa.Column("total_members", sa.Integer(), nullable=False),
        sa.Column("monthly_income_inr", sa.Integer(), nullable=False),
        sa.Column("housing_type", sa.String(60), nullable=False),
        sa.Column("water_source", sa.String(60), nullable=False),
        sa.Column("sanitation_type", sa.String(60), nullable=False),
        sa.Column("risk_level", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["assigned_student_id"], ["users.id"], name="fk_families_assigned_student_id_users"),
        sa.ForeignKeyConstraint(["faculty_mentor_id"], ["users.id"], name="fk_families_faculty_mentor_id_users"),
        sa.UniqueConstraint("family_code", name="uq_families_family_code"),
    )
    op.create_index("ix_families_family_code", "families", ["family_code"], unique=True)
    op.create_table(
        "family_members",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("sex", sa.String(10), nullable=False),
        sa.Column("relation_to_head", sa.String(40), nullable=False),
        sa.Column("chronic_conditions", sa.JSON(), nullable=False),
        sa.Column("immunization_status", sa.String(40), nullable=False),
        sa.Column("is_dependent", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["family_id"], ["families.id"], name="fk_family_members_family_id_families"),
    )
    op.create_table(
        "visits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("visit_number", sa.Integer(), nullable=False),
        sa.Column("visit_date", sa.Date(), nullable=False),
        sa.Column("raw_notes", sa.Text(), nullable=False),
        sa.Column("vitals_json", sa.JSON(), nullable=False),
        sa.Column("computed_metrics_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("faculty_remarks", sa.Text(), nullable=True),
        sa.Column("client_uuid", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["family_id"], ["families.id"], name="fk_visits_family_id_families"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], name="fk_visits_student_id_users"),
    )
    op.create_index("ix_visits_client_uuid", "visits", ["client_uuid"], unique=True)
    op.create_table(
        "visit_attachments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("visit_id", sa.Integer(), nullable=False),
        sa.Column("file_type", sa.String(20), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("storage_path", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(120), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["visit_id"], ["visits.id"], name="fk_visit_attachments_visit_id_visits"),
    )
    op.create_table(
        "ai_analyses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("visit_id", sa.Integer(), nullable=False),
        sa.Column("model_name", sa.String(120), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("nmc_what_happened", sa.Text(), nullable=False),
        sa.Column("nmc_so_what", sa.Text(), nullable=False),
        sa.Column("nmc_what_next", sa.Text(), nullable=False),
        sa.Column("extracted_findings_json", sa.JSON(), nullable=False),
        sa.Column("suggested_tasks_json", sa.JSON(), nullable=False),
        sa.Column("high_risk_flags_json", sa.JSON(), nullable=False),
        sa.Column("hitl_status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["visit_id"], ["visits.id"], name="fk_ai_analyses_visit_id_visits"),
        sa.UniqueConstraint("visit_id", name="uq_ai_analyses_visit_id"),
    )
    op.create_table(
        "follow_up_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), nullable=False),
        sa.Column("visit_id", sa.Integer(), nullable=False),
        sa.Column("assigned_student_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_from_ai", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["family_id"], ["families.id"], name="fk_follow_up_tasks_family_id_families"),
        sa.ForeignKeyConstraint(["visit_id"], ["visits.id"], name="fk_follow_up_tasks_visit_id_visits"),
        sa.ForeignKeyConstraint(["assigned_student_id"], ["users.id"], name="fk_follow_up_tasks_assigned_student_id_users"),
    )
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(60), nullable=False),
        sa.Column("resource_type", sa.String(60), nullable=False),
        sa.Column("resource_id", sa.String(60), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_audit_logs_user_id_users"),
    )


def downgrade():
    op.drop_table("audit_logs")
    op.drop_table("follow_up_tasks")
    op.drop_table("ai_analyses")
    op.drop_table("visit_attachments")
    op.drop_table("visits")
    op.drop_table("family_members")
    op.drop_table("families")
    op.drop_index("ix_families_family_code", table_name="families")
    op.drop_table("families")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
