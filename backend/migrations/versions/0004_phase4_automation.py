"""Add Phase 4 automation engine and lifecycle tables.

Revision ID: 0004_phase4_automation
Revises: 0003_phase3_payroll_documents
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_phase4_automation"
down_revision = "0003_phase3_payroll_documents"
branch_labels = None
depends_on = None
u = sa.Uuid(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "checklist_templates",
        sa.Column("id", u, primary_key=True),
        sa.Column("code", sa.String(60), unique=True, nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("employment_type", sa.String(30), nullable=False),
        sa.Column("process_type", sa.String(30), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "checklist_template_items",
        sa.Column("id", u, primary_key=True),
        sa.Column("template_id", u, sa.ForeignKey("checklist_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("owner_role", sa.String(40), nullable=False),
        sa.Column("is_required", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_checklist_template_items_template_id", "checklist_template_items", ["template_id"])

    op.create_table(
        "employee_checklists",
        sa.Column("id", u, primary_key=True),
        sa.Column("employee_id", u, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False),
        sa.Column("process_type", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_employee_checklists_employee_id", "employee_checklists", ["employee_id"])

    op.create_table(
        "employee_checklist_items",
        sa.Column("id", u, primary_key=True),
        sa.Column("checklist_id", u, sa.ForeignKey("employee_checklists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("template_item_id", u, sa.ForeignKey("checklist_template_items.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("assigned_to", u, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_employee_checklist_items_checklist_id", "employee_checklist_items", ["checklist_id"])

    op.create_table(
        "access_requests",
        sa.Column("id", u, primary_key=True),
        sa.Column("employee_id", u, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("systems", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("requested_by", u, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("approved_by", u, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("executed_at", sa.DateTime(timezone=True)),
        sa.Column("adapter_result", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_access_requests_employee_id", "access_requests", ["employee_id"])

    op.create_table(
        "domain_events",
        sa.Column("id", u, primary_key=True),
        sa.Column("event_type", sa.String(80), nullable=False),
        sa.Column("aggregate_type", sa.String(60), nullable=False),
        sa.Column("aggregate_id", sa.String(80), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("idempotency_key", sa.String(160), unique=True, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_domain_events_event_type", "domain_events", ["event_type"])
    op.create_index("ix_domain_events_status", "domain_events", ["status"])
    op.create_index("ix_domain_events_created_at", "domain_events", ["created_at"])

    op.create_table(
        "automation_rules",
        sa.Column("id", u, primary_key=True),
        sa.Column("code", sa.String(80), unique=True, nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("trigger_type", sa.String(80), nullable=False),
        sa.Column("configuration", sa.JSON(), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False),
        sa.Column("created_by", u, sa.ForeignKey("users.id", ondelete="SET NULL")),
    )
    op.create_index("ix_automation_rules_trigger_type", "automation_rules", ["trigger_type"])

    op.create_table(
        "automation_runs",
        sa.Column("id", u, primary_key=True),
        sa.Column("rule_id", u, sa.ForeignKey("automation_rules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_id", u, sa.ForeignKey("domain_events.id", ondelete="SET NULL")),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("summary", sa.Text()),
        sa.Column("error_message", sa.Text()),
    )
    op.create_index("ix_automation_runs_rule_id", "automation_runs", ["rule_id"])
    op.create_index("ix_automation_runs_event_id", "automation_runs", ["event_id"])
    op.create_index("ix_automation_runs_status", "automation_runs", ["status"])

    op.create_table(
        "mock_email_logs",
        sa.Column("id", u, primary_key=True),
        sa.Column("recipient_email", sa.String(255), nullable=False),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("mock_email_logs")
    op.drop_table("automation_runs")
    op.drop_table("automation_rules")
    op.drop_table("domain_events")
    op.drop_table("access_requests")
    op.drop_table("employee_checklist_items")
    op.drop_table("employee_checklists")
    op.drop_table("checklist_template_items")
    op.drop_table("checklist_templates")
