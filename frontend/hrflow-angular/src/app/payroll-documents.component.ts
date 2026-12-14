import { DatePipe } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { NgIcon } from '@ng-icons/core';

import {
  DocumentTemplate,
  Employee,
  EmployeeDocument,
  PayrollPeriod,
  Payslip,
  SalaryStructure,
} from './auth.models';

@Component({
  selector: 'app-payroll-documents',
  standalone: true,
  imports: [DatePipe, FormsModule, NgIcon],
  template: `
    @if (page() === 'payroll') {
      <header class="page-heading">
        <div>
          <p class="eyebrow">COMPENSATION</p>
          <h1>Payroll</h1>
          <p>Configure salary structures, run monthly payroll calculations, and approve payslips.</p>
        </div>
      </header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      @if (success()) { <p class="message success" role="status">{{ success() }}</p> }

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h2>Run payroll period</h2>
            <p>Calculate gross and net pay for all active employees with an effective salary structure.</p>
          </div>
        </div>
        <form class="inline-form" (ngSubmit)="calculatePeriod()">
          <label>
            Year
            <input name="periodYear" type="number" min="2020" max="2100" [(ngModel)]="periodForm.year" required />
          </label>
          <label>
            Month
            <select name="periodMonth" [(ngModel)]="periodForm.month" required>
              @for (m of months; track m.value) {
                <option [ngValue]="m.value">{{ m.label }}</option>
              }
            </select>
          </label>
          <div class="form-action-cell">
            <button type="submit" class="button primary" [disabled]="submitting()">Calculate payroll</button>
          </div>
        </form>
      </section>

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h2>Payroll periods</h2>
            <p>Preview calculated payslips before approving them for employee download.</p>
          </div>
        </div>
        @if (loading()) {
          <p class="empty">Loading payroll periods...</p>
        } @else if (!periods().length) {
          <div class="empty-state">
            <ng-icon name="lucideWallet" size="22px" aria-hidden="true" />
            <h2>No payroll periods yet</h2>
            <p>Run your first monthly payroll calculation above to preview payslips.</p>
          </div>
        } @else {
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>PERIOD</th>
                  <th>STATUS</th>
                  <th>PAYSLIPS</th>
                  <th>TOTAL NET PAY</th>
                  <th>ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                @for (period of periods(); track period.id) {
                  <tr [class.selected-row]="selectedPeriod()?.id === period.id">
                    <td><strong>{{ monthLabel(period.year, period.month) }}</strong></td>
                    <td>
                      <span class="status" [class.pending]="period.status === 'draft'">
                        {{ period.status === 'approved' ? 'Approved' : 'Draft' }}
                      </span>
                    </td>
                    <td>{{ period.payslips.length }} employees</td>
                    <td>{{ formatCurrency(periodTotalNet(period)) }}</td>
                    <td class="row-actions">
                      <button type="button" class="text-button" (click)="previewPeriod(period.id)">Preview</button>
                      @if (period.status === 'draft') {
                        <button type="button" class="text-button" (click)="approvePeriod(period)">Approve</button>
                      }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        }
      </section>

      @if (selectedPeriod(); as activePeriod) {
        <section class="panel">
          <div class="panel-heading">
            <div>
              <h2>{{ monthLabel(activePeriod.year, activePeriod.month) }} breakdown</h2>
              <p>
                Status: {{ activePeriod.status === 'approved' ? 'Approved and visible to employees' : 'Draft preview (hidden from employees)' }}
              </p>
            </div>
            @if (activePeriod.status === 'draft') {
              <button type="button" class="button primary" (click)="approvePeriod(activePeriod)">Approve period</button>
            }
          </div>

          <div class="summary-grid">
            <article class="summary-card">
              <ng-icon name="lucideUsers" size="18px" aria-hidden="true" />
              <span>Employees included</span>
              <strong>{{ activePeriod.payslips.length }}</strong>
            </article>
            <article class="summary-card">
              <ng-icon name="lucideWallet" size="18px" aria-hidden="true" />
              <span>Total gross pay</span>
              <strong>{{ formatCurrency(selectedTotals().gross) }}</strong>
            </article>
            <article class="summary-card">
              <ng-icon name="lucideReceipt" size="18px" aria-hidden="true" />
              <span>Total net pay</span>
              <strong>{{ formatCurrency(selectedTotals().net) }}</strong>
            </article>
          </div>

          @if (!activePeriod.payslips.length) {
            <p class="empty">No active employees had an effective salary structure for this period.</p>
          } @else {
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>EMPLOYEE</th>
                    <th>BASIC</th>
                    <th>HRA</th>
                    <th>ALLOWANCE</th>
                    <th>DEDUCTION</th>
                    <th>GROSS</th>
                    <th>NET PAY</th>
                    <th>PDF</th>
                  </tr>
                </thead>
                <tbody>
                  @for (slip of activePeriod.payslips; track slip.id) {
                    <tr>
                      <td><strong>{{ slip.employee_name }}</strong></td>
                      <td>{{ formatCurrency(slip.basic) }}</td>
                      <td>{{ formatCurrency(slip.hra) }}</td>
                      <td>{{ formatCurrency(slip.allowance) }}</td>
                      <td>{{ formatCurrency(slip.deduction) }}</td>
                      <td>{{ formatCurrency(slip.gross) }}</td>
                      <td><strong>{{ formatCurrency(slip.net) }}</strong></td>
                      <td class="row-actions">
                        <button type="button" class="text-button" (click)="downloadPayslip(slip)">Download</button>
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
        </section>
      }

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h2>Salary structures</h2>
            <p>Define compensation components and effective dates for employees.</p>
          </div>
          <button type="button" class="button secondary" (click)="showSalaryForm.set(!showSalaryForm())">
            {{ showSalaryForm() ? 'Close form' : 'Add salary structure' }}
          </button>
        </div>

        @if (showSalaryForm()) {
          <form class="employee-form" (ngSubmit)="createSalaryStructure()">
            <div class="form-grid">
              <label>
                Employee
                <select name="salaryEmployee" [(ngModel)]="salaryForm.employee_id" required>
                  <option value="">Select employee</option>
                  @for (emp of employees(); track emp.id) {
                    <option [value]="emp.id">{{ emp.first_name }} {{ emp.last_name }} ({{ emp.employee_code }})</option>
                  }
                </select>
              </label>
              <label>
                Effective from
                <input name="effectiveFrom" type="date" [(ngModel)]="salaryForm.effective_from" required />
              </label>
              <label>
                Basic (INR)
                <input name="basic" type="number" min="1" step="0.01" [(ngModel)]="salaryForm.basic" required />
              </label>
              <label>
                HRA (INR)
                <input name="hra" type="number" min="0" step="0.01" [(ngModel)]="salaryForm.hra" required />
              </label>
              <label>
                Allowance (INR)
                <input name="allowance" type="number" min="0" step="0.01" [(ngModel)]="salaryForm.allowance" required />
              </label>
              <label>
                Deduction (INR)
                <input name="deduction" type="number" min="0" step="0.01" [(ngModel)]="salaryForm.deduction" required />
              </label>
            </div>
            <div class="form-actions">
              <button type="button" class="button secondary" (click)="showSalaryForm.set(false)">Cancel</button>
              <button type="submit" class="button primary" [disabled]="submitting()">Save structure</button>
            </div>
          </form>
        }

        @if (!salaryStructures().length) {
          <p class="empty">No salary structures configured yet.</p>
        } @else {
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>EMPLOYEE</th>
                  <th>EFFECTIVE FROM</th>
                  <th>BASIC</th>
                  <th>HRA</th>
                  <th>ALLOWANCE</th>
                  <th>DEDUCTION</th>
                  <th>NET MONTHLY</th>
                </tr>
              </thead>
              <tbody>
                @for (item of salaryStructures(); track item.id) {
                  <tr>
                    <td><strong>{{ item.employee_name || item.employee_id }}</strong></td>
                    <td>{{ item.effective_from | date:'mediumDate' }}</td>
                    <td>{{ formatCurrency(item.basic) }}</td>
                    <td>{{ formatCurrency(item.hra) }}</td>
                    <td>{{ formatCurrency(item.allowance) }}</td>
                    <td>{{ formatCurrency(item.deduction) }}</td>
                    <td><strong>{{ formatCurrency(structureNet(item)) }}</strong></td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        }
      </section>
    } @else if (page() === 'documents') {
      <header class="page-heading">
        <div>
          <p class="eyebrow">HR RECORDS</p>
          <h1>Documents</h1>
          <p>Manage document templates and draft, approve, and issue official employee letters.</p>
        </div>
      </header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      @if (success()) { <p class="message success" role="status">{{ success() }}</p> }

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h2>Draft employee document</h2>
            <p>Generate a letter from an active template for review and approval.</p>
          </div>
        </div>
        <form class="inline-form" (ngSubmit)="draftDocument()">
          <label>
            Employee
            <select name="docEmployee" [(ngModel)]="documentForm.employee_id" required>
              <option value="">Select employee</option>
              @for (emp of employees(); track emp.id) {
                <option [value]="emp.id">{{ emp.first_name }} {{ emp.last_name }} ({{ emp.employee_code }})</option>
              }
            </select>
          </label>
          <label>
            Template
            <select name="docTemplate" [(ngModel)]="documentForm.template_id" (ngModelChange)="onTemplateSelect($event)" required>
              <option value="">Select template</option>
              @for (tpl of templates(); track tpl.id) {
                <option [value]="tpl.id">{{ tpl.name }}</option>
              }
            </select>
          </label>
          <label>
            Document title
            <input name="docTitle" [(ngModel)]="documentForm.title" required minlength="2" maxlength="200" placeholder="e.g. Offer letter" />
          </label>
          <div class="form-action-cell">
            <button type="submit" class="button primary" [disabled]="submitting()">Create draft</button>
          </div>
        </form>
      </section>

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h2>Employee documents</h2>
            <p>Drafts must be approved before they can be issued to employees.</p>
          </div>
        </div>
        @if (loading()) {
          <p class="empty">Loading documents...</p>
        } @else if (!documents().length) {
          <div class="empty-state">
            <ng-icon name="lucideFileText" size="22px" aria-hidden="true" />
            <h2>No documents drafted yet</h2>
            <p>Use the form above to draft an offer, experience, or salary certificate.</p>
          </div>
        } @else {
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>TITLE</th>
                  <th>EMPLOYEE</th>
                  <th>STATUS</th>
                  <th>CREATED</th>
                  <th>ISSUED</th>
                  <th>ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                @for (doc of documents(); track doc.id) {
                  <tr>
                    <td><strong>{{ doc.title }}</strong></td>
                    <td>{{ doc.employee_name || doc.employee_id }}</td>
                    <td>
                      <span
                        class="status"
                        [class.pending]="doc.status === 'draft'"
                        [class.approved-stage]="doc.status === 'approved'"
                      >
                        {{ formatStatus(doc.status) }}
                      </span>
                    </td>
                    <td>{{ doc.created_at | date:'mediumDate' }}</td>
                    <td>{{ doc.issued_at ? (doc.issued_at | date:'mediumDate') : '—' }}</td>
                    <td class="row-actions">
                      @if (doc.status === 'draft') {
                        <button type="button" class="text-button" (click)="approveDocument(doc)">Approve</button>
                      } @else if (doc.status === 'approved') {
                        <button type="button" class="text-button" (click)="issueDocument(doc)">Issue</button>
                      } @else if (doc.status === 'issued') {
                        <button type="button" class="text-button" (click)="downloadDocument(doc)">Download PDF</button>
                      }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        }
      </section>

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h2>Document templates</h2>
            <p>Reusable letter templates with {{ '{{employee_name}}' }}, {{ '{{employee_code}}' }}, and {{ '{{date}}' }} placeholders.</p>
          </div>
          <button type="button" class="button secondary" (click)="showTemplateForm.set(!showTemplateForm())">
            {{ showTemplateForm() ? 'Close form' : 'New template' }}
          </button>
        </div>

        @if (showTemplateForm()) {
          <form class="employee-form" (ngSubmit)="createTemplate()">
            <div class="form-grid">
              <label>
                Template name
                <input name="tplName" [(ngModel)]="templateForm.name" required minlength="2" maxlength="120" />
              </label>
              <label>
                Document kind
                <select name="tplKind" [(ngModel)]="templateForm.kind" required>
                  <option value="offer">Offer letter</option>
                  <option value="experience">Experience letter</option>
                  <option value="salary_certificate">Salary certificate</option>
                </select>
              </label>
              <label class="reason-field">
                Template body
                <textarea name="tplBody" rows="4" [(ngModel)]="templateForm.body" required minlength="20"></textarea>
              </label>
            </div>
            <div class="form-actions">
              <button type="button" class="button secondary" (click)="showTemplateForm.set(false)">Cancel</button>
              <button type="submit" class="button primary" [disabled]="submitting()">Save template</button>
            </div>
          </form>
        }

        @if (!templates().length) {
          <p class="empty">No active document templates found.</p>
        } @else {
          <div class="list">
            @for (tpl of templates(); track tpl.id) {
              <div class="list-row">
                <div>
                  <strong>{{ tpl.name }}</strong>
                  <p class="template-preview">{{ tpl.body }}</p>
                </div>
                <span class="status approved-stage">{{ formatKind(tpl.kind) }}</span>
              </div>
            }
          </div>
        }
      </section>
    } @else if (page() === 'payslips') {
      <header class="page-heading">
        <div>
          <p class="eyebrow">MY COMPENSATION</p>
          <h1>Payslips</h1>
          <p>View and download your approved monthly payslips.</p>
        </div>
      </header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }

      @if (loading()) {
        <section class="panel"><p class="empty">Loading your payslips...</p></section>
      } @else if (!myPayslips().length) {
        <section class="panel empty-state">
          <ng-icon name="lucideReceipt" size="24px" aria-hidden="true" />
          <h2>No approved payslips yet</h2>
          <p>Approved payslips will appear here once HR finalizes a payroll period.</p>
        </section>
      } @else {
        @if (myPayslips()[0]; as latest) {
          <div class="summary-grid">
            <article class="summary-card">
              <ng-icon name="lucideWallet" size="18px" aria-hidden="true" />
              <span>Latest net pay ({{ monthLabel(latest.year, latest.month) }})</span>
              <strong>{{ formatCurrency(latest.net) }}</strong>
            </article>
            <article class="summary-card">
              <ng-icon name="lucideReceipt" size="18px" aria-hidden="true" />
              <span>Latest gross pay</span>
              <strong>{{ formatCurrency(latest.gross) }}</strong>
            </article>
            <article class="summary-card">
              <ng-icon name="lucideFileText" size="18px" aria-hidden="true" />
              <span>Latest deductions</span>
              <strong>{{ formatCurrency(latest.deduction) }}</strong>
            </article>
          </div>
        }

        <section class="panel">
          <div class="panel-heading">
            <div>
              <h2>Payslip history</h2>
              <p>Only approved payroll periods are available for download.</p>
            </div>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>PERIOD</th>
                  <th>BASIC</th>
                  <th>HRA</th>
                  <th>ALLOWANCE</th>
                  <th>DEDUCTION</th>
                  <th>GROSS</th>
                  <th>NET PAY</th>
                  <th>PDF</th>
                </tr>
              </thead>
              <tbody>
                @for (slip of myPayslips(); track slip.id) {
                  <tr>
                    <td><strong>{{ monthLabel(slip.year, slip.month) }}</strong></td>
                    <td>{{ formatCurrency(slip.basic) }}</td>
                    <td>{{ formatCurrency(slip.hra) }}</td>
                    <td>{{ formatCurrency(slip.allowance) }}</td>
                    <td>{{ formatCurrency(slip.deduction) }}</td>
                    <td>{{ formatCurrency(slip.gross) }}</td>
                    <td><strong>{{ formatCurrency(slip.net) }}</strong></td>
                    <td class="row-actions">
                      <button type="button" class="button secondary compact" (click)="downloadPayslip(slip)">
                        <ng-icon name="lucideDownload" size="14px" aria-hidden="true" />Download PDF
                      </button>
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </section>
      }
    } @else {
      <header class="page-heading">
        <div>
          <p class="eyebrow">MY RECORDS</p>
          <h1>My documents</h1>
          <p>Download official letters issued to you by HR.</p>
        </div>
      </header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }

      <section class="panel">
        @if (loading()) {
          <p class="empty">Loading your documents...</p>
        } @else if (!myDocuments().length) {
          <div class="empty-state">
            <ng-icon name="lucideFileCheck2" size="24px" aria-hidden="true" />
            <h2>No issued documents yet</h2>
            <p>Official letters such as offer letters or salary certificates will appear here once issued.</p>
          </div>
        } @else {
          <div class="list">
            @for (doc of myDocuments(); track doc.id) {
              <div class="list-row">
                <div>
                  <strong>{{ doc.title }}</strong>
                  <small>Issued {{ doc.issued_at ? (doc.issued_at | date:'mediumDate') : '—' }}</small>
                </div>
                <div class="doc-actions">
                  <span class="status">Issued</span>
                  <button type="button" class="button secondary compact" (click)="downloadDocument(doc)">
                    <ng-icon name="lucideDownload" size="14px" aria-hidden="true" />Download PDF
                  </button>
                </div>
              </div>
            }
          </div>
        }
      </section>
    }
  `,
  styles: `
    :host { display: grid; gap: 18px; }
    .page-heading { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; margin-bottom: 6px; }
    .eyebrow { margin: 0 0 7px; color: #2457a7; font-size: 10px; font-weight: 750; letter-spacing: .12em; }
    h1 { margin: 0; color: #1b2c43; font-size: 25px; letter-spacing: -.03em; }
    .page-heading p:not(.eyebrow) { margin: 6px 0 0; color: #718095; font-size: 13px; }
    .panel { padding: 20px; border: 1px solid #e7ebf1; border-radius: 10px; background: #fff; }
    .panel-heading, .form-heading { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-bottom: 17px; }
    .panel-heading h2 { margin: 0; color: #2b3c52; font-size: 15px; }
    .panel-heading p { margin: 5px 0 0; color: #8290a1; font-size: 11px; }
    .button { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 36px; padding: 8px 12px; border: 1px solid transparent; border-radius: 7px; font: inherit; font-size: 11px; font-weight: 650; cursor: pointer; }
    .button.compact { min-height: 30px; padding: 5px 10px; }
    .button:disabled { cursor: not-allowed; opacity: .5; }
    .button.primary { color: #fff; background: #2457a7; }
    .button.secondary { border-color: #dce3ec; color: #475a72; background: #fff; }
    .inline-form, .form-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 13px; padding: 15px 0 0; border-top: 1px solid #edf0f4; align-items: end; }
    .form-action-cell { display: flex; align-items: flex-end; }
    label { display: grid; gap: 6px; color: #4a5b70; font-size: 11px; font-weight: 650; }
    input, select, textarea { width: 100%; min-width: 0; padding: 9px 10px; border: 1px solid #d6deea; border-radius: 7px; color: #26374c; background: #fff; font: inherit; font-size: 12px; box-sizing: border-box; }
    input:focus, select:focus, textarea:focus { outline: 3px solid #2457a71f; border-color: #2457a7; }
    .employee-form { margin: 12px 0 18px; padding: 17px; border: 1px solid #e4eaf2; border-radius: 9px; background: #fafbfd; }
    .employee-form .form-grid { border: 0; padding: 0; }
    .reason-field { grid-column: 1 / -1; }
    .form-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 14px; }
    .table-wrap { width: 100%; overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; text-align: left; font-size: 11px; }
    th { padding: 11px 8px; border-bottom: 1px solid #e7ebf1; color: #8591a0; font-size: 9px; letter-spacing: .07em; }
    td { padding: 13px 8px; border-bottom: 1px solid #edf0f4; color: #64748a; }
    td strong { color: #34475f; font-size: 11px; }
    tr.selected-row { background: #f5f9ff; }
    .row-actions { white-space: nowrap; }
    .text-button { padding: 4px 6px; border: 0; color: #2457a7; background: transparent; font: inherit; font-size: 11px; font-weight: 650; cursor: pointer; }
    .text-button:hover { text-decoration: underline; }
    .status { display: inline-block; padding: 4px 8px; border-radius: 99px; color: #18764b; background: #eaf6ef; font-size: 10px; font-weight: 600; }
    .status.pending { color: #87641e; background: #fbf3dd; }
    .status.approved-stage { color: #2457a7; background: #edf3fc; }
    .summary-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin: 0 0 17px; }
    .summary-card { display: grid; gap: 8px; padding: 17px; border: 1px solid #e7ebf1; border-radius: 10px; background: #fff; }
    .summary-card ng-icon { color: #2457a7; }
    .summary-card span { color: #7b899a; font-size: 10px; }
    .summary-card strong { color: #30445e; font-size: 15px; }
    .list { display: grid; }
    .list-row { display: flex; align-items: center; justify-content: space-between; gap: 15px; padding: 14px 0; border-top: 1px solid #edf0f4; font-size: 12px; }
    .list-row strong { display: block; color: #33465e; font-size: 12px; }
    .list-row small { display: block; margin-top: 3px; color: #8793a2; font-size: 10px; }
    .template-preview { margin: 5px 0 0; color: #64748a; font-size: 11px; white-space: pre-line; max-width: 72ch; }
    .doc-actions { display: flex; align-items: center; gap: 10px; }
    .empty, .empty-state { padding: 20px; color: #8290a1; font-size: 11px; text-align: center; }
    .empty-state { display: grid; justify-items: center; gap: 8px; }
    .empty-state h2 { margin: 0; color: #3a4c63; font-size: 14px; }
    .empty-state p { margin: 0; }
    .message { padding: 11px 13px; border-radius: 7px; font-size: 12px; }
    .error { color: #a4261a; background: #fff2f0; }
    .success { color: #176942; background: #edf8f1; }
    @media (max-width: 760px) {
      .inline-form, .form-grid { grid-template-columns: 1fr 1fr; }
      .summary-grid { grid-template-columns: 1fr; }
      .panel { padding: 15px; }
    }
    @media (max-width: 480px) {
      .inline-form, .form-grid { grid-template-columns: 1fr; }
      .reason-field { grid-column: auto; }
      .list-row { flex-direction: column; align-items: flex-start; }
    }
  `,
})
export class PayrollDocumentsComponent implements OnInit {
  readonly page = signal('');
  readonly loading = signal(false);
  readonly submitting = signal(false);
  readonly error = signal('');
  readonly success = signal('');

  readonly employees = signal<Employee[]>([]);
  readonly salaryStructures = signal<SalaryStructure[]>([]);
  readonly periods = signal<PayrollPeriod[]>([]);
  readonly selectedPeriod = signal<PayrollPeriod | null>(null);
  readonly showSalaryForm = signal(false);

  readonly templates = signal<DocumentTemplate[]>([]);
  readonly documents = signal<EmployeeDocument[]>([]);
  readonly showTemplateForm = signal(false);

  readonly myPayslips = signal<Payslip[]>([]);
  readonly myDocuments = signal<EmployeeDocument[]>([]);

  readonly selectedTotals = computed(() => {
    const slips = this.selectedPeriod()?.payslips ?? [];
    return slips.reduce(
      (acc, slip) => ({
        gross: acc.gross + Number(slip.gross),
        net: acc.net + Number(slip.net),
      }),
      { gross: 0, net: 0 },
    );
  });

  readonly months = [
    { value: 1, label: 'January' },
    { value: 2, label: 'February' },
    { value: 3, label: 'March' },
    { value: 4, label: 'April' },
    { value: 5, label: 'May' },
    { value: 6, label: 'June' },
    { value: 7, label: 'July' },
    { value: 8, label: 'August' },
    { value: 9, label: 'September' },
    { value: 10, label: 'October' },
    { value: 11, label: 'November' },
    { value: 12, label: 'December' },
  ];

  periodForm = {
    year: new Date().getFullYear(),
    month: new Date().getMonth() + 1,
  };

  salaryForm = {
    employee_id: '',
    effective_from: new Date().toISOString().slice(0, 10),
    basic: 30000,
    hra: 12000,
    allowance: 3000,
    deduction: 2000,
  };

  documentForm = {
    employee_id: '',
    template_id: '',
    title: '',
  };

  templateForm = {
    name: '',
    kind: 'offer',
    body: 'Dear {{employee_name}},\n\nEmployee code: {{employee_code}}\nDate: {{date}}\n\n',
  };

  constructor(
    private readonly route: ActivatedRoute,
    private readonly http: HttpClient,
  ) {}

  ngOnInit(): void {
    const page = this.route.snapshot.data['page'] as string;
    this.page.set(page);
    if (page === 'payroll') {
      this.loadEmployees();
      this.loadPayrollData();
    } else if (page === 'documents') {
      this.loadEmployees();
      this.loadDocumentsData();
    } else if (page === 'payslips') {
      this.loadMyPayslips();
    } else {
      this.loadMyDocuments();
    }
  }

  monthLabel(year: number, month: number): string {
    return new Date(year, month - 1, 1).toLocaleDateString(undefined, {
      month: 'long',
      year: 'numeric',
    });
  }

  formatCurrency(value: number | string): string {
    const amount = Number(value) || 0;
    return `INR ${amount.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  periodTotalNet(period: PayrollPeriod): number {
    return period.payslips.reduce((sum, slip) => sum + Number(slip.net), 0);
  }

  structureNet(item: SalaryStructure): number {
    return Number(item.basic) + Number(item.hra) + Number(item.allowance) - Number(item.deduction);
  }

  formatStatus(status: string): string {
    if (status === 'issued') return 'Issued';
    if (status === 'approved') return 'Approved';
    return 'Draft';
  }

  formatKind(kind: string): string {
    if (kind === 'salary_certificate') return 'Salary certificate';
    if (kind === 'experience') return 'Experience letter';
    return 'Offer letter';
  }

  onTemplateSelect(templateId: string): void {
    const template = this.templates().find((item) => item.id === templateId);
    if (template && !this.documentForm.title.trim()) {
      this.documentForm.title = template.name;
    }
  }

  calculatePeriod(): void {
    this.clearMessages();
    this.submitting.set(true);
    this.http.post<PayrollPeriod>('/api/v1/payroll/periods', this.periodForm).subscribe({
      next: (period) => {
        this.submitting.set(false);
        this.selectedPeriod.set(period);
        this.periods.update((items) => [period, ...items]);
        this.success.set(`Calculated payroll for ${this.monthLabel(period.year, period.month)}.`);
      },
      error: (err: unknown) => {
        this.submitting.set(false);
        this.setError(err, 'Payroll period could not be calculated.');
      },
    });
  }

  previewPeriod(periodId: string): void {
    this.clearMessages();
    this.http.get<PayrollPeriod>(`/api/v1/payroll/periods/${periodId}`).subscribe({
      next: (period) => this.selectedPeriod.set(period),
      error: (err: unknown) => this.setError(err, 'Payroll period preview could not be loaded.'),
    });
  }

  approvePeriod(period: PayrollPeriod): void {
    if (!window.confirm(`Approve payroll for ${this.monthLabel(period.year, period.month)}? Employees will be able to view and download their payslips.`)) {
      return;
    }
    this.clearMessages();
    this.http.post<PayrollPeriod>(`/api/v1/payroll/periods/${period.id}/approve`, {}).subscribe({
      next: (updated) => {
        this.periods.update((items) => items.map((item) => (item.id === updated.id ? updated : item)));
        if (this.selectedPeriod()?.id === updated.id) {
          this.selectedPeriod.set(updated);
        }
        this.success.set(`Approved payroll for ${this.monthLabel(updated.year, updated.month)}.`);
      },
      error: (err: unknown) => this.setError(err, 'Payroll period could not be approved.'),
    });
  }

  createSalaryStructure(): void {
    this.clearMessages();
    this.submitting.set(true);
    this.http.post<SalaryStructure>('/api/v1/payroll/salary-structures', this.salaryForm).subscribe({
      next: (created) => {
        this.submitting.set(false);
        this.showSalaryForm.set(false);
        this.salaryStructures.update((items) => [created, ...items]);
        this.success.set('Salary structure saved.');
      },
      error: (err: unknown) => {
        this.submitting.set(false);
        this.setError(err, 'Salary structure could not be saved.');
      },
    });
  }

  draftDocument(): void {
    this.clearMessages();
    this.submitting.set(true);
    this.http.post<EmployeeDocument>('/api/v1/payroll/documents', this.documentForm).subscribe({
      next: () => {
        this.submitting.set(false);
        this.documentForm = { employee_id: '', template_id: '', title: '' };
        this.success.set('Document draft created.');
        this.loadDocumentsData();
      },
      error: (err: unknown) => {
        this.submitting.set(false);
        this.setError(err, 'Document draft could not be created.');
      },
    });
  }

  approveDocument(doc: EmployeeDocument): void {
    if (!window.confirm(`Approve "${doc.title}" for ${doc.employee_name || 'this employee'}?`)) {
      return;
    }
    this.clearMessages();
    this.http.post<EmployeeDocument>(`/api/v1/payroll/documents/${doc.id}/approve`, {}).subscribe({
      next: () => {
        this.success.set(`Approved "${doc.title}".`);
        this.loadDocumentsData();
      },
      error: (err: unknown) => this.setError(err, 'Document could not be approved.'),
    });
  }

  issueDocument(doc: EmployeeDocument): void {
    if (!window.confirm(`Issue "${doc.title}"? The employee will immediately be able to download it.`)) {
      return;
    }
    this.clearMessages();
    this.http.post<EmployeeDocument>(`/api/v1/payroll/documents/${doc.id}/issue`, {}).subscribe({
      next: () => {
        this.success.set(`Issued "${doc.title}".`);
        this.loadDocumentsData();
      },
      error: (err: unknown) => this.setError(err, 'Document could not be issued.'),
    });
  }

  createTemplate(): void {
    this.clearMessages();
    this.submitting.set(true);
    this.http.post<DocumentTemplate>('/api/v1/payroll/document-templates', this.templateForm).subscribe({
      next: (created) => {
        this.submitting.set(false);
        this.showTemplateForm.set(false);
        this.templates.update((items) => [...items, created]);
        this.templateForm = {
          name: '',
          kind: 'offer',
          body: 'Dear {{employee_name}},\n\nEmployee code: {{employee_code}}\nDate: {{date}}\n\n',
        };
        this.success.set(`Created template "${created.name}".`);
      },
      error: (err: unknown) => {
        this.submitting.set(false);
        this.setError(err, 'Template could not be created.');
      },
    });
  }

  downloadPayslip(slip: Payslip): void {
    this.downloadPdf(`/api/v1/payroll/payslips/${slip.id}/download`, `payslip-${slip.year}-${String(slip.month).padStart(2, '0')}.pdf`);
  }

  downloadDocument(doc: EmployeeDocument): void {
    const slug = doc.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '') || 'document';
    this.downloadPdf(`/api/v1/payroll/documents/${doc.id}/download`, `${slug}.pdf`);
  }

  private downloadPdf(url: string, filename: string): void {
    this.clearMessages();
    this.http.get(url, { responseType: 'blob' }).subscribe({
      next: (blob) => {
        const objectUrl = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = objectUrl;
        link.download = filename;
        link.click();
        URL.revokeObjectURL(objectUrl);
      },
      error: (err: unknown) => this.setError(err, 'PDF download failed.'),
    });
  }

  private loadEmployees(): void {
    this.http.get<Employee[]>('/api/v1/employees?page_size=100').subscribe({
      next: (employees) => this.employees.set(employees),
      error: (err: unknown) => this.setError(err, 'Employees could not be loaded.'),
    });
  }

  private loadPayrollData(): void {
    this.loading.set(true);
    this.http.get<PayrollPeriod[]>('/api/v1/payroll/periods').subscribe({
      next: (periods) => {
        this.loading.set(false);
        this.periods.set(periods);
        if (periods.length && !this.selectedPeriod()) {
          this.selectedPeriod.set(periods[0]);
        }
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.setError(err, 'Payroll periods could not be loaded.');
      },
    });
    this.http.get<SalaryStructure[]>('/api/v1/payroll/salary-structures').subscribe({
      next: (structures) => this.salaryStructures.set(structures),
      error: (err: unknown) => this.setError(err, 'Salary structures could not be loaded.'),
    });
  }

  private loadDocumentsData(): void {
    this.loading.set(true);
    this.http.get<DocumentTemplate[]>('/api/v1/payroll/document-templates').subscribe({
      next: (templates) => this.templates.set(templates),
      error: (err: unknown) => this.setError(err, 'Document templates could not be loaded.'),
    });
    this.http.get<EmployeeDocument[]>('/api/v1/payroll/documents').subscribe({
      next: (docs) => {
        this.loading.set(false);
        this.documents.set(docs);
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.setError(err, 'Employee documents could not be loaded.');
      },
    });
  }

  private loadMyPayslips(): void {
    this.loading.set(true);
    this.http.get<Payslip[]>('/api/v1/payroll/payslips/me').subscribe({
      next: (slips) => {
        this.loading.set(false);
        this.myPayslips.set(slips);
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.setError(err, 'Your payslips could not be loaded.');
      },
    });
  }

  private loadMyDocuments(): void {
    this.loading.set(true);
    this.http.get<EmployeeDocument[]>('/api/v1/payroll/documents/me').subscribe({
      next: (docs) => {
        this.loading.set(false);
        this.myDocuments.set(docs);
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.setError(err, 'Your documents could not be loaded.');
      },
    });
  }

  private clearMessages(): void {
    this.error.set('');
    this.success.set('');
  }

  private setError(error: unknown, fallback: string): void {
    const detail = error instanceof HttpErrorResponse ? error.error?.detail : null;
    this.error.set(typeof detail === 'string' ? detail : fallback);
  }
}
