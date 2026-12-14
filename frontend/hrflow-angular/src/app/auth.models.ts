export interface AuthUser {
  id: string;
  email: string;
  roles: string[];
  employee_id: string | null;
  first_name: string | null;
  last_name: string | null;
}

export interface LoginResponse {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
  user: AuthUser;
}

export interface Company {
  id: string;
  name: string;
  legal_name: string;
  address: string;
  timezone: string;
  currency: string;
}

export interface Department {
  id: string;
  name: string;
  code: string;
}

export interface Designation {
  id: string;
  title: string;
  level: string;
  description: string | null;
}

export interface Employee {
  id: string;
  employee_code: string;
  first_name: string;
  last_name: string;
  work_email: string;
  department: string;
  designation: string;
  manager_id: string | null;
  employment_type: string;
  employment_status: string;
  joining_date: string;
  personal_email?: string | null;
  phone?: string | null;
  address?: string | null;
  exit_date?: string | null;
}

export interface AttendanceRecord {
  id: string;
  work_date: string;
  check_in_at: string | null;
  check_out_at: string | null;
  total_minutes: number;
  status: string;
}

export interface AttendanceMonth {
  year: number;
  month: number;
  total_minutes: number;
  present_days: number;
  records: AttendanceRecord[];
}

export interface TeamAttendanceRecord extends AttendanceRecord {
  employee_id: string;
  employee_code: string;
  employee_name: string;
}

export interface AttendanceReportRecord extends AttendanceRecord {
  employee_id: string;
  employee_code: string;
  employee_name: string;
}

export interface LeaveType {
  id: string;
  code: string;
  name: string;
  annual_entitlement: number;
  carry_forward_allowed: boolean;
  requires_document: boolean;
}

export interface LeaveBalance {
  leave_type_id: string;
  code: string;
  name: string;
  period_year: number;
  opening_balance: number;
  accrued: number;
  used: number;
  pending: number;
  available: number;
}

export interface LeaveRequest {
  id: string;
  employee_id: string;
  employee_name: string;
  leave_type_id: string;
  leave_type: string;
  start_date: string;
  end_date: string;
  total_days: number;
  reason: string;
  status: string;
  submitted_at: string;
  manager_comments: string | null;
}

export interface NotificationItem {
  id: string;
  type: string;
  title: string;
  body: string;
  read_at: string | null;
  created_at: string;
}

export interface SalaryStructure {
  id: string;
  employee_id: string;
  employee_name?: string | null;
  effective_from: string;
  basic: number | string;
  hra: number | string;
  allowance: number | string;
  deduction: number | string;
}

export interface Payslip {
  id: string;
  employee_id: string;
  employee_name: string;
  year: number;
  month: number;
  basic: number | string;
  hra: number | string;
  allowance: number | string;
  deduction: number | string;
  gross: number | string;
  net: number | string;
}

export interface PayrollPeriod {
  id: string;
  year: number;
  month: number;
  status: 'draft' | 'approved' | string;
  payslips: Payslip[];
}

export interface DocumentTemplate {
  id: string;
  name: string;
  kind: 'offer' | 'experience' | 'salary_certificate' | string;
  body: string;
}

export interface EmployeeDocument {
  id: string;
  employee_id: string;
  employee_name?: string | null;
  title: string;
  status: 'draft' | 'approved' | 'issued' | string;
  created_at: string;
  issued_at: string | null;
}

export interface ChecklistItem {
  id: string;
  title: string;
  status: 'pending' | 'completed' | string;
  completed_at: string | null;
}

export interface EmployeeChecklist {
  id: string;
  employee_id: string;
  employee_name: string;
  process_type: 'onboarding' | 'offboarding' | string;
  status: 'in_progress' | 'completed' | string;
  started_at: string;
  completed_at: string | null;
  items: ChecklistItem[];
}

export interface AccessRequest {
  id: string;
  employee_id: string;
  employee_name: string;
  action: 'provision' | 'revoke' | string;
  systems: string[];
  status: 'pending' | 'approved' | 'executed' | string;
  created_at: string;
  executed_at: string | null;
  adapter_result?: Record<string, unknown> | null;
}

export interface AutomationRule {
  id: string;
  code: string;
  name: string;
  trigger_type: string;
  configuration: Record<string, unknown>;
  is_enabled: boolean;
}

export interface AutomationRun {
  id: string;
  rule_id: string;
  rule_name: string;
  trigger_type: string;
  event_id: string | null;
  status: 'running' | 'completed' | 'failed' | string;
  attempt_count: number;
  started_at: string;
  completed_at: string | null;
  summary?: string | null;
  error_message?: string | null;
}

export interface MockEmail {
  id: string;
  recipient_email: string;
  subject: string;
  body: string;
  status: string;
  created_at: string;
}

