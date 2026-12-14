"""Add Phase 2 attendance, leave, notifications, and employee profile fields.

Revision ID: 0002_phase2_core_hr
Revises: 0001_phase1_foundation
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_phase2_core_hr"
down_revision = "0001_phase1_foundation"
branch_labels = None
depends_on = None

uuid_type = sa.Uuid(as_uuid=True)


def upgrade() -> None:
    op.add_column("employees", sa.Column("personal_email", sa.String(254), nullable=True))
    op.add_column("employees", sa.Column("phone", sa.String(30), nullable=True))
    op.add_column("employees", sa.Column("address", sa.String(300), nullable=True))
    op.add_column("employees", sa.Column("exit_date", sa.Date(), nullable=True))

    op.create_table(
        "attendance_records",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("employee_id", uuid_type, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("check_in_at", sa.DateTime(timezone=True)),
        sa.Column("check_out_at", sa.DateTime(timezone=True)),
        sa.Column("total_minutes", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("correction_reason", sa.Text()),
        sa.Column("corrected_by", uuid_type, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("employee_id", "work_date", name="uq_attendance_employee_work_date"),
    )
    op.create_index("ix_attendance_records_employee_id", "attendance_records", ["employee_id"])
    op.create_index("ix_attendance_records_work_date", "attendance_records", ["work_date"])

    op.create_table(
        "leave_types",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("code", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("annual_entitlement", sa.Numeric(6, 2), nullable=False),
        sa.Column("carry_forward_allowed", sa.Boolean(), nullable=False),
        sa.Column("requires_document", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "leave_balances",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("employee_id", uuid_type, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False),
        sa.Column("leave_type_id", uuid_type, sa.ForeignKey("leave_types.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("period_year", sa.Integer(), nullable=False),
        sa.Column("opening_balance", sa.Numeric(6, 2), nullable=False),
        sa.Column("accrued", sa.Numeric(6, 2), nullable=False),
        sa.Column("used", sa.Numeric(6, 2), nullable=False),
        sa.Column("pending", sa.Numeric(6, 2), nullable=False),
        sa.Column("available", sa.Numeric(6, 2), nullable=False),
        sa.UniqueConstraint("employee_id", "leave_type_id", "period_year", name="uq_leave_balance_employee_type_year"),
    )
    op.create_index("ix_leave_balances_employee_id", "leave_balances", ["employee_id"])
    op.create_table(
        "leave_requests",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("employee_id", uuid_type, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False),
        sa.Column("leave_type_id", uuid_type, sa.ForeignKey("leave_types.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("total_days", sa.Numeric(6, 2), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_leave_requests_employee_id", "leave_requests", ["employee_id"])
    op.create_table(
        "leave_approvals",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("leave_request_id", uuid_type, sa.ForeignKey("leave_requests.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("approver_user_id", uuid_type, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("decision", sa.String(30), nullable=False),
        sa.Column("comments", sa.Text()),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "leave_transactions",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("employee_id", uuid_type, sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False),
        sa.Column("leave_type_id", uuid_type, sa.ForeignKey("leave_types.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("leave_request_id", uuid_type, sa.ForeignKey("leave_requests.id", ondelete="SET NULL")),
        sa.Column("transaction_type", sa.String(30), nullable=False),
        sa.Column("days", sa.Numeric(6, 2), nullable=False),
        sa.Column("balance_after", sa.Numeric(6, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_leave_transactions_employee_id", "leave_transactions", ["employee_id"])

    op.create_table(
        "notifications",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("user_id", uuid_type, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("body", sa.String(500), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"])


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_index("ix_leave_transactions_employee_id", table_name="leave_transactions")
    op.drop_table("leave_transactions")
    op.drop_table("leave_approvals")
    op.drop_index("ix_leave_requests_employee_id", table_name="leave_requests")
    op.drop_table("leave_requests")
    op.drop_index("ix_leave_balances_employee_id", table_name="leave_balances")
    op.drop_table("leave_balances")
    op.drop_table("leave_types")
    op.drop_index("ix_attendance_records_work_date", table_name="attendance_records")
    op.drop_index("ix_attendance_records_employee_id", table_name="attendance_records")
    op.drop_table("attendance_records")
    op.drop_column("employees", "exit_date")
    op.drop_column("employees", "address")
    op.drop_column("employees", "phone")
    op.drop_column("employees", "personal_email")
