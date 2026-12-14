import {
  ApplicationConfig,
  inject,
  provideAppInitializer,
  provideBrowserGlobalErrorListeners,
  provideZoneChangeDetection,
} from '@angular/core';
import { provideIcons } from '@ng-icons/core';
import {
  lucideBadgeInfo,
  lucideBot,
  lucideBriefcaseBusiness,
  lucideBell,
  lucideBuilding2,
  lucideCalendarDays,
  lucideCircleUserRound,
  lucideClipboardList,
  lucideDownload,
  lucideFileCheck2,
  lucideFileText,
  lucideLayoutDashboard,
  lucideListChecks,
  lucideLockKeyhole,
  lucideLogOut,
  lucideMapPin,
  lucideReceipt,
  lucideSearch,
  lucideShieldCheck,
  lucideUserRound,
  lucideUserRoundPlus,
  lucideUsers,
  lucideUsersRound,
  lucideWallet,
} from '@ng-icons/lucide';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { provideRouter } from '@angular/router';

import { AuthService } from './auth.service';
import { authInterceptor } from './auth.interceptor';
import { routes } from './app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideZoneChangeDetection({ eventCoalescing: true }),
    provideHttpClient(withInterceptors([authInterceptor])),
    provideRouter(routes),
    provideIcons({
      lucideBadgeInfo,
      lucideBell,
      lucideBot,
      lucideBriefcaseBusiness,
      lucideBuilding2,
      lucideCalendarDays,
      lucideCircleUserRound,
      lucideClipboardList,
      lucideDownload,
      lucideFileCheck2,
      lucideFileText,
      lucideLayoutDashboard,
      lucideListChecks,
      lucideLockKeyhole,
      lucideLogOut,
      lucideMapPin,
      lucideReceipt,
      lucideSearch,
      lucideShieldCheck,
      lucideUserRound,
      lucideUserRoundPlus,
      lucideUsers,
      lucideUsersRound,
      lucideWallet,
    }),
    provideAppInitializer(() => inject(AuthService).initialize()),
  ],
};
