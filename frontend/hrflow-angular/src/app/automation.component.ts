import { DatePipe } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { NgIcon } from '@ng-icons/core';

import {
  AccessRequest,
  AutomationRule,
  AutomationRun,
  Employee,
  EmployeeChecklist,
  MockEmail,
} from './auth.models';

@Component({
  selector: 'app-automation',
  standalone: true,
  imports: [DatePipe, FormsModule, NgIcon],
  template: `
    @if (page() === 'automation') {
      <header class="page-heading">
        <div>
          <p class="eyebrow">WORKFLOWS</p>
          <h1>Automation center</h1>
          <p>Monitor event-driven workflows, scheduled jobs, retry failed runs, and inspect mock email delivery.</p>
        </div>
        <button type="button" class="button primary" (click)="runInternshipExpiryCheck()" [disabled]="submitting()">
          Run internship expiry check
        </button>
      </header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      @if (success()) { <p class="message success" role="status">{{ success() }}</p> }

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h2>Automation rules</h2>
            <p>Enable or pause automated handlers for HR domain events and schedules.</p>
          </div>
        </div>
        @if (loading()) {
          <p class="empty">Loading automation rules...</p>
        } @else if (!rules().length) {
          <p class="empty">No automation rules configured.</p>
        } @else {
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>RULE</th>
                  <th>TRIGGER</th>
                  <th>STATUS</th>
                  <th>ACTION</th>
                </tr>
              </thead>
              <tbody>
                @for (rule of rules(); track rule.id) {
                  <tr>
                    <td><strong>{{ rule.name }}</strong><small>{{ rule.code }}</small></td>
                    <td><code>{{ rule.trigger_type }}</code></td>
                    <td>
                      <span class="status" [class.inactive]="!rule.is_enabled">
                        {{ rule.is_enabled ? 'Enabled' : 'Paused' }}
                      </span>
                    </td>
                    <td class="row-actions">
                      <button type="button" class="text-button" (click)="toggleRule(rule)">
                        {{ rule.is_enabled ? 'Pause' : 'Enable' }}
                      </button>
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
            <h2>Run history</h2>
            <p>Recent workflow executions with attempt counts, summaries, and safe retry controls.</p>
          </div>
        </div>
        @if (!runs().length) {
          <div class="empty-state">
            <ng-icon name="lucideBot" size="22px" aria-hidden="true" />
            <h2>No automation runs recorded yet</h2>
            <p>Add an employee, initiate offboarding, or run the internship expiry check to see runs here.</p>
          </div>
        } @else {
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>RULE</th>
                  <th>STATUS</th>
                  <th>ATTEMPTS</th>
                  <th>STARTED</th>
                  <th>DETAILS</th>
                  <th>ACTION</th>
                </tr>
              </thead>
              <tbody>
                @for (run of runs(); track run.id) {
                  <tr>
                    <td><strong>{{ run.rule_name }}</strong><small>{{ run.trigger_type }}</small></td>
                    <td>
                      <span
                        class="status"
                        [class.pending]="run.status === 'running'"
                        [class.failed]="run.status === 'failed'"
                      >
                        {{ formatStatus(run.status) }}
                      </span>
                    </td>
                    <td>{{ run.attempt_count }}</td>
                    <td>{{ run.started_at | date:'short' }}</td>
                    <td class="detail-cell">{{ run.error_message || run.summary || '—' }}</td>
                    <td class="row-actions">
                      @if (run.status === 'failed') {
                        <button type="button" class="text-button" (click)="retryRun(run)">Retry</button>
                      } @else {
                        <span class="muted">—</span>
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
            <h2>Mock email adapter log</h2>
            <p>Demo emails dispatched by onboarding and reminder workflows.</p>
          </div>
        </div>
        @if (!emails().length) {
          <p class="empty">No mock emails sent yet.</p>
        } @else {
          <div class="list">
            @for (email of emails(); track email.id) {
              <div class="list-row">
                <div>
                  <strong>{{ email.subject }}</strong>
                  <small>To: {{ email.recipient_email }} · {{ email.created_at | date:'short' }}</small>
                  <p class="email-body">{{ email.body }}</p>
                </div>
                <span class="status">{{ email.status }}</span>
              </div>
            }
          </div>
        }
      </section>
    } @else {
      <header class="page-heading">
        <div>
          <p class="eyebrow">LIFECYCLE</p>
          <h1>Onboarding & offboarding</h1>
          <p>Track employee checklists, initiate offboarding, and approve mock access provisioning requests.</p>
        </div>
      </header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      @if (success()) { <p class="message success" role="status">{{ success() }}</p> }

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h2>Employee lifecycle checklists</h2>
            <p>Select an employee to view onboarding/offboarding tasks or initiate offboarding.</p>
          </div>
        </div>
        <div class="inline-form">
          <label>
            Employee
            <select name="lifecycleEmployee" [(ngModel)]="selectedEmployeeId" (ngModelChange)="loadEmployeeChecklists()">
              <option value="">Select employee</option>
              @for (emp of employees(); track emp.id) {
                <option [value]="emp.id">{{ emp.first_name }} {{ emp.last_name }} ({{ emp.employee_code }})</option>
              }
            </select>
          </label>
          <div class="form-action-cell">
            <button
              type="button"
              class="button secondary"
              [disabled]="!selectedEmployeeId || submitting()"
              (click)="initiateOffboarding()"
            >
              Initiate offboarding
            </button>
          </div>
        </div>

        @if (selectedEmployeeId && !checklists().length) {
          <p class="empty">No onboarding or offboarding checklists exist for this employee yet.</p>
        } @else if (checklists().length) {
          <div class="checklist-grid">
            @for (cl of checklists(); track cl.id) {
              <div class="checklist-card">
                <div class="checklist-header">
                  <div>
                    <strong>{{ cl.process_type === 'offboarding' ? 'Offboarding checklist' : 'Onboarding checklist' }}</strong>
                    <small>Started {{ cl.started_at | date:'mediumDate' }}</small>
                  </div>
                  <span class="status" [class.pending]="cl.status !== 'completed'">
                    {{ cl.status === 'completed' ? 'Completed' : 'In progress' }}
                  </span>
                </div>
                <div class="list">
                  @for (item of cl.items; track item.id) {
                    <div class="list-row">
                      <span>{{ item.title }}</span>
                      @if (item.status === 'completed') {
                        <span class="status">Done</span>
                      } @else {
                        <button type="button" class="text-button" (click)="completeItem(cl.employee_id, item.id)">
                          Mark complete
                        </button>
                      }
                    </div>
                  }
                </div>
              </div>
            }
          </div>
        }
      </section>

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h2>Access provisioning & revocation</h2>
            <p>Approve and execute mock IAM access requests generated by onboarding and offboarding.</p>
          </div>
        </div>
        @if (!accessRequests().length) {
          <p class="empty">No access requests found.</p>
        } @else {
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>EMPLOYEE</th>
                  <th>ACTION</th>
                  <th>SYSTEMS</th>
                  <th>STATUS</th>
                  <th>CONTROLS</th>
                </tr>
              </thead>
              <tbody>
                @for (req of accessRequests(); track req.id) {
                  <tr>
                    <td><strong>{{ req.employee_name }}</strong></td>
                    <td>{{ req.action === 'revoke' ? 'Revoke access' : 'Provision access' }}</td>
                    <td>{{ req.systems.join(', ') }}</td>
                    <td>
                      <span class="status" [class.pending]="req.status === 'pending'" [class.approved-stage]="req.status === 'approved'">
                        {{ formatStatus(req.status) }}
                      </span>
                    </td>
                    <td class="row-actions">
                      @if (req.status === 'pending') {
                        <button type="button" class="text-button" (click)="approveAccess(req)">Approve</button>
                      } @else if (req.status === 'approved') {
                        <button type="button" class="text-button" (click)="executeAccess(req)">Execute mock adapter</button>
                      } @else {
                        <span class="muted">Executed {{ req.executed_at | date:'short' }}</span>
                      }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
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
    .panel-heading { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-bottom: 17px; }
    .panel-heading h2 { margin: 0; color: #2b3c52; font-size: 15px; }
    .panel-heading p { margin: 5px 0 0; color: #8290a1; font-size: 11px; }
    .button { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 36px; padding: 8px 12px; border: 1px solid transparent; border-radius: 7px; font: inherit; font-size: 11px; font-weight: 650; cursor: pointer; }
    .button:disabled { cursor: not-allowed; opacity: .5; }
    .button.primary { color: #fff; background: #2457a7; }
    .button.secondary { border-color: #dce3ec; color: #475a72; background: #fff; }
    .inline-form { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 13px; padding: 15px 0; border-top: 1px solid #edf0f4; align-items: end; }
    .form-action-cell { display: flex; align-items: flex-end; }
    label { display: grid; gap: 6px; color: #4a5b70; font-size: 11px; font-weight: 650; }
    select { width: 100%; min-width: 0; padding: 9px 10px; border: 1px solid #d6deea; border-radius: 7px; color: #26374c; background: #fff; font: inherit; font-size: 12px; }
    .table-wrap { width: 100%; overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; text-align: left; font-size: 11px; }
    th { padding: 11px 8px; border-bottom: 1px solid #e7ebf1; color: #8591a0; font-size: 9px; letter-spacing: .07em; }
    td { padding: 13px 8px; border-bottom: 1px solid #edf0f4; color: #64748a; }
    td strong, td small { display: block; }
    td strong { color: #34475f; font-size: 11px; }
    td small { margin-top: 3px; color: #8591a0; font-size: 10px; }
    .detail-cell { max-width: 340px; }
    .row-actions { white-space: nowrap; }
    .text-button { padding: 4px 6px; border: 0; color: #2457a7; background: transparent; font: inherit; font-size: 11px; font-weight: 650; cursor: pointer; }
    .status { display: inline-block; padding: 4px 8px; border-radius: 99px; color: #18764b; background: #eaf6ef; font-size: 10px; font-weight: 600; }
    .status.inactive { color: #795b27; background: #f7f1e4; }
    .status.pending { color: #87641e; background: #fbf3dd; }
    .status.approved-stage { color: #2457a7; background: #edf3fc; }
    .status.failed { color: #a4261a; background: #fff2f0; }
    .list { display: grid; }
    .list-row { display: flex; align-items: center; justify-content: space-between; gap: 15px; padding: 12px 0; border-top: 1px solid #edf0f4; font-size: 12px; }
    .list-row strong { display: block; color: #33465e; font-size: 12px; }
    .list-row small { display: block; margin-top: 3px; color: #8793a2; font-size: 10px; }
    .email-body { margin: 5px 0 0; color: #64748a; font-size: 11px; white-space: pre-line; }
    .checklist-grid { display: grid; gap: 14px; margin-top: 10px; }
    .checklist-card { padding: 15px; border: 1px solid #e4eaf2; border-radius: 9px; background: #fafbfd; }
    .checklist-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
    .checklist-header strong { display: block; color: #2b3c52; font-size: 13px; }
    .checklist-header small { color: #8290a1; font-size: 10px; }
    .muted { color: #96a1b0; font-size: 11px; }
    .empty, .empty-state { padding: 20px; color: #8290a1; font-size: 11px; text-align: center; }
    .empty-state { display: grid; justify-items: center; gap: 8px; }
    .empty-state h2 { margin: 0; color: #3a4c63; font-size: 14px; }
    .empty-state p { margin: 0; }
    .message { padding: 11px 13px; border-radius: 7px; font-size: 12px; }
    .error { color: #a4261a; background: #fff2f0; }
    .success { color: #176942; background: #edf8f1; }
    @media (max-width: 760px) {
      .page-heading { flex-direction: column; align-items: flex-start; }
      .inline-form { grid-template-columns: 1fr; }
    }
  `,
})
export class AutomationComponent implements OnInit {
  readonly page = signal('');
  readonly loading = signal(false);
  readonly submitting = signal(false);
  readonly error = signal('');
  readonly success = signal('');

  readonly rules = signal<AutomationRule[]>([]);
  readonly runs = signal<AutomationRun[]>([]);
  readonly emails = signal<MockEmail[]>([]);

  readonly employees = signal<Employee[]>([]);
  readonly checklists = signal<EmployeeChecklist[]>([]);
  readonly accessRequests = signal<AccessRequest[]>([]);
  selectedEmployeeId = '';

  constructor(
    private readonly route: ActivatedRoute,
    private readonly http: HttpClient,
  ) {}

  ngOnInit(): void {
    const page = this.route.snapshot.data['page'] as string;
    this.page.set(page);
    if (page === 'automation') {
      this.loadAutomationCenter();
    } else {
      this.loadLifecycle();
    }
  }

  formatStatus(status: string): string {
    return status.charAt(0).toUpperCase() + status.slice(1).replaceAll('_', ' ');
  }

  toggleRule(rule: AutomationRule): void {
    this.clearMessages();
    this.http.patch<AutomationRule>(`/api/v1/automation/rules/${rule.id}`, { is_enabled: !rule.is_enabled }).subscribe({
      next: (updated) => {
        this.rules.update((items) => items.map((r) => (r.id === updated.id ? updated : r)));
        this.success.set(`${updated.name} ${updated.is_enabled ? 'enabled' : 'paused'}.`);
      },
      error: (err: unknown) => this.setError(err, 'Automation rule could not be updated.'),
    });
  }

  runInternshipExpiryCheck(): void {
    this.clearMessages();
    this.submitting.set(true);
    this.http.post<AutomationRun[]>('/api/v1/automation/jobs/internship-expiry', {}).subscribe({
      next: () => {
        this.submitting.set(false);
        this.success.set('Internship expiry check completed.');
        this.loadAutomationCenter();
      },
      error: (err: unknown) => {
        this.submitting.set(false);
        this.setError(err, 'Internship expiry check failed.');
      },
    });
  }

  retryRun(run: AutomationRun): void {
    this.clearMessages();
    this.http.post<AutomationRun>(`/api/v1/automation/runs/${run.id}/retry`, {}).subscribe({
      next: (updated) => {
        this.runs.update((items) => items.map((r) => (r.id === updated.id ? updated : r)));
        this.success.set(`Retried "${updated.rule_name}" (status: ${updated.status}).`);
      },
      error: (err: unknown) => this.setError(err, 'Run retry failed.'),
    });
  }

  loadEmployeeChecklists(): void {
    if (!this.selectedEmployeeId) {
      this.checklists.set([]);
      return;
    }
    this.http.get<EmployeeChecklist[]>(`/api/v1/lifecycle/${this.selectedEmployeeId}/checklist`).subscribe({
      next: (items) => this.checklists.set(items),
      error: (err: unknown) => this.setError(err, 'Checklists could not be loaded.'),
    });
  }

  completeItem(employeeId: string, itemId: string): void {
    this.clearMessages();
    this.http.post<EmployeeChecklist>(`/api/v1/lifecycle/${employeeId}/checklist-items/${itemId}/complete`, {}).subscribe({
      next: (updated) => {
        this.checklists.update((items) => items.map((cl) => (cl.id === updated.id ? updated : cl)));
        this.success.set('Checklist item marked complete.');
      },
      error: (err: unknown) => this.setError(err, 'Checklist item could not be updated.'),
    });
  }

  initiateOffboarding(): void {
    if (!this.selectedEmployeeId) return;
    if (!window.confirm('Initiate offboarding for this employee? This creates an exit checklist, experience letter draft, and access revocation request.')) {
      return;
    }
    this.clearMessages();
    this.submitting.set(true);
    this.http.post<EmployeeChecklist[]>(`/api/v1/lifecycle/${this.selectedEmployeeId}/offboard`, {}).subscribe({
      next: (items) => {
        this.submitting.set(false);
        this.checklists.set(items);
        this.success.set('Offboarding workflow initiated.');
        this.loadAccessRequests();
      },
      error: (err: unknown) => {
        this.submitting.set(false);
        this.setError(err, 'Offboarding could not be initiated.');
      },
    });
  }

  approveAccess(req: AccessRequest): void {
    this.clearMessages();
    this.http.post<AccessRequest>(`/api/v1/lifecycle/access-requests/${req.id}/approve`, {}).subscribe({
      next: (updated) => {
        this.accessRequests.update((items) => items.map((r) => (r.id === updated.id ? updated : r)));
        this.success.set(`Approved ${updated.action} request for ${updated.employee_name}.`);
      },
      error: (err: unknown) => this.setError(err, 'Access request could not be approved.'),
    });
  }

  executeAccess(req: AccessRequest): void {
    this.clearMessages();
    this.http.post<AccessRequest>(`/api/v1/lifecycle/access-requests/${req.id}/execute`, {}).subscribe({
      next: (updated) => {
        this.accessRequests.update((items) => items.map((r) => (r.id === updated.id ? updated : r)));
        this.success.set(`Executed mock ${updated.action} adapter for ${updated.employee_name}.`);
      },
      error: (err: unknown) => this.setError(err, 'Access request could not be executed.'),
    });
  }

  private loadAutomationCenter(): void {
    this.loading.set(true);
    this.http.get<AutomationRule[]>('/api/v1/automation/rules').subscribe({
      next: (rules) => {
        this.loading.set(false);
        this.rules.set(rules);
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.setError(err, 'Automation rules could not be loaded.');
      },
    });
    this.http.get<AutomationRun[]>('/api/v1/automation/runs').subscribe({
      next: (runs) => this.runs.set(runs),
      error: (err: unknown) => this.setError(err, 'Automation runs could not be loaded.'),
    });
    this.http.get<MockEmail[]>('/api/v1/automation/emails').subscribe({
      next: (emails) => this.emails.set(emails),
      error: (err: unknown) => this.setError(err, 'Mock email log could not be loaded.'),
    });
  }

  private loadLifecycle(): void {
    this.http.get<Employee[]>('/api/v1/employees?page_size=100').subscribe({
      next: (employees) => this.employees.set(employees),
      error: (err: unknown) => this.setError(err, 'Employees could not be loaded.'),
    });
    this.loadAccessRequests();
  }

  private loadAccessRequests(): void {
    this.http.get<AccessRequest[]>('/api/v1/lifecycle/access-requests').subscribe({
      next: (reqs) => this.accessRequests.set(reqs),
      error: (err: unknown) => this.setError(err, 'Access requests could not be loaded.'),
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
