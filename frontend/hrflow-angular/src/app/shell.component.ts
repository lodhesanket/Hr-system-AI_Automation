import { Component, computed, signal } from '@angular/core';
import { NgIcon } from '@ng-icons/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from './auth.service';

interface NavigationItem {
  label: string;
  route: string;
  icon: string;
  roles: string[];
}

@Component({
  selector: 'app-shell',
  standalone: true,
  imports: [NgIcon, RouterLink, RouterLinkActive, RouterOutlet],
  template: `
    <div class="app-shell">
      <aside class="sidebar">
        <a class="brand" routerLink="/dashboard" aria-label="HRFlow home">
          <span class="brand-icon"><ng-icon name="lucideBriefcaseBusiness" size="19px" aria-hidden="true" /></span><span>HRFlow</span>
        </a>
        <div class="workspace-label">WORKSPACE</div>
        <nav aria-label="Main navigation">
          @for (item of navigation(); track item.route) {
            <a [routerLink]="item.route" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }">
              <ng-icon class="nav-icon" [name]="item.icon" size="17px" aria-hidden="true" />{{ item.label }}
            </a>
          }
        </nav>
        <div class="sidebar-bottom">
          <span class="demo-badge">DEMO ENVIRONMENT</span>
          <p>All company and employee records are synthetic.</p>
        </div>
      </aside>
      <section class="main-column">
        <header class="topbar">
          <div class="breadcrumb">HRFlow <span>/</span> {{ activeLabel() }}</div>
          <div class="user-menu">
            <span class="avatar">{{ initials() }}</span>
            <span class="user-meta">
              <strong>{{ displayName() }}</strong>
              <small>{{ roleLabel() }}</small>
            </span>
            <button type="button" class="logout" (click)="logout()">
              <ng-icon name="lucideLogOut" size="15px" aria-hidden="true" />Sign out
            </button>
          </div>
        </header>
        <main class="content">
          <router-outlet />
        </main>
      </section>
    </div>
  `,
  styles: `
    :host { display: block; min-height: 100vh; color: #1d2c40; }
    .app-shell { display: flex; min-height: 100vh; background: #f6f8fb; }
    .sidebar { position: fixed; inset: 0 auto 0 0; display: flex; flex-direction: column; width: 248px; padding: 25px 16px 18px; border-right: 1px solid #e7ebf1; background: #fff; }
    .brand { display: flex; align-items: center; gap: 11px; padding: 0 9px 31px; color: #1b2c43; font-size: 19px; font-weight: 750; text-decoration: none; letter-spacing: -.03em; }
    .brand-icon { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 10px; color: white; background: #2457a7; }
    .workspace-label { padding: 0 12px 10px; color: #929eae; font-size: 10px; font-weight: 750; letter-spacing: .12em; }
    nav { display: grid; gap: 4px; }
    nav a { display: flex; align-items: center; gap: 11px; padding: 10px 12px; border-radius: 8px; color: #5d6c80; font-size: 13px; font-weight: 550; text-decoration: none; }
    nav a:hover { background: #f5f7fa; color: #2457a7; }
    nav a.active { color: #2457a7; background: #edf3fc; font-weight: 700; }
    .nav-icon { display: inline-flex; flex: 0 0 17px; align-items: center; justify-content: center; }
    .sidebar-bottom { margin-top: auto; padding: 14px 11px 0; border-top: 1px solid #edf0f4; }
    .demo-badge { color: #8a6421; font-size: 9px; font-weight: 750; letter-spacing: .1em; }
    .sidebar-bottom p { margin: 7px 0 0; color: #8491a1; font-size: 11px; line-height: 1.5; }
    .main-column { width: calc(100% - 248px); min-height: 100vh; margin-left: 248px; }
    .topbar { position: sticky; top: 0; z-index: 1; display: flex; height: 68px; align-items: center; justify-content: space-between; padding: 0 34px; border-bottom: 1px solid #e9edf2; background: #fff; }
    .breadcrumb { color: #68778a; font-size: 12px; }.breadcrumb span { padding: 0 8px; color: #b1bac6; }
    .user-menu { display: flex; align-items: center; gap: 10px; }
    .avatar { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 50%; color: #2457a7; background: #eaf1fb; font-size: 12px; font-weight: 750; }
    .user-meta { display: grid; gap: 2px; }.user-meta strong { color: #26374c; font-size: 12px; }.user-meta small { color: #7d8999; font-size: 10px; }
    .logout { display: inline-flex; align-items: center; gap: 7px; margin-left: 11px; padding: 7px 10px; border: 1px solid #e0e6ee; border-radius: 7px; color: #536276; background: #fff; font: inherit; font-size: 11px; cursor: pointer; }
    .content { max-width: 1440px; margin: auto; padding: 34px; }
    @media (max-width: 760px) {
      .sidebar { width: 68px; padding: 18px 8px; }.brand { justify-content: center; padding: 0 0 26px; }.brand > span:last-child, .workspace-label, nav a:not(.active), nav a { font-size: 0; }
      nav a { justify-content: center; height: 40px; padding: 0; }.nav-icon { flex-basis: 18px; }.sidebar-bottom { display: none; }
      .main-column { width: calc(100% - 68px); margin-left: 68px; }.topbar { height: 60px; padding: 0 14px; }.user-meta { display: none; }.content { padding: 22px 16px; }
    }
  `,
})
export class ShellComponent {
  private readonly activePath = signal(location.pathname);
  readonly navigation = computed(() => {
    const roles = this.auth.user()?.roles ?? [];
    const entries: NavigationItem[] = [
      { label: 'Dashboard', route: '/dashboard', icon: 'lucideLayoutDashboard', roles: [] },
      { label: 'Organization', route: '/organization', icon: 'lucideBuilding2', roles: ['super_admin', 'hr_admin', 'manager', 'employee'] },
      { label: 'Employee directory', route: '/employees', icon: 'lucideUsers', roles: ['super_admin', 'hr_admin'] },
      { label: 'Attendance', route: '/attendance', icon: 'lucideCalendarDays', roles: ['hr_admin', 'manager', 'employee'] },
      { label: 'Attendance reports', route: '/attendance-reports', icon: 'lucideClipboardList', roles: ['super_admin', 'hr_admin'] },
      { label: 'Leave', route: '/leave', icon: 'lucideCalendarDays', roles: ['hr_admin', 'manager', 'employee'] },
      { label: 'Leave approvals', route: '/approvals', icon: 'lucideShieldCheck', roles: ['manager'] },
      { label: 'Payroll', route: '/payroll', icon: 'lucideWallet', roles: ['super_admin', 'hr_admin'] },
      { label: 'Documents', route: '/documents', icon: 'lucideFileText', roles: ['super_admin', 'hr_admin'] },
      { label: 'Payslips', route: '/payslips', icon: 'lucideReceipt', roles: ['hr_admin', 'manager', 'employee'] },
      { label: 'My documents', route: '/my-documents', icon: 'lucideFileCheck2', roles: ['hr_admin', 'manager', 'employee'] },
      { label: 'Lifecycle', route: '/lifecycle', icon: 'lucideListChecks', roles: ['super_admin', 'hr_admin'] },
      { label: 'Automation', route: '/automation', icon: 'lucideBot', roles: ['super_admin', 'hr_admin'] },
      { label: 'My profile', route: '/profile', icon: 'lucideUserRound', roles: ['employee', 'manager', 'hr_admin', 'super_admin'] },
      { label: 'Notifications', route: '/notifications', icon: 'lucideBell', roles: ['super_admin', 'hr_admin', 'manager', 'employee'] },
      { label: 'Audit log', route: '/audit', icon: 'lucideClipboardList', roles: ['super_admin', 'hr_admin'] },
    ];
    return entries.filter((entry) => entry.roles.length === 0 || entry.roles.some((role) => roles.includes(role)));
  });
  readonly displayName = computed(() => {
    const user = this.auth.user();
    return user?.first_name ? `${user.first_name} ${user.last_name ?? ''}`.trim() : user?.email ?? 'User';
  });
  readonly initials = computed(() => this.displayName().slice(0, 1).toUpperCase());
  readonly roleLabel = computed(() => (this.auth.user()?.roles[0] ?? 'user').replaceAll('_', ' '));
  readonly activeLabel = computed(
    () => this.navigation().find((item) => item.route === this.activePath())?.label ?? 'Dashboard',
  );

  constructor(
    readonly auth: AuthService,
    private readonly router: Router,
  ) {
    this.router.events.subscribe(() => this.activePath.set(location.pathname));
  }

  async logout(): Promise<void> {
    await this.auth.logout();
    await this.router.navigate(['/login']);
  }
}

