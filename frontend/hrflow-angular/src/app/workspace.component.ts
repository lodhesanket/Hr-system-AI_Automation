import { HttpClient } from '@angular/common/http';
import { Component, OnInit, signal } from '@angular/core';
import { NgIcon } from '@ng-icons/core';
import { ActivatedRoute } from '@angular/router';
import { Company, Department, Employee } from './auth.models';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-workspace',
  standalone: true,
  imports: [NgIcon],
  template: `
    @if (page() === 'dashboard') {
      <section class="page-heading">
        <p class="eyebrow">YOUR WORKSPACE</p>
        <h1>Good to see you, {{ greetingName() }}</h1>
        <p>Welcome to your {{ roleName() }} workspace at Coderize Technologies.</p>
      </section>
      <section class="welcome-panel">
        <div>
          <span class="status-label">PHASE 1 · FOUNDATION</span>
          <h2>Your HR workspace is ready</h2>
          <p>Authentication, role-based access, organization data, and employee visibility are set up.</p>
        </div>
        <div class="welcome-mark" aria-hidden="true"><ng-icon name="lucideBriefcaseBusiness" size="35px" /></div>
      </section>
      <div class="summary-grid">
        <article class="summary-card"><ng-icon name="lucideCircleUserRound" size="19px" aria-hidden="true" /><span>Signed in as</span><strong>{{ auth.user()?.email }}</strong><small>Verified account</small></article>
        <article class="summary-card"><ng-icon name="lucideShieldCheck" size="19px" aria-hidden="true" /><span>Access role</span><strong>{{ roleName() }}</strong><small>Permissions checked by the API</small></article>
        <article class="summary-card"><ng-icon name="lucideBadgeInfo" size="19px" aria-hidden="true" /><span>Environment</span><strong>Demo</strong><small>Synthetic data only</small></article>
      </div>
    } @else if (page() === 'organization') {
      <section class="page-heading"><p class="eyebrow">COMPANY</p><h1>Organization</h1><p>Company details and departments.</p></section>
      @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
      @if (company(); as currentCompany) {
        <section class="organization-card">
          <h2>{{ currentCompany.name }}</h2><p>{{ currentCompany.legal_name }}</p>
          <div class="details"><span><ng-icon name="lucideMapPin" size="15px" aria-hidden="true" />{{ currentCompany.address }}</span><span><ng-icon name="lucideBuilding2" size="15px" aria-hidden="true" />{{ currentCompany.timezone }}</span><span><ng-icon name="lucideBadgeInfo" size="15px" aria-hidden="true" />{{ currentCompany.currency }}</span></div>
        </section>
        <section class="table-card"><h2>Departments</h2>
          @for (department of departments(); track department.id) {
            <div class="table-row"><strong>{{ department.name }}</strong><span>{{ department.code }}</span></div>
          }
        </section>
      }
    } @else if (page() === 'profile') {
      <section class="page-heading"><p class="eyebrow">YOUR DETAILS</p><h1>My profile</h1><p>Your employee information.</p></section>
      @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
      @if (employees().length) {
        @for (employee of employees(); track employee.id) {
          <section class="profile-card">
            <div class="profile-heading"><div class="profile-avatar">{{ employee.first_name.slice(0, 1) }}{{ employee.last_name.slice(0, 1) }}</div><div><h2>{{ employee.first_name }} {{ employee.last_name }}</h2><p>{{ employee.designation }} · {{ employee.department }}</p></div><span class="status">{{ employee.employment_status }}</span></div>
            <dl class="profile-details">
              <div><dt>Employee code</dt><dd>{{ employee.employee_code }}</dd></div>
              <div><dt>Work email</dt><dd>{{ employee.work_email }}</dd></div>
              <div><dt>Personal email</dt><dd>{{ employee.personal_email || 'Not provided' }}</dd></div>
              <div><dt>Phone</dt><dd>{{ employee.phone || 'Not provided' }}</dd></div>
              <div><dt>Department</dt><dd>{{ employee.department }}</dd></div>
              <div><dt>Employment type</dt><dd>{{ employee.employment_type }}</dd></div>
              <div><dt>Joining date</dt><dd>{{ employee.joining_date }}</dd></div>
              <div><dt>Address</dt><dd>{{ employee.address || 'Not provided' }}</dd></div>
            </dl>
          </section>
        }
      } @else if (!error()) {
        <section class="empty-state"><div class="empty-icon"><ng-icon name="lucideUserRound" size="28px" aria-hidden="true" /></div><h2>No employee profile linked</h2><p>Ask HR to link an employee record to your account.</p></section>
      }
    } @else if (page() === 'audit') {
      <section class="page-heading"><p class="eyebrow">GOVERNANCE</p><h1>Audit log</h1><p>Recent authentication and session events.</p></section>
      @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
      <section class="table-card"><h2>Recent events</h2>
        @for (event of auditEvents(); track event['id']) {
          <div class="table-row"><strong>{{ event['action'] }}</strong><span>{{ event['outcome'] }}</span><small>{{ event['created_at'] }}</small></div>
        }
      </section>
    } @else {
      <section class="page-heading">
        <p class="eyebrow">PEOPLE</p>
        <h1>{{ page() === 'profile' ? 'My profile' : page() === 'team' ? 'My team' : 'Employee directory' }}</h1>
        <p>{{ page() === 'profile' ? 'Your employee record.' : 'Employee records visible to your role.' }}</p>
      </section>
      @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
      @if (employees().length) {
        <section class="table-card">
          <div class="table-head"><span>EMPLOYEE</span><span>DEPARTMENT</span><span>DESIGNATION</span><span>STATUS</span></div>
          @for (employee of employees(); track employee.id) {
            <div class="table-row employee-row">
              <span><strong>{{ employee.first_name }} {{ employee.last_name }}</strong><small>{{ employee.employee_code }} · {{ employee.work_email }}</small></span>
              <span>{{ employee.department }}</span><span>{{ employee.designation }}</span><span class="active-status">{{ employee.employment_status }}</span>
            </div>
          }
        </section>
      } @else if (!error()) {
        <section class="empty-state"><div class="empty-icon"><ng-icon name="lucideUserRound" size="28px" aria-hidden="true" /></div><h2>No employee details found</h2><p>Your account does not have an employee profile linked yet.</p></section>
      }
    }
  `,
  styles: `
    :host { display: block; }
    .page-heading { margin: 3px 0 27px; }.eyebrow { margin: 0 0 8px; color: #2457a7; font-size: 10px; font-weight: 750; letter-spacing: .12em; }
    h1 { margin: 0; color: #1d2c40; font-size: clamp(25px, 3vw, 32px); letter-spacing: -.04em; }.page-heading > p:last-child { margin: 9px 0 0; color: #718095; font-size: 13px; }
    .welcome-panel { display: flex; align-items: center; justify-content: space-between; min-height: 180px; padding: 30px 34px; border: 1px solid #dbe6f5; border-radius: 14px; background: linear-gradient(110deg, #edf4fd 0%, #f6f9fe 65%, #fff 100%); }
    .status-label { padding: 6px 9px; border: 1px solid #d2e0f3; border-radius: 20px; color: #2457a7; background: #fff9; font-size: 9px; font-weight: 750; letter-spacing: .08em; }
    .welcome-panel h2 { margin: 18px 0 6px; color: #203751; font-size: 20px; }.welcome-panel p { margin: 0; color: #66778d; font-size: 12px; }
    .welcome-mark { display: grid; place-items: center; width: 78px; height: 78px; border-radius: 24px; color: #fff; background: #2457a7; box-shadow: 0 12px 28px #2457a733; }
    .summary-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 18px; }
    .summary-card, .organization-card, .table-card, .empty-state { padding: 21px; border: 1px solid #e7ebf1; border-radius: 12px; background: #fff; }
    .summary-card { display: grid; gap: 8px; }.summary-card > ng-icon { color: #2457a7; }.summary-card span { color: #77869a; font-size: 11px; }.summary-card strong { color: #253850; font-size: 15px; overflow-wrap: anywhere; }.summary-card small { color: #9aa5b3; font-size: 10px; }
    .organization-card { margin-bottom: 16px; }.organization-card h2, .table-card h2 { margin: 0; color: #253850; font-size: 15px; }.organization-card p { margin: 6px 0 18px; color: #718095; font-size: 12px; }.details { display: flex; flex-wrap: wrap; gap: 8px 24px; color: #586a81; font-size: 11px; }.details span { display: inline-flex; align-items: center; gap: 6px; }
    .profile-card { padding: 23px; border: 1px solid #e7ebf1; border-radius: 12px; background: #fff; }.profile-heading { display: flex; align-items: center; gap: 13px; padding-bottom: 20px; border-bottom: 1px solid #edf0f4; }.profile-avatar { display: grid; place-items: center; width: 48px; height: 48px; border-radius: 50%; color: #2457a7; background: #eaf1fb; font-weight: 750; }.profile-heading h2 { margin: 0; color: #263b55; font-size: 16px; }.profile-heading p { margin: 5px 0 0; color: #718095; font-size: 11px; }.profile-heading .status { margin-left: auto; padding: 5px 9px; border-radius: 99px; color: #18764b; background: #eaf6ef; font-size: 10px; text-transform: capitalize; }.profile-details { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px 30px; margin: 0; padding-top: 21px; }.profile-details div { min-width: 0; }.profile-details dt { margin-bottom: 6px; color: #8591a0; font-size: 10px; }.profile-details dd { margin: 0; color: #34475f; font-size: 12px; overflow-wrap: anywhere; }
    .table-card { padding: 0 20px; }.table-card h2 { padding: 20px 0; }.table-head, .table-row { display: grid; grid-template-columns: 1.5fr 1fr 1fr .7fr; align-items: center; gap: 14px; padding: 14px 0; border-top: 1px solid #edf0f4; font-size: 11px; }.table-head { color: #8793a2; font-size: 9px; font-weight: 750; letter-spacing: .08em; }
    .table-row strong { display: block; color: #314259; font-size: 11px; }.table-row span { color: #637289; }.table-row small { display: block; margin-top: 4px; color: #8793a2; font-size: 10px; }.active-status { color: #18764b !important; }
    .empty-state { display: grid; justify-items: center; padding: 50px 18px; text-align: center; }.empty-icon { color: #7395c3; font-size: 28px; }.empty-state h2 { margin: 13px 0 5px; font-size: 15px; }.empty-state p { margin: 0; color: #7b899a; font-size: 12px; }
    .error { padding: 12px 14px; border-radius: 8px; color: #a4261a; background: #fff2f0; font-size: 12px; }
    @media (max-width: 760px) { .summary-grid { grid-template-columns: 1fr; }.welcome-panel { padding: 23px 20px; }.welcome-mark { width: 55px; height: 55px; border-radius: 18px; }.table-card { overflow-x: auto; }.table-head, .table-row { min-width: 600px; }.profile-details { grid-template-columns: 1fr; gap: 16px; } }
  `,
})
export class WorkspaceComponent implements OnInit {
  readonly page = signal('');
  readonly company = signal<Company | null>(null);
  readonly departments = signal<Department[]>([]);
  readonly employees = signal<Employee[]>([]);
  readonly auditEvents = signal<Record<string, string>[]>([]);
  readonly error = signal('');

  constructor(
    private readonly route: ActivatedRoute,
    private readonly http: HttpClient,
    readonly auth: AuthService,
  ) {}

  ngOnInit(): void {
    const page = this.route.snapshot.data['page'] as string;
    this.page.set(page);
    if (page === 'organization') {
      this.http.get<Company>('/api/v1/companies/current').subscribe({
        next: (company) => this.company.set(company),
        error: () => this.error.set('Company details could not be loaded. Please try again.'),
      });
      this.http.get<Department[]>('/api/v1/departments').subscribe({
        next: (departments) => this.departments.set(departments),
        error: () => this.error.set('Departments could not be loaded. Please try again.'),
      });
    } else if (page === 'profile') {
      this.http.get<Employee>('/api/v1/employees/me').subscribe({
        next: (employee) => this.employees.set([employee]),
        error: () => this.error.set('Your employee record could not be loaded.'),
      });
    } else if (page === 'team' || page === 'employees') {
      this.http.get<Employee[]>('/api/v1/employees').subscribe({
        next: (employees) => this.employees.set(employees),
        error: () => this.error.set('Employee records could not be loaded. Please try again.'),
      });
    } else if (page === 'audit') {
      this.http.get<Record<string, string>[]>('/api/v1/audit-logs').subscribe({
        next: (events) => this.auditEvents.set(events),
        error: () => this.error.set('Audit events could not be loaded. Please try again.'),
      });
    }
  }

  greetingName(): string {
    return this.auth.user()?.first_name ?? 'there';
  }

  roleName(): string {
    return (this.auth.user()?.roles[0] ?? 'user').replaceAll('_', ' ');
  }
}

