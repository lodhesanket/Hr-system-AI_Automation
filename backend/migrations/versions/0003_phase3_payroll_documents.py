"""Add Phase 3 payroll and document lifecycle tables.

Revision ID: 0003_phase3_payroll_documents
Revises: 0002_phase2_core_hr
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_phase3_payroll_documents"
down_revision = "0002_phase2_core_hr"
branch_labels = None
depends_on = None
u = sa.Uuid(as_uuid=True)

def upgrade() -> None:
    op.create_table("salary_structures", sa.Column("id",u,primary_key=True),sa.Column("employee_id",u,sa.ForeignKey("employees.id",ondelete="CASCADE"),nullable=False),sa.Column("effective_from",sa.Date(),nullable=False),sa.Column("basic",sa.Numeric(12,2),nullable=False),sa.Column("hra",sa.Numeric(12,2),nullable=False),sa.Column("allowance",sa.Numeric(12,2),nullable=False),sa.Column("deduction",sa.Numeric(12,2),nullable=False),sa.UniqueConstraint("employee_id","effective_from",name="uq_salary_employee_effective"))
    op.create_index("ix_salary_structures_employee_id","salary_structures",["employee_id"])
    op.create_table("payroll_periods",sa.Column("id",u,primary_key=True),sa.Column("year",sa.Integer(),nullable=False),sa.Column("month",sa.Integer(),nullable=False),sa.Column("status",sa.String(20),nullable=False),sa.Column("approved_by",u,sa.ForeignKey("users.id",ondelete="SET NULL")),sa.Column("approved_at",sa.DateTime(timezone=True)),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.UniqueConstraint("year","month",name="uq_payroll_period_month"))
    op.create_table("payslips",sa.Column("id",u,primary_key=True),sa.Column("payroll_period_id",u,sa.ForeignKey("payroll_periods.id",ondelete="CASCADE"),nullable=False),sa.Column("employee_id",u,sa.ForeignKey("employees.id",ondelete="CASCADE"),nullable=False),sa.Column("basic",sa.Numeric(12,2),nullable=False),sa.Column("hra",sa.Numeric(12,2),nullable=False),sa.Column("allowance",sa.Numeric(12,2),nullable=False),sa.Column("deduction",sa.Numeric(12,2),nullable=False),sa.Column("gross",sa.Numeric(12,2),nullable=False),sa.Column("net",sa.Numeric(12,2),nullable=False),sa.Column("pdf_content",sa.LargeBinary(),nullable=False),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.UniqueConstraint("payroll_period_id","employee_id",name="uq_payslip_period_employee"))
    op.create_index("ix_payslips_payroll_period_id","payslips",["payroll_period_id"]); op.create_index("ix_payslips_employee_id","payslips",["employee_id"])
    op.create_table("document_templates",sa.Column("id",u,primary_key=True),sa.Column("name",sa.String(120),unique=True,nullable=False),sa.Column("kind",sa.String(40),nullable=False),sa.Column("body",sa.Text(),nullable=False),sa.Column("is_active",sa.Boolean(),nullable=False))
    op.create_table("employee_documents",sa.Column("id",u,primary_key=True),sa.Column("employee_id",u,sa.ForeignKey("employees.id",ondelete="CASCADE"),nullable=False),sa.Column("template_id",u,sa.ForeignKey("document_templates.id",ondelete="RESTRICT"),nullable=False),sa.Column("title",sa.String(200),nullable=False),sa.Column("body",sa.Text(),nullable=False),sa.Column("status",sa.String(20),nullable=False),sa.Column("approved_by",u,sa.ForeignKey("users.id",ondelete="SET NULL")),sa.Column("issued_at",sa.DateTime(timezone=True)),sa.Column("pdf_content",sa.LargeBinary()),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))
    op.create_index("ix_employee_documents_employee_id","employee_documents",["employee_id"])

def downgrade() -> None:
    op.drop_table("employee_documents"); op.drop_table("document_templates"); op.drop_table("payslips"); op.drop_table("payroll_periods"); op.drop_table("salary_structures")
