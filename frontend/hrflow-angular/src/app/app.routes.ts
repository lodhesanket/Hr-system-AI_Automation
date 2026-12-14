import { Routes } from '@angular/router';
import { authGuard, guestGuard, roleGuard } from './auth.guards';
import { AutomationComponent } from './automation.component';
import { CoreHrComponent } from './core-hr.component';
import { LoginComponent } from './login.component';
import { PayrollDocumentsComponent } from './payroll-documents.component';
import { ShellComponent } from './shell.component';
import { WorkspaceComponent } from './workspace.component';

export const routes: Routes = [
  { path: 'login', component: LoginComponent, canActivate: [guestGuard] },
  {
    path: '',
    component: ShellComponent,
    canActivate: [authGuard],
    children: [
      { path: 'dashboard', component: WorkspaceComponent, data: { page: 'dashboard' } },
      {
        path: 'organization',
        component: CoreHrComponent,
        canActivate: [roleGuard],
        data: { page: 'organization', roles: ['super_admin', 'hr_admin', 'manager', 'employee'] },
      },
      {
        path: 'employees',
        component: CoreHrComponent,
        canActivate: [roleGuard],
        data: { page: 'employees', roles: ['super_admin', 'hr_admin'] },
      },
      {
        path: 'team',
        pathMatch: 'full',
        redirectTo: '/attendance',
      },
      {
        path: 'attendance',
        component: CoreHrComponent,
        canActivate: [roleGuard],
        data: { page: 'attendance', roles: ['hr_admin', 'manager', 'employee'] },
      },
      {
        path: 'attendance-reports',
        component: CoreHrComponent,
        canActivate: [roleGuard],
        data: { page: 'attendance-reports', roles: ['super_admin', 'hr_admin'] },
      },
      {
        path: 'leave',
        component: CoreHrComponent,
        canActivate: [roleGuard],
        data: { page: 'leave', roles: ['hr_admin', 'manager', 'employee'] },
      },
      {
        path: 'approvals',
        component: CoreHrComponent,
        canActivate: [roleGuard],
        data: { page: 'approvals', roles: ['manager'] },
      },
      {
        path: 'payroll',
        component: PayrollDocumentsComponent,
        canActivate: [roleGuard],
        data: { page: 'payroll', roles: ['super_admin', 'hr_admin'] },
      },
      {
        path: 'documents',
        component: PayrollDocumentsComponent,
        canActivate: [roleGuard],
        data: { page: 'documents', roles: ['super_admin', 'hr_admin'] },
      },
      {
        path: 'payslips',
        component: PayrollDocumentsComponent,
        canActivate: [roleGuard],
        data: { page: 'payslips', roles: ['hr_admin', 'manager', 'employee'] },
      },
      {
        path: 'my-documents',
        component: PayrollDocumentsComponent,
        canActivate: [roleGuard],
        data: { page: 'my-documents', roles: ['hr_admin', 'manager', 'employee'] },
      },
      {
        path: 'automation',
        component: AutomationComponent,
        canActivate: [roleGuard],
        data: { page: 'automation', roles: ['super_admin', 'hr_admin'] },
      },
      {
        path: 'lifecycle',
        component: AutomationComponent,
        canActivate: [roleGuard],
        data: { page: 'lifecycle', roles: ['super_admin', 'hr_admin'] },
      },
      {
        path: 'notifications',
        component: CoreHrComponent,
        canActivate: [roleGuard],
        data: { page: 'notifications', roles: ['super_admin', 'hr_admin', 'manager', 'employee'] },
      },
      {
        path: 'profile',
        component: WorkspaceComponent,
        canActivate: [roleGuard],
        data: { page: 'profile', roles: ['employee', 'manager', 'hr_admin', 'super_admin'] },
      },
      {
        path: 'audit',
        component: WorkspaceComponent,
        canActivate: [roleGuard],
        data: { page: 'audit', roles: ['super_admin', 'hr_admin'] },
      },
      { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
    ],
  },
  { path: '**', redirectTo: 'dashboard' },
];
