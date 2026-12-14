from calendar import month_name
from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select

from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.models import DocumentTemplate, Employee, EmployeeDocument, PayrollPeriod, Payslip, SalaryStructure, User
from app.schemas import (DocumentDraftCreate, DocumentTemplateCreate, DocumentTemplateResponse,
    EmployeeDocumentResponse, PayrollPeriodCreate, PayrollPeriodResponse, PayslipResponse,
    SalaryStructureCreate, SalaryStructureResponse)
from app.services import audit

router = APIRouter(prefix="/payroll", tags=["payroll"])
MONEY = Decimal("0.01")

def pdf(title: str, lines: list[str]) -> bytes:
    # A deliberately small, dependency-free PDF generator for the local demo.
    safe = lambda value: value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = "BT /F1 16 Tf 50 760 Td (" + safe(title) + ") Tj /F1 10 Tf 0 -28 Td "
    stream += " ".join(f"({safe(line)}) Tj 0 -16 Td" for line in lines) + " ET"
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
      "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
      "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>", f"<< /Length {len(stream.encode())} >>\nstream\n{stream}\nendstream"]
    data = b"%PDF-1.4\n"; offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(data)); data += f"{index} 0 obj\n{obj}\nendobj\n".encode()
    start = len(data); data += f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode()
    data += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets[1:])
    return data + f"trailer << /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF".encode()

def can_read_employee(user: User, employee_id: UUID) -> bool:
    roles = {role.code for role in user.roles}
    return bool(roles & {"super_admin", "hr_admin"}) or (user.employee is not None and user.employee.id == employee_id)

def payslip_response(row: Payslip, period: PayrollPeriod, employee: Employee) -> PayslipResponse:
    return PayslipResponse(id=row.id, employee_id=employee.id, employee_name=f"{employee.first_name} {employee.last_name}", year=period.year, month=period.month, basic=row.basic, hra=row.hra, allowance=row.allowance, deduction=row.deduction, gross=row.gross, net=row.net)

@router.get("/salary-structures", response_model=list[SalaryStructureResponse])
def list_salary_structures(user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    rows = db.execute(
        select(SalaryStructure, Employee)
        .join(Employee, SalaryStructure.employee_id == Employee.id)
        .order_by(SalaryStructure.effective_from.desc(), Employee.first_name.asc())
    ).all()
    return [
        SalaryStructureResponse(
            id=s.id,
            employee_id=s.employee_id,
            employee_name=f"{e.first_name} {e.last_name}",
            effective_from=s.effective_from,
            basic=s.basic,
            hra=s.hra,
            allowance=s.allowance,
            deduction=s.deduction,
        )
        for s, e in rows
    ]


@router.post("/salary-structures", response_model=SalaryStructureResponse, status_code=status.HTTP_201_CREATED)
def create_salary_structure(body: SalaryStructureCreate, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    employee = db.get(Employee, body.employee_id)
    if employee is None: raise HTTPException(404, "Employee not found")
    row = SalaryStructure(**body.model_dump())
    db.add(row); db.flush(); audit(db, action="salary_structure.created", resource_type="salary_structure", actor=user, resource_id=str(row.id)); db.commit()
    return SalaryStructureResponse(id=row.id, employee_name=f"{employee.first_name} {employee.last_name}", **body.model_dump())


@router.get("/periods", response_model=list[PayrollPeriodResponse])
def list_periods(user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    periods = db.scalars(select(PayrollPeriod).order_by(PayrollPeriod.year.desc(), PayrollPeriod.month.desc())).all()
    results = []
    for period in periods:
        rows = db.execute(select(Payslip, Employee).join(Employee, Payslip.employee_id == Employee.id).where(Payslip.payroll_period_id == period.id)).all()
        results.append(PayrollPeriodResponse(id=period.id, year=period.year, month=period.month, status=period.status, payslips=[payslip_response(s, period, e) for s, e in rows]))
    return results

@router.post("/periods", response_model=PayrollPeriodResponse, status_code=status.HTTP_201_CREATED)
def calculate_period(body: PayrollPeriodCreate, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    if db.scalar(select(PayrollPeriod).where(PayrollPeriod.year == body.year, PayrollPeriod.month == body.month)):
        raise HTTPException(409, "Payroll period already exists")
    period = PayrollPeriod(**body.model_dump()); db.add(period); db.flush()
    employees = db.scalars(select(Employee).where(Employee.employment_status == "active")).all()
    results = []
    for employee in employees:
        structure = db.scalar(select(SalaryStructure).where(SalaryStructure.employee_id == employee.id, SalaryStructure.effective_from <= datetime(body.year, body.month, 1).date()).order_by(SalaryStructure.effective_from.desc()))
        if not structure: continue
        gross = (structure.basic + structure.hra + structure.allowance).quantize(MONEY); net = (gross - structure.deduction).quantize(MONEY)
        slip = Payslip(payroll_period_id=period.id, employee_id=employee.id, basic=structure.basic, hra=structure.hra, allowance=structure.allowance, deduction=structure.deduction, gross=gross, net=net, pdf_content=pdf("HRFlow Payslip", [f"Employee: {employee.first_name} {employee.last_name}", f"Period: {month_name[body.month]} {body.year}", f"Gross pay: INR {gross}", f"Deductions: INR {structure.deduction}", f"Net pay: INR {net}"]))
        db.add(slip); results.append((slip, employee))
    audit(db, action="payroll.calculated", resource_type="payroll_period", actor=user, resource_id=str(period.id)); db.commit()
    return PayrollPeriodResponse(id=period.id, year=period.year, month=period.month, status=period.status, payslips=[payslip_response(s, period, e) for s,e in results])

@router.get("/periods/{period_id}", response_model=PayrollPeriodResponse)
def preview_period(period_id: UUID, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    period = db.get(PayrollPeriod, period_id)
    if not period: raise HTTPException(404, "Payroll period not found")
    rows = db.execute(select(Payslip, Employee).join(Employee, Payslip.employee_id == Employee.id).where(Payslip.payroll_period_id == period.id)).all()
    return PayrollPeriodResponse(id=period.id, year=period.year, month=period.month, status=period.status, payslips=[payslip_response(s,p, e) for s,e in rows for p in [period]])

@router.post("/periods/{period_id}/approve", response_model=PayrollPeriodResponse)
def approve_period(period_id: UUID, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    period = db.get(PayrollPeriod, period_id)
    if not period: raise HTTPException(404, "Payroll period not found")
    if period.status != "draft": raise HTTPException(409, "Payroll period is already approved")
    period.status="approved"; period.approved_by=user.id; period.approved_at=datetime.now(timezone.utc); audit(db, action="payroll.approved", resource_type="payroll_period", actor=user, resource_id=str(period.id)); db.commit()
    return preview_period(period_id, user, db)

@router.get("/payslips/me", response_model=list[PayslipResponse])
def my_payslips(user: CurrentUser, db: DbSession):
    if not user.employee: raise HTTPException(404, "No employee record is linked")
    rows = db.execute(select(Payslip, PayrollPeriod).join(PayrollPeriod).where(Payslip.employee_id == user.employee.id, PayrollPeriod.status == "approved").order_by(PayrollPeriod.year.desc(), PayrollPeriod.month.desc())).all()
    return [payslip_response(s,p,user.employee) for s,p in rows]

@router.get("/payslips/{payslip_id}/download")
def download_payslip(payslip_id: UUID, user: CurrentUser, db: DbSession):
    slip = db.get(Payslip, payslip_id)
    if not slip or not can_read_employee(user, slip.employee_id): raise HTTPException(404, "Payslip not found")
    if "employee" in {r.code for r in user.roles}:
        period=db.get(PayrollPeriod, slip.payroll_period_id)
        if period.status != "approved": raise HTTPException(404, "Payslip not found")
    return Response(slip.pdf_content, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="payslip-{payslip_id}.pdf"'})

@router.get("/document-templates", response_model=list[DocumentTemplateResponse])
def list_templates(user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    return [DocumentTemplateResponse(id=x.id,name=x.name,kind=x.kind,body=x.body) for x in db.scalars(select(DocumentTemplate).where(DocumentTemplate.is_active.is_(True))).all()]

@router.post("/document-templates", response_model=DocumentTemplateResponse, status_code=201)
def create_template(body: DocumentTemplateCreate, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    row=DocumentTemplate(**body.model_dump()); db.add(row); db.flush(); audit(db, action="document_template.created", resource_type="document_template", actor=user, resource_id=str(row.id)); db.commit(); return DocumentTemplateResponse(id=row.id, **body.model_dump())

@router.get("/documents", response_model=list[EmployeeDocumentResponse])
def list_documents(user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    rows = db.execute(
        select(EmployeeDocument, Employee)
        .join(Employee, EmployeeDocument.employee_id == Employee.id)
        .order_by(EmployeeDocument.created_at.desc())
    ).all()
    return [
        EmployeeDocumentResponse(
            id=doc.id,
            employee_id=doc.employee_id,
            employee_name=f"{emp.first_name} {emp.last_name}",
            title=doc.title,
            status=doc.status,
            created_at=doc.created_at,
            issued_at=doc.issued_at,
        )
        for doc, emp in rows
    ]


@router.post("/documents", response_model=EmployeeDocumentResponse, status_code=201)
def draft_document(body: DocumentDraftCreate, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    employee=db.get(Employee, body.employee_id); template=db.get(DocumentTemplate, body.template_id)
    if not employee or not template: raise HTTPException(404, "Employee or template not found")
    text=template.body.replace("{{employee_name}}", f"{employee.first_name} {employee.last_name}").replace("{{employee_code}}", employee.employee_code).replace("{{date}}", datetime.now().date().isoformat())
    row=EmployeeDocument(employee_id=employee.id, template_id=template.id, title=body.title, body=text); db.add(row); db.flush(); audit(db, action="document.drafted", resource_type="employee_document", actor=user, resource_id=str(row.id)); db.commit(); return EmployeeDocumentResponse(id=row.id,employee_id=row.employee_id,title=row.title,status=row.status,created_at=row.created_at,issued_at=None)

@router.post("/documents/{document_id}/approve", response_model=EmployeeDocumentResponse)
def approve_document(document_id: UUID, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    row=db.get(EmployeeDocument,document_id)
    if not row: raise HTTPException(404,"Document not found")
    if row.status != "draft": raise HTTPException(409,"Document is not a draft")
    row.status="approved"; row.approved_by=user.id; audit(db,action="document.approved",resource_type="employee_document",actor=user,resource_id=str(row.id)); db.commit(); return EmployeeDocumentResponse(id=row.id,employee_id=row.employee_id,title=row.title,status=row.status,created_at=row.created_at,issued_at=row.issued_at)

@router.post("/documents/{document_id}/issue", response_model=EmployeeDocumentResponse)
def issue_document(document_id: UUID, user: Annotated[User, Depends(require_roles("super_admin", "hr_admin"))], db: DbSession):
    row=db.get(EmployeeDocument,document_id)
    if not row: raise HTTPException(404,"Document not found")
    if row.status != "approved": raise HTTPException(409,"Document must be approved before issue")
    row.status="issued"; row.issued_at=datetime.now(timezone.utc); row.pdf_content=pdf(row.title,row.body.splitlines()); audit(db,action="document.issued",resource_type="employee_document",actor=user,resource_id=str(row.id)); db.commit(); return EmployeeDocumentResponse(id=row.id,employee_id=row.employee_id,title=row.title,status=row.status,created_at=row.created_at,issued_at=row.issued_at)

@router.get("/documents/me", response_model=list[EmployeeDocumentResponse])
def my_documents(user: CurrentUser, db: DbSession):
    if not user.employee: raise HTTPException(404,"No employee record is linked")
    rows=db.scalars(select(EmployeeDocument).where(EmployeeDocument.employee_id==user.employee.id, EmployeeDocument.status=="issued")).all()
    return [EmployeeDocumentResponse(id=x.id,employee_id=x.employee_id,title=x.title,status=x.status,created_at=x.created_at,issued_at=x.issued_at) for x in rows]

@router.get("/documents/{document_id}/download")
def download_document(document_id: UUID, user: CurrentUser, db: DbSession):
    row=db.get(EmployeeDocument,document_id)
    if not row or not can_read_employee(user,row.employee_id) or row.status != "issued" or not row.pdf_content: raise HTTPException(404,"Document not found")
    return Response(row.pdf_content,media_type="application/pdf",headers={"Content-Disposition":f'attachment; filename="document-{document_id}.pdf"'})
