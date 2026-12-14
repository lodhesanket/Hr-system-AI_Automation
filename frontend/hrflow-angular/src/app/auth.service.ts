import { HttpClient } from '@angular/common/http';
import { Injectable, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { AuthUser, LoginResponse } from './auth.models';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly apiUrl = '/api/v1';
  private initialization?: Promise<void>;
  readonly user = signal<AuthUser | null>(null);
  readonly accessToken = signal<string | null>(null);

  constructor(private readonly http: HttpClient) {}

  initialize(): Promise<void> {
    if (!this.initialization) {
      this.initialization = firstValueFrom(
        this.http.post<LoginResponse>(`${this.apiUrl}/auth/refresh`, {}, { withCredentials: true }),
      )
        .then((response) => this.acceptSession(response))
        .catch(() => this.clearSession());
    }
    return this.initialization;
  }

  async login(email: string, password: string): Promise<void> {
    const response = await firstValueFrom(
      this.http.post<LoginResponse>(
        `${this.apiUrl}/auth/login`,
        { email, password },
        { withCredentials: true },
      ),
    );
    this.acceptSession(response);
  }

  async logout(): Promise<void> {
    try {
      await firstValueFrom(
        this.http.post<void>(`${this.apiUrl}/auth/logout`, {}, { withCredentials: true }),
      );
    } finally {
      this.clearSession();
    }
  }

  hasAnyRole(roles: string[]): boolean {
    const currentRoles = this.user()?.roles ?? [];
    return roles.some((role) => currentRoles.includes(role));
  }

  private acceptSession(response: LoginResponse): void {
    this.accessToken.set(response.access_token);
    this.user.set(response.user);
  }

  private clearSession(): void {
    this.accessToken.set(null);
    this.user.set(null);
  }
}

