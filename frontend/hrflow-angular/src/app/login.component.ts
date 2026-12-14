import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { NgIcon } from '@ng-icons/core';
import { Router } from '@angular/router';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [FormsModule, NgIcon],
  template: `
    <main class="login-page">
      <section class="login-card" aria-labelledby="login-title">
        <div class="brand-mark" aria-hidden="true"><ng-icon name="lucideBriefcaseBusiness" size="22px" /></div>
        <p class="eyebrow">CODERIZE TECHNOLOGIES</p>
        <h1 id="login-title">Welcome to HRFlow</h1>
        <p class="description">Sign in to your people workspace.</p>
        <form (ngSubmit)="submit()" #loginForm="ngForm">
          <label for="email"><ng-icon name="lucideUserRound" size="15px" aria-hidden="true" />Work email</label>
          <input
            id="email"
            name="email"
            type="email"
            autocomplete="username"
            [(ngModel)]="email"
            required
            email
          />
          <label for="password"><ng-icon name="lucideLockKeyhole" size="15px" aria-hidden="true" />Password</label>
          <input
            id="password"
            name="password"
            type="password"
            autocomplete="current-password"
            [(ngModel)]="password"
            required
          />
          @if (error()) {
            <p class="form-error" role="alert">{{ error() }}</p>
          }
          <button type="submit" [disabled]="loginForm.invalid || busy()">
            {{ busy() ? 'Signing in…' : 'Sign in' }}
          </button>
        </form>
        <p class="demo-note">Demo environment · synthetic employee data only</p>
      </section>
    </main>
  `,
  styles: `
    .login-page { min-height: 100vh; display: grid; place-items: center; padding: 24px; background: #f3f6fa; }
    .login-card { width: min(100%, 420px); padding: 40px; border: 1px solid #e5eaf1; border-radius: 16px; background: #fff; box-shadow: 0 18px 50px #19314d12; }
    .brand-mark { display: grid; place-items: center; width: 42px; height: 42px; border-radius: 12px; color: #fff; background: #2457a7; }
    .eyebrow { margin: 24px 0 8px; color: #61728a; font-size: 11px; font-weight: 700; letter-spacing: .12em; }
    h1 { margin: 0; color: #182b44; font-size: 28px; letter-spacing: -.03em; }
    .description { margin: 8px 0 28px; color: #6a788b; }
    form { display: grid; gap: 10px; }
    label { display: flex; align-items: center; gap: 7px; margin-top: 6px; color: #34445a; font-size: 13px; font-weight: 650; }
    input { width: 100%; padding: 12px 13px; border: 1px solid #d5deea; border-radius: 8px; color: #182b44; background: #fff; font: inherit; }
    input:focus { outline: 3px solid #2457a71f; border-color: #2457a7; }
    button { margin-top: 12px; padding: 12px; border: 0; border-radius: 8px; color: #fff; background: #2457a7; font: inherit; font-weight: 650; cursor: pointer; }
    button:disabled { opacity: .55; cursor: wait; }
    .form-error { margin: 4px 0 0; color: #b42318; font-size: 13px; }
    .demo-note { margin: 24px 0 0; color: #8290a2; font-size: 12px; text-align: center; }
    @media (max-width: 480px) { .login-card { padding: 28px 22px; } }
  `,
})
export class LoginComponent {
  email = '';
  password = '';
  readonly busy = signal(false);
  readonly error = signal('');

  constructor(
    private readonly auth: AuthService,
    private readonly router: Router,
  ) {}

  async submit(): Promise<void> {
    this.error.set('');
    this.busy.set(true);
    try {
      await this.auth.login(this.email, this.password);
      await this.router.navigate(['/dashboard']);
    } catch {
      this.error.set('We could not sign you in. Check your email and password, then try again.');
    } finally {
      this.busy.set(false);
    }
  }
}

