import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Component, OnInit, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { NgIcon } from '@ng-icons/core';
import { ActivatedRoute } from '@angular/router';

import {
  AttendanceMonth,
  AttendanceReportRecord,
  AttendanceRecord,
  Department,
  Designation,
  Employee,
  LeaveBalance,
  LeaveRequest,
  LeaveType,
  NotificationItem,
  TeamAttendanceRecord,
} from './auth.models';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-core-hr',
  standalone: true,
  imports: [DatePipe, FormsModule, NgIcon],
  template: `
    @if (page() === 'organization') {
      <header class="page-heading">
        <div><p class="eyebrow">COMPANY</p><h1>Organization</h1><p>Manage departments and designations.</p></div>
      </header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      @if (success()) { <p class="message success" role="status">{{ success() }}</p> }
      @if (company()) {
        <section class="company-banner">
          <ng-icon name="lucideBuilding2" size="24px" aria-hidden="true" />
          <div><h2>{{ company()?.name }}</h2><p>{{ company()?.legal_name }} · {{ company()?.address }}</p></div>
        </section>
      }
      <section class="panel">
        <div class="panel-heading"><div><h2>Departments</h2><p>Teams within the company.</p></div>
          @if (canManageOrganization()) { <button type="button" class="button secondary" (click)="showDepartmentForm.set(!showDepartmentForm())">Add department</button> }
        </div>
        @if (showDepartmentForm()) {
          <form class="inline-form" (ngSubmit)="createDepartment()">
            <label>Department name<input name="departmentName" [(ngModel)]="departmentForm.name" required maxlength="120" /></label>
            <label>Code<input name="departmentCode" [(ngModel)]="departmentForm.code" required maxlength="30" pattern="[A-Z0-9_-]+" /></label>
            <button class="button primary" type="submit">Save department</button>
          </form>
        }
        <div class="list">
          @for (department of departments(); track department.id) {
            <div class="list-row"><span><ng-icon name="lucideBuilding2" size="16px" aria-hidden="true" /><strong>{{ department.name }}</strong></span><small>{{ department.code }}</small></div>
          }
          @if (!departments().length) { <p class="empty">No departments are configured.</p> }
        </div>
      </section>
      <section class="panel">
        <div class="panel-heading"><div><h2>Designations</h2><p>Job titles and levels.</p></div>
          @if (canManageOrganization()) { <button type="button" class="button secondary" (click)="showDesignationForm.set(!showDesignationForm())">Add designation</button> }
        </div>
        @if (showDesignationForm()) {
          <form class="inline-form" (ngSubmit)="createDesignation()">
            <label>Title<input name="designationTitle" [(ngModel)]="designationForm.title" required maxlength="120" /></label>
            <label>Level<input name="designationLevel" [(ngModel)]="designationForm.level" required maxlength="40" /></label>
            <button class="button primary" type="submit">Save designation</button>
          </form>
        }
        <div class="list">
          @for (designation of designations(); track designation.id) {
            <div class="list-row"><span><ng-icon name="lucideBriefcaseBusiness" size="16px" aria-hidden="true" /><strong>{{ designation.title }}</strong></span><small>{{ designation.level }}</small></div>
          }
          @if (!designations().length) { <p class="empty">No designations are configured.</p> }
        </div>
      </section>
    } @else if (page() === 'employees') {
      <header class="page-heading">
        <div><p class="eyebrow">PEOPLE</p><h1>Employee directory</h1><p>Find and manage employee records.</p></div>
        <button type="button" class="button primary" (click)="startCreateEmployee()"><ng-icon name="lucideUserRoundPlus" size="16px" />Add employee</button>
      </header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      @if (success()) { <p class="message success" role="status">{{ success() }}</p> }
      <section class="panel">
        <form class="search-form" (ngSubmit)="loadEmployees()">
          <label class="search-box"><ng-icon name="lucideSearch" size="17px" /><input name="search" [(ngModel)]="search" placeholder="Search name, email or employee code" /></label>
          <button type="submit" class="button secondary">Search</button>
        </form>
        @if (showEmployeeForm()) {
          <form class="employee-form" (ngSubmit)="saveEmployee()">
            <div class="form-heading"><h2>{{ editingEmployee() ? 'Edit employee' : 'Add employee' }}</h2><button type="button" class="icon-button" aria-label="Close form" (click)="closeEmployeeForm()">×</button></div>
            <div class="form-grid">
              <label>First name<input name="firstName" [(ngModel)]="employeeForm.first_name" required maxlength="80" /></label>
              <label>Last name<input name="lastName" [(ngModel)]="employeeForm.last_name" required maxlength="80" /></label>
              @if (!editingEmployee()) { <label>Work email<input name="workEmail" type="email" [(ngModel)]="employeeForm.work_email" required /></label> }
              <label>Department<select name="department" [(ngModel)]="employeeForm.department_id" required><option value="">Select department</option>@for (item of departments(); track item.id) { <option [value]="item.id">{{ item.name }}</option> }</select></label>
              <label>Designation<select name="designation" [(ngModel)]="employeeForm.designation_id" required><option value="">Select designation</option>@for (item of designations(); track item.id) { <option [value]="item.id">{{ item.title }}</option> }</select></label>
              <label>Manager<select name="manager" [(ngModel)]="employeeForm.manager_id"><option value="">No manager assigned</option>@for (item of managers(); track item.id) { <option [value]="item.id">{{ item.first_name }} {{ item.last_name }}</option> }</select></label>
              @if (!editingEmployee()) {
                <label>Employment type<select name="employmentType" [(ngModel)]="employeeForm.employment_type"><option value="permanent">Permanent</option><option value="contract">Contract</option><option value="intern">Intern</option></select></label>
                <label>Joining date<input name="joiningDate" type="date" [(ngModel)]="employeeForm.joining_date" required /></label>
              } @else {
                <label>Phone<input name="phone" [(ngModel)]="employeeForm.phone" maxlength="30" /></label>
                <label>Address<input name="address" [(ngModel)]="employeeForm.address" maxlength="300" /></label>
              }
            </div>
            <div class="form-actions"><button type="button" class="button secondary" (click)="closeEmployeeForm()">Cancel</button><button type="submit" class="button primary">{{ editingEmployee() ? 'Save changes' : 'Create employee' }}</button></div>
          </form>
        }
        <div class="table-wrap">
          <table>
            <thead><tr><th>Employee</th><th>Department</th><th>Designation</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
              @for (employee of employees(); track employee.id) {
                <tr>
                  <td><strong>{{ employee.first_name }} {{ employee.last_name }}</strong><small>{{ employee.employee_code }} · {{ employee.work_email }}</small></td>
                  <td>{{ employee.department }}</td><td>{{ employee.designation }}</td><td><span class="status" [class.inactive]="employee.employment_status !== 'active'">{{ employee.employment_status }}</span></td>
                  <td class="row-actions">
                    <button class="text-button" type="button" (click)="startEditEmployee(employee)">Edit</button>
                    @if (employee.employment_status === 'active') { <button class="text-button danger-text" type="button" (click)="deactivateEmployee(employee)">Deactivate</button> }
                  </td>
                </tr>
              }
            </tbody>
          </table>
          @if (!employees().length) { <p class="empty">No matching employee records.</p> }
        </div>
        <div class="pagination"><button class="button secondary" type="button" [disabled]="pageNumber() <= 1" (click)="changePage(-1)">Previous</button><span>Page {{ pageNumber() }}</span><button class="button secondary" type="button" [disabled]="employees().length < 50" (click)="changePage(1)">Next</button></div>
      </section>
    } @else if (page() === 'attendance') {
      <header class="page-heading"><div><p class="eyebrow">TIME & ATTENDANCE</p><h1>{{ isManager() ? 'Team attendance' : 'My attendance' }}</h1><p>{{ isManager() ? 'Monthly attendance for your direct reports.' : 'Record your workday and review your attendance.' }}</p></div></header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      @if (success()) { <p class="message success" role="status">{{ success() }}</p> }
      @if (!isManager()) {
        <section class="attendance-action panel">
          <div><span class="eyebrow">TODAY</span><strong>{{ todayLabel() }}</strong><small>{{ todayRecord() ? todayRecord()?.status : 'Not checked in yet' }}</small></div>
          @if (!todayRecord()) { <button class="button primary" type="button" (click)="attendanceAction('check-in')">Check in</button> }
          @else if (!todayRecord()?.check_out_at) { <button class="button primary" type="button" (click)="attendanceAction('check-out')">Check out</button> }
          @else { <span class="status">Day completed</span> }
        </section>
        @if (attendanceSummary(); as summary) {
          <div class="summary-grid"><article class="summary-card"><span>Days present</span><strong>{{ summary.present_days }}</strong></article><article class="summary-card"><span>Hours recorded</span><strong>{{ (summary.total_minutes / 60).toFixed(1) }}</strong></article><article class="summary-card"><span>Month</span><strong>{{ monthLabel(summary.year, summary.month) }}</strong></article></div>
          <section class="panel"><div class="panel-heading"><div><h2>Monthly records</h2><p>Check-in and check-out history.</p></div><div class="month-controls"><button class="icon-button" type="button" aria-label="Previous month" (click)="changeAttendanceMonth(-1)">‹</button><span>{{ monthLabel(summary.year, summary.month) }}</span><button class="icon-button" type="button" aria-label="Next month" (click)="changeAttendanceMonth(1)">›</button></div></div>
            <div class="list">
              @for (record of summary.records; track record.id) {
                <div class="list-row"><span><strong>{{ record.work_date }}</strong><small>{{ record.check_in_at ? formatTime(record.check_in_at) : '—' }} – {{ record.check_out_at ? formatTime(record.check_out_at) : 'In progress' }}</small></span><span>{{ (record.total_minutes / 60).toFixed(1) }} hrs</span><small class="status">{{ record.status }}</small></div>
              }
              @if (!summary.records.length) { <p class="empty">No attendance records for this month.</p> }
            </div>
          </section>
        }
      } @else {
        <section class="panel"><div class="panel-heading"><div><h2>Team records</h2><p>{{ monthLabel(selectedYear(), selectedMonth()) }}</p></div><div class="month-controls"><button class="icon-button" type="button" aria-label="Previous month" (click)="changeAttendanceMonth(-1)">‹</button><button class="icon-button" type="button" aria-label="Next month" (click)="changeAttendanceMonth(1)">›</button></div></div>
          <div class="table-wrap"><table><thead><tr><th>Employee</th><th>Date</th><th>Check-in</th><th>Check-out</th><th>Hours</th><th>Status</th></tr></thead><tbody>
            @for (record of teamAttendance(); track record.id) { <tr><td><strong>{{ record.employee_name }}</strong><small>{{ record.employee_code }}</small></td><td>{{ record.work_date }}</td><td>{{ record.check_in_at ? formatTime(record.check_in_at) : '—' }}</td><td>{{ record.check_out_at ? formatTime(record.check_out_at) : '—' }}</td><td>{{ (record.total_minutes / 60).toFixed(1) }}</td><td>{{ record.status }}</td></tr> }
          </tbody></table>
          @if (!teamAttendance().length) { <p class="empty">No team attendance records for this month.</p> }</div>
        </section>
      }
    } @else if (page() === 'attendance-reports') {
      <header class="page-heading"><div><p class="eyebrow">TIME & ATTENDANCE</p><h1>Attendance reports</h1><p>Company attendance records for the selected month.</p></div></header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      <section class="panel"><div class="panel-heading"><h2>{{ monthLabel(selectedYear(), selectedMonth()) }}</h2><div class="month-controls"><button class="icon-button" type="button" aria-label="Previous month" (click)="changeAttendanceMonth(-1)">‹</button><button class="icon-button" type="button" aria-label="Next month" (click)="changeAttendanceMonth(1)">›</button></div></div>
        <div class="table-wrap"><table><thead><tr><th>Employee</th><th>Date</th><th>Hours</th><th>Status</th><th>Correction</th></tr></thead><tbody>
          @for (record of attendanceReport(); track record.id) { <tr><td><strong>{{ record.employee_name }}</strong><small>{{ record.employee_code }}</small></td><td>{{ record.work_date }}</td><td>{{ (record.total_minutes / 60).toFixed(1) }}</td><td>{{ record.status }}</td><td><button class="text-button" type="button" (click)="correctAttendance(record)">Correct</button></td></tr> }
        </tbody></table>
        @if (!attendanceReport().length) { <p class="empty">No attendance records for this month.</p> }</div>
      </section>
    } @else if (page() === 'leave') {
      <header class="page-heading"><div><p class="eyebrow">TIME AWAY</p><h1>Leave</h1><p>Review your balance and manage leave requests.</p></div></header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      @if (success()) { <p class="message success" role="status">{{ success() }}</p> }
      @if (canManageOrganization()) {
        <section class="panel policy-panel">
          <div class="panel-heading"><div><h2>Leave policies</h2><p>Active leave types and annual entitlements.</p></div><button class="button secondary" type="button" (click)="showLeaveTypeForm.set(!showLeaveTypeForm())">{{ showLeaveTypeForm() ? 'Close' : 'Add leave type' }}</button></div>
          @if (showLeaveTypeForm()) {
            <form class="inline-form" (ngSubmit)="createLeaveType()">
              <label>Code<input name="leaveCode" [(ngModel)]="leaveTypeForm.code" required pattern="[a-z0-9_-]+" maxlength="40" /></label>
              <label>Name<input name="leaveName" [(ngModel)]="leaveTypeForm.name" required maxlength="100" /></label>
              <label>Annual days<input name="leaveEntitlement" type="number" [(ngModel)]="leaveTypeForm.annual_entitlement" required min="0.5" max="366" step="0.5" /></label>
              <label class="checkbox-label"><input name="carryForward" type="checkbox" [(ngModel)]="leaveTypeForm.carry_forward_allowed" />Carry forward allowed</label>
              <label class="checkbox-label"><input name="leaveDocument" type="checkbox" [(ngModel)]="leaveTypeForm.requires_document" />Document required</label>
              <button type="submit" class="button primary">Save leave type</button>
            </form>
          }
          <div class="policy-list">@for (item of leaveTypes(); track item.id) { <span><strong>{{ item.name }}</strong><small>{{ item.annual_entitlement }} days/year</small></span> }</div>
        </section>
      }
      <div class="summary-grid">
        @for (balance of leaveBalances(); track balance.leave_type_id) { <article class="summary-card"><ng-icon name="lucideCalendarDays" size="18px" /><span>{{ balance.name }}</span><strong>{{ balance.available }} days available</strong><small>{{ balance.used }} used · {{ balance.pending }} pending</small></article> }
      </div>
      <section class="panel">
        <div class="panel-heading"><div><h2>Request leave</h2><p>Leave duration includes all calendar days.</p></div></div>
        <form class="leave-form" (ngSubmit)="submitLeave()">
          <label>Leave type<select name="leaveType" [(ngModel)]="leaveForm.leave_type_id" required><option value="">Select leave type</option>@for (item of leaveTypes(); track item.id) { <option [value]="item.id">{{ item.name }}</option> }</select></label>
          <label>From<input name="startDate" type="date" [(ngModel)]="leaveForm.start_date" required /></label>
          <label>To<input name="endDate" type="date" [(ngModel)]="leaveForm.end_date" required /></label>
          <label class="reason-field">Reason<textarea name="reason" [(ngModel)]="leaveForm.reason" required minlength="5" maxlength="2000" rows="2"></textarea></label>
          <button type="submit" class="button primary">Send request</button>
        </form>
      </section>
      <section class="panel"><div class="panel-heading"><div><h2>My requests</h2><p>Request status and manager decisions.</p></div></div>
        <div class="list">
          @for (request of leaveRequests(); track request.id) {
            <div class="request-row"><div><strong>{{ request.leave_type }} · {{ request.total_days }} day(s)</strong><small>{{ request.start_date }} to {{ request.end_date }} · {{ request.reason }}</small>@if (request.manager_comments) { <small>Manager: {{ request.manager_comments }}</small> }</div><span class="status" [class.inactive]="request.status === 'rejected' || request.status === 'cancelled'">{{ request.status }}</span>@if (request.status === 'pending') { <button class="text-button danger-text" type="button" (click)="cancelLeave(request)">Cancel</button> }</div>
          }
          @if (!leaveRequests().length) { <p class="empty">You haven’t submitted any leave requests.</p> }
        </div>
      </section>
    } @else if (page() === 'approvals') {
      <header class="page-heading"><div><p class="eyebrow">MANAGER WORKSPACE</p><h1>Leave approvals</h1><p>Review requests from your direct reports.</p></div></header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      @if (success()) { <p class="message success" role="status">{{ success() }}</p> }
      <section class="panel"><div class="list">
        @for (request of pendingApprovals(); track request.id) {
          <article class="approval-card"><div><span class="status pending">Needs review</span><h2>{{ request.employee_name }} · {{ request.leave_type }}</h2><p>{{ request.start_date }} to {{ request.end_date }} · {{ request.total_days }} calendar day(s)</p><p>{{ request.reason }}</p></div><label>Decision note<textarea [name]="'decision-' + request.id" [(ngModel)]="decisionComments[request.id]" rows="2" maxlength="1000" placeholder="Required when rejecting"></textarea></label><div class="form-actions"><button class="button secondary" type="button" (click)="decideLeave(request, 'rejected')">Reject</button><button class="button primary" type="button" (click)="decideLeave(request, 'approved')">Approve</button></div></article>
        }
        @if (!pendingApprovals().length) { <div class="empty-state"><ng-icon name="lucideClipboardList" size="26px" /><h2>No requests to review</h2><p>New team requests will appear here.</p></div> }
      </div></section>
    } @else {
      <header class="page-heading"><div><p class="eyebrow">UPDATES</p><h1>Notifications</h1><p>Leave requests and account updates.</p></div></header>
      @if (error()) { <p class="message error" role="alert">{{ error() }}</p> }
      <section class="panel"><div class="list">
        @for (item of notifications(); track item.id) { <div class="notification-row" [class.unread]="!item.read_at"><ng-icon name="lucideBell" size="18px" aria-hidden="true" /><div><strong>{{ item.title }}</strong><p>{{ item.body }}</p><small>{{ item.created_at | date:'medium' }}</small></div>@if (!item.read_at) { <button class="text-button" type="button" (click)="markRead(item)">Mark read</button> }</div> }
        @if (!notifications().length) { <div class="empty-state"><ng-icon name="lucideBell" size="26px" /><h2>You’re all caught up</h2><p>Notifications will appear here when there’s an update.</p></div> }
      </div></section>
    }
  `,
  styles: `
    :host { display: block; color: #26374c; }
    .page-heading { display: flex; align-items: flex-end; justify-content: space-between; gap: 18px; margin: 3px 0 25px; }
    .page-heading h1 { margin: 0; font-size: clamp(25px, 3vw, 32px); letter-spacing: -.04em; }
    .page-heading p:last-child { margin: 8px 0 0; color: #718095; font-size: 13px; }
    .eyebrow { margin: 0 0 8px; color: #2457a7; font-size: 10px; font-weight: 750; letter-spacing: .11em; }
    .panel, .company-banner { margin-bottom: 17px; padding: 21px; border: 1px solid #e7ebf1; border-radius: 12px; background: #fff; }
    .company-banner { display: flex; align-items: center; gap: 14px; color: #2457a7; background: #f3f7fd; }
    .company-banner h2 { margin: 0; color: #26374c; font-size: 15px; }.company-banner p { margin: 4px 0 0; color: #718095; font-size: 12px; }
    .panel-heading, .form-heading { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-bottom: 17px; }
    .panel-heading h2, .form-heading h2 { margin: 0; color: #2b3c52; font-size: 15px; }.panel-heading p { margin: 5px 0 0; color: #8290a1; font-size: 11px; }
    .button { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 36px; padding: 8px 12px; border: 1px solid transparent; border-radius: 7px; font: inherit; font-size: 11px; font-weight: 650; cursor: pointer; }
    .button:disabled { cursor: not-allowed; opacity: .5; }.button.primary { color: #fff; background: #2457a7; }.button.secondary { border-color: #dce3ec; color: #475a72; background: #fff; }
    .inline-form, .form-grid, .leave-form { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 13px; padding: 15px 0; border-top: 1px solid #edf0f4; }
    label { display: grid; gap: 6px; color: #4a5b70; font-size: 11px; font-weight: 650; }
    input, select, textarea { width: 100%; min-width: 0; padding: 9px 10px; border: 1px solid #d6deea; border-radius: 7px; color: #26374c; background: #fff; font: inherit; font-size: 12px; }
    input:focus, select:focus, textarea:focus { outline: 3px solid #2457a71f; border-color: #2457a7; }
    .list { display: grid; }.list-row, .request-row, .notification-row { display: flex; align-items: center; justify-content: space-between; gap: 15px; padding: 14px 0; border-top: 1px solid #edf0f4; font-size: 12px; }
    .list-row > span { display: flex; align-items: center; gap: 9px; color: #52657e; }.list-row strong, .request-row strong, .notification-row strong { color: #33465e; font-size: 12px; }.list-row small, .request-row small, .notification-row small { color: #8793a2; font-size: 10px; }
    .search-form { display: flex; gap: 9px; margin-bottom: 14px; }.search-box { display: flex; flex: 1; align-items: center; gap: 8px; color: #8090a3; }.search-box input { max-width: 420px; }
    .employee-form { margin: 12px 0 18px; padding: 17px; border: 1px solid #e4eaf2; border-radius: 9px; background: #fafbfd; }.form-heading { margin-bottom: 10px; }.form-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); border: 0; padding: 0; }
    .form-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 14px; }.icon-button { display: inline-grid; place-items: center; width: 30px; height: 30px; border: 1px solid #e1e6ed; border-radius: 7px; color: #53647b; background: #fff; font: inherit; font-size: 19px; cursor: pointer; }
    .table-wrap { width: 100%; overflow-x: auto; }table { width: 100%; border-collapse: collapse; text-align: left; font-size: 11px; }th { padding: 11px 8px; border-bottom: 1px solid #e7ebf1; color: #8591a0; font-size: 9px; letter-spacing: .07em; }td { padding: 13px 8px; border-bottom: 1px solid #edf0f4; color: #64748a; }td strong, td small { display: block; }td strong { color: #34475f; font-size: 11px; }td small { margin-top: 4px; color: #8591a0; font-size: 10px; }.row-actions { white-space: nowrap; }
    .text-button { padding: 4px 6px; border: 0; color: #2457a7; background: transparent; font: inherit; font-size: 11px; font-weight: 650; cursor: pointer; }.danger-text { color: #b42318; }
    .status { padding: 4px 8px; border-radius: 99px; color: #18764b; background: #eaf6ef; font-size: 10px; }.status.inactive { color: #795b27; background: #f7f1e4; }.status.pending { color: #87641e; background: #fbf3dd; }
    .pagination, .month-controls { display: flex; align-items: center; justify-content: center; gap: 12px; margin-top: 16px; color: #718095; font-size: 11px; }.month-controls { margin: 0; }
    .attendance-action { display: flex; align-items: center; justify-content: space-between; }.attendance-action > div { display: grid; gap: 5px; }.attendance-action strong { color: #31455e; font-size: 15px; }.attendance-action small { color: #8290a1; font-size: 11px; }
    .summary-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin: 0 0 17px; }.summary-card { display: grid; gap: 8px; padding: 17px; border: 1px solid #e7ebf1; border-radius: 10px; background: #fff; }.summary-card ng-icon { color: #2457a7; }.summary-card span { color: #7b899a; font-size: 10px; }.summary-card strong { color: #30445e; font-size: 15px; }.summary-card small { color: #8793a2; font-size: 10px; }
    .leave-form { grid-template-columns: repeat(3, minmax(0, 1fr)); border: 0; padding: 0; }.reason-field { grid-column: 1 / -1; }.leave-form > button { justify-self: start; }.request-row { align-items: flex-start; }.request-row > div { display: grid; gap: 5px; }.approval-card { display: grid; gap: 12px; padding: 18px 0; border-top: 1px solid #edf0f4; }.approval-card h2 { margin: 10px 0 5px; color: #30445e; font-size: 13px; }.approval-card p { margin: 4px 0; color: #718095; font-size: 11px; }.approval-card label { max-width: 600px; }
    .checkbox-label { display: flex; align-items: center; gap: 8px; }.checkbox-label input { width: auto; }.policy-list { display: flex; flex-wrap: wrap; gap: 10px 22px; }.policy-list span { display: grid; gap: 4px; }.policy-list strong { color: #34475f; font-size: 11px; }.policy-list small { color: #8290a1; font-size: 10px; }
    .notification-row { align-items: flex-start; justify-content: flex-start; }.notification-row ng-icon { flex: 0 0 auto; color: #6880a0; }.notification-row > div { flex: 1; }.notification-row p { margin: 5px 0; color: #64748a; font-size: 11px; }.notification-row.unread { background: #f8faff; }.empty, .empty-state { padding: 20px; color: #8290a1; font-size: 11px; text-align: center; }.empty-state { display: grid; justify-items: center; gap: 8px; }.empty-state h2 { margin: 0; color: #3a4c63; font-size: 14px; }.empty-state p { margin: 0; }.message { padding: 11px 13px; border-radius: 7px; font-size: 12px; }.error { color: #a4261a; background: #fff2f0; }.success { color: #176942; background: #edf8f1; }
    @media (max-width: 760px) { .page-heading { align-items: flex-start; }.inline-form, .form-grid, .leave-form { grid-template-columns: 1fr 1fr; }.summary-grid { grid-template-columns: 1fr; }.panel { padding: 15px; }.page-heading .button { padding: 7px; }.page-heading .button ng-icon { display: none; } }
    @media (max-width: 480px) { .inline-form, .form-grid, .leave-form { grid-template-columns: 1fr; }.reason-field { grid-column: auto; }.page-heading { flex-direction: column; }.attendance-action { align-items: flex-start; gap: 14px; flex-direction: column; } }
  `,
})
export class CoreHrComponent implements OnInit {
  readonly page = signal('');
  readonly company = signal<{ id: string; name: string; legal_name: string; address: string } | null>(null);
  readonly companyId = signal('');
  readonly departments = signal<Department[]>([]);
  readonly designations = signal<Designation[]>([]);
  readonly employees = signal<Employee[]>([]);
  readonly managers = signal<Employee[]>([]);
  readonly attendanceSummary = signal<AttendanceMonth | null>(null);
  readonly teamAttendance = signal<TeamAttendanceRecord[]>([]);
  readonly attendanceReport = signal<AttendanceReportRecord[]>([]);
  readonly leaveTypes = signal<LeaveType[]>([]);
  readonly leaveBalances = signal<LeaveBalance[]>([]);
  readonly leaveRequests = signal<LeaveRequest[]>([]);
  readonly pendingApprovals = signal<LeaveRequest[]>([]);
  readonly notifications = signal<NotificationItem[]>([]);
  readonly showDepartmentForm = signal(false);
  readonly showDesignationForm = signal(false);
  readonly showLeaveTypeForm = signal(false);
  readonly showEmployeeForm = signal(false);
  readonly editingEmployee = signal<Employee | null>(null);
  search = '';
  readonly pageNumber = signal(1);
  readonly selectedYear = signal(new Date().getFullYear());
  readonly selectedMonth = signal(new Date().getMonth() + 1);
  readonly success = signal('');
  readonly error = signal('');
  readonly decisionComments: Record<string, string> = {};
  departmentForm = { name: '', code: '' };
  designationForm = { title: '', level: '', description: '' };
  leaveTypeForm = {
    code: '',
    name: '',
    annual_entitlement: 12,
    carry_forward_allowed: false,
    requires_document: false,
  };
  employeeForm = {
    first_name: '',
    last_name: '',
    work_email: '',
    department_id: '',
    designation_id: '',
    manager_id: '',
    employment_type: 'permanent',
    joining_date: '',
    phone: '',
    address: '',
  };
  leaveForm = { leave_type_id: '', start_date: '', end_date: '', reason: '' };

  constructor(
    private readonly route: ActivatedRoute,
    private readonly http: HttpClient,
    readonly auth: AuthService,
  ) {}

  ngOnInit(): void {
    const page = this.route.snapshot.data['page'] as string;
    this.page.set(page);
    if (page === 'organization') {
      this.loadOrganization();
    } else if (page === 'employees') {
      this.loadOrganization();
      this.loadEmployees();
    } else if (page === 'attendance') {
      this.loadAttendance();
    } else if (page === 'attendance-reports') {
      this.loadAttendanceReport();
    } else if (page === 'leave') {
      this.loadLeave();
    } else if (page === 'approvals') {
      this.loadApprovals();
    } else {
      this.loadNotifications();
    }
  }

  isManager(): boolean {
    return this.auth.hasAnyRole(['manager']);
  }

  canManageOrganization(): boolean {
    return this.auth.hasAnyRole(['super_admin', 'hr_admin']);
  }

  todayLabel(): string {
    return new Date().toLocaleDateString(undefined, {
      weekday: 'long',
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  }

  todayRecord(): AttendanceRecord | null {
    const now = new Date();
    const localDate = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    return this.attendanceSummary()?.records.find((record) => record.work_date === localDate) ?? null;
  }

  monthLabel(year: number, month: number): string {
    return new Date(year, month - 1, 1).toLocaleDateString(undefined, {
      month: 'long',
      year: 'numeric',
    });
  }

  formatTime(value: string): string {
    return new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }

  changePage(direction: number): void {
    this.pageNumber.update((page) => Math.max(1, page + direction));
    this.loadEmployees();
  }

  changeAttendanceMonth(direction: number): void {
    const selected = new Date(this.selectedYear(), this.selectedMonth() - 1 + direction, 1);
    this.selectedYear.set(selected.getFullYear());
    this.selectedMonth.set(selected.getMonth() + 1);
    if (this.page() === 'attendance-reports') {
      this.loadAttendanceReport();
    } else {
      this.loadAttendance();
    }
  }

  startCreateEmployee(): void {
    this.clearMessages();
    this.editingEmployee.set(null);
    this.employeeForm = {
      first_name: '', last_name: '', work_email: '', department_id: '',
      designation_id: '', manager_id: '', employment_type: 'permanent',
      joining_date: '', phone: '', address: '',
    };
    this.showEmployeeForm.set(true);
  }

  startEditEmployee(employee: Employee): void {
    this.clearMessages();
    this.editingEmployee.set(employee);
    this.employeeForm = {
      first_name: employee.first_name,
      last_name: employee.last_name,
      work_email: employee.work_email,
      department_id: this.departments().find((item) => item.name === employee.department)?.id ?? '',
      designation_id: this.designations().find((item) => item.title === employee.designation)?.id ?? '',
      manager_id: employee.manager_id ?? '',
      employment_type: employee.employment_type,
      joining_date: employee.joining_date,
      phone: employee.phone ?? '',
      address: employee.address ?? '',
    };
    this.showEmployeeForm.set(true);
  }

  closeEmployeeForm(): void {
    this.showEmployeeForm.set(false);
    this.editingEmployee.set(null);
  }

  saveEmployee(): void {
    this.clearMessages();
    const editing = this.editingEmployee();
    if (editing) {
      const payload = {
        first_name: this.employeeForm.first_name,
        last_name: this.employeeForm.last_name,
        department_id: this.employeeForm.department_id,
        designation_id: this.employeeForm.designation_id,
        manager_id: this.employeeForm.manager_id || null,
        phone: this.employeeForm.phone || null,
        address: this.employeeForm.address || null,
      };
      this.http.patch<Employee>(`/api/v1/employees/${editing.id}`, payload).subscribe({
        next: () => {
          this.success.set('Employee changes saved.');
          this.closeEmployeeForm();
          this.loadEmployees();
        },
        error: (error: unknown) => this.setError(error, 'Employee changes could not be saved.'),
      });
      return;
    }
    const payload = {
      ...this.employeeForm,
      company_id: this.companyId(),
      manager_id: this.employeeForm.manager_id || null,
    };
    this.http.post<Employee>('/api/v1/employees', payload).subscribe({
      next: () => {
        this.success.set('Employee added to the directory.');
        this.closeEmployeeForm();
        this.loadEmployees();
      },
      error: (error: unknown) => this.setError(error, 'Employee could not be created.'),
    });
  }

  deactivateEmployee(employee: Employee): void {
    if (!window.confirm(`Deactivate ${employee.first_name} ${employee.last_name}?`)) {
      return;
    }
    this.clearMessages();
    this.http.post<Employee>(`/api/v1/employees/${employee.id}/deactivate`, {}).subscribe({
      next: () => {
        this.success.set(`${employee.first_name} ${employee.last_name} was deactivated.`);
        this.loadEmployees();
      },
      error: (error: unknown) => this.setError(error, 'Employee could not be deactivated.'),
    });
  }

  createDepartment(): void {
    this.clearMessages();
    this.http.post<Department>('/api/v1/departments', this.departmentForm).subscribe({
      next: (department) => {
        this.departments.update((items) => [...items, department].sort((a, b) => a.name.localeCompare(b.name)));
        this.departmentForm = { name: '', code: '' };
        this.success.set('Department created.');
        this.showDepartmentForm.set(false);
      },
      error: (error: unknown) => this.setError(error, 'Department could not be created.'),
    });
  }

  createDesignation(): void {
    this.clearMessages();
    this.http.post<Designation>('/api/v1/designations', this.designationForm).subscribe({
      next: (designation) => {
        this.designations.update((items) => [...items, designation].sort((a, b) => a.title.localeCompare(b.title)));
        this.designationForm = { title: '', level: '', description: '' };
        this.success.set('Designation created.');
        this.showDesignationForm.set(false);
      },
      error: (error: unknown) => this.setError(error, 'Designation could not be created.'),
    });
  }

  createLeaveType(): void {
    this.clearMessages();
    this.http.post<LeaveType>('/api/v1/leave/types', this.leaveTypeForm).subscribe({
      next: (leaveType) => {
        this.leaveTypes.update((items) => [...items, leaveType].sort((a, b) => a.name.localeCompare(b.name)));
        this.leaveTypeForm = {
          code: '',
          name: '',
          annual_entitlement: 12,
          carry_forward_allowed: false,
          requires_document: false,
        };
        this.showLeaveTypeForm.set(false);
        this.success.set('Leave type created.');
      },
      error: (error: unknown) => this.setError(error, 'Leave type could not be created.'),
    });
  }

  attendanceAction(action: 'check-in' | 'check-out'): void {
    this.clearMessages();
    this.http.post<AttendanceRecord>(`/api/v1/attendance/${action}`, {}).subscribe({
      next: () => {
        this.success.set(action === 'check-in' ? 'You are checked in.' : 'You are checked out.');
        this.loadAttendance();
      },
      error: (error: unknown) => this.setError(error, 'Attendance could not be updated.'),
    });
  }

  correctAttendance(record: AttendanceReportRecord): void {
    const reason = window.prompt('Reason for correcting this attendance record:');
    if (!reason || reason.trim().length < 5) {
      this.error.set('Enter a correction reason of at least five characters.');
      return;
    }
    const status = window.prompt('Enter corrected status: present, absent, half_day, or leave', record.status);
    if (!status || !['present', 'absent', 'half_day', 'leave'].includes(status)) {
      this.error.set('Choose a valid attendance status.');
      return;
    }
    const minutes = status === 'absent' || status === 'leave'
      ? 0
      : Number(window.prompt('Enter corrected total work minutes:', String(record.total_minutes)));
    if (!Number.isInteger(minutes) || minutes < 0 || minutes > 1440 || (status === 'present' && minutes === 0)) {
      this.error.set('Enter valid work minutes for the selected attendance status.');
      return;
    }
    this.clearMessages();
    this.http.post(`/api/v1/attendance/${record.id}/correction`, { status, total_minutes: minutes, reason }).subscribe({
      next: () => {
        this.success.set('Attendance corrected.');
        this.loadAttendanceReport();
      },
      error: (error: unknown) => this.setError(error, 'Attendance could not be corrected.'),
    });
  }

  submitLeave(): void {
    this.clearMessages();
    this.http.post<LeaveRequest>('/api/v1/leave/requests', this.leaveForm).subscribe({
      next: () => {
        this.success.set('Leave request sent to your manager.');
        this.leaveForm = { leave_type_id: this.leaveTypes()[0]?.id ?? '', start_date: '', end_date: '', reason: '' };
        this.loadLeave();
      },
      error: (error: unknown) => this.setError(error, 'Leave request could not be submitted.'),
    });
  }

  cancelLeave(request: LeaveRequest): void {
    if (!window.confirm('Cancel this pending leave request?')) {
      return;
    }
    this.clearMessages();
    this.http.post(`/api/v1/leave/requests/${request.id}/cancel`, {}).subscribe({
      next: () => {
        this.success.set('Leave request cancelled.');
        this.loadLeave();
      },
      error: (error: unknown) => this.setError(error, 'Leave request could not be cancelled.'),
    });
  }

  decideLeave(request: LeaveRequest, decision: 'approved' | 'rejected'): void {
    const comments = this.decisionComments[request.id]?.trim() ?? '';
    if (decision === 'rejected' && comments.length < 5) {
      this.error.set('Add a rejection reason of at least five characters.');
      return;
    }
    this.clearMessages();
    this.http.post<LeaveRequest>(`/api/v1/leave/requests/${request.id}/${decision === 'approved' ? 'approve' : 'reject'}`, { comments: comments || null }).subscribe({
      next: () => {
        this.success.set(`Leave request ${decision}.`);
        delete this.decisionComments[request.id];
        this.loadApprovals();
      },
      error: (error: unknown) => this.setError(error, `Leave request could not be ${decision}.`),
    });
  }

  markRead(notification: NotificationItem): void {
    this.http.post<NotificationItem>(`/api/v1/notifications/${notification.id}/read`, {}).subscribe({
      next: (updated) => this.notifications.update((items) => items.map((item) => item.id === updated.id ? updated : item)),
      error: (error: unknown) => this.setError(error, 'Notification could not be marked as read.'),
    });
  }

  private loadOrganization(): void {
    this.http.get<{ id: string; name: string; legal_name: string; address: string }>('/api/v1/companies/current').subscribe({
      next: (company) => {
        this.companyId.set(company.id);
        this.company.set(company);
      },
      error: (error: unknown) => this.setError(error, 'Company details could not be loaded.'),
    });
    this.http.get<Department[]>('/api/v1/departments').subscribe({
      next: (departments) => this.departments.set(departments),
      error: (error: unknown) => this.setError(error, 'Departments could not be loaded.'),
    });
    this.http.get<Designation[]>('/api/v1/designations').subscribe({
      next: (designations) => this.designations.set(designations),
      error: (error: unknown) => this.setError(error, 'Designations could not be loaded.'),
    });
    if (this.page() === 'employees') {
      this.http.get<Employee[]>('/api/v1/employees?page_size=100').subscribe({
        next: (employees) => this.managers.set(employees.filter((employee) => employee.designation.toLowerCase().includes('manager'))),
        error: (error: unknown) => this.setError(error, 'Manager options could not be loaded.'),
      });
    }
  }

  loadEmployees(): void {
    let params = new HttpParams().set('page', this.pageNumber()).set('page_size', 50);
    if (this.search.trim()) {
      params = params.set('search', this.search.trim());
    }
    this.http.get<Employee[]>('/api/v1/employees', { params }).subscribe({
      next: (employees) => this.employees.set(employees),
      error: (error: unknown) => this.setError(error, 'Employee records could not be loaded.'),
    });
  }

  private loadAttendance(): void {
    const params = new HttpParams().set('year', this.selectedYear()).set('month', this.selectedMonth());
    if (this.isManager()) {
      this.http.get<TeamAttendanceRecord[]>('/api/v1/attendance/team', { params }).subscribe({
        next: (records) => this.teamAttendance.set(records),
        error: (error: unknown) => this.setError(error, 'Team attendance could not be loaded.'),
      });
    } else {
      this.http.get<AttendanceMonth>('/api/v1/attendance/me', { params }).subscribe({
        next: (summary) => this.attendanceSummary.set(summary),
        error: (error: unknown) => this.setError(error, 'Your attendance could not be loaded.'),
      });
    }
  }

  private loadAttendanceReport(): void {
    const params = new HttpParams().set('year', this.selectedYear()).set('month', this.selectedMonth());
    this.http.get<AttendanceReportRecord[]>('/api/v1/attendance/reports', { params }).subscribe({
      next: (report) => this.attendanceReport.set(report),
      error: (error: unknown) => this.setError(error, 'Attendance reports could not be loaded.'),
    });
  }

  private loadLeave(): void {
    this.http.get<LeaveType[]>('/api/v1/leave/types').subscribe({
      next: (types) => {
        this.leaveTypes.set(types);
        if (!this.leaveForm.leave_type_id && types.length) {
          this.leaveForm.leave_type_id = types[0].id;
        }
      },
      error: (error: unknown) => this.setError(error, 'Leave types could not be loaded.'),
    });
    this.http.get<LeaveBalance[]>('/api/v1/leave/balance/me').subscribe({
      next: (balances) => this.leaveBalances.set(balances),
      error: (error: unknown) => this.setError(error, 'Leave balances could not be loaded.'),
    });
    this.http.get<LeaveRequest[]>('/api/v1/leave/requests/me').subscribe({
      next: (requests) => this.leaveRequests.set(requests),
      error: (error: unknown) => this.setError(error, 'Leave requests could not be loaded.'),
    });
  }

  private loadApprovals(): void {
    this.http.get<LeaveRequest[]>('/api/v1/leave/approvals/pending').subscribe({
      next: (requests) => this.pendingApprovals.set(requests),
      error: (error: unknown) => this.setError(error, 'Pending approvals could not be loaded.'),
    });
  }

  private loadNotifications(): void {
    this.http.get<NotificationItem[]>('/api/v1/notifications').subscribe({
      next: (notifications) => this.notifications.set(notifications),
      error: (error: unknown) => this.setError(error, 'Notifications could not be loaded.'),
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
