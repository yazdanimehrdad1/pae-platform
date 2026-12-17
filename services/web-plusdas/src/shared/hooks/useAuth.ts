import { createContext, useContext } from 'react';
import type { MeResponse } from '@/api/types/me';

// The auth context and its types live apart from contexts/auth.tsx so that file exports only
// AuthProvider (React Fast Refresh).

export type UserRole = MeResponse['role'];

export interface User {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  /** Works on every site (super admins always do); otherwise only `siteIds`. */
  allSites: boolean;
  siteIds: number[];
  mfaEnabled: boolean;
  /** An admin or super admin without two-factor sign-in yet: the app shows only its setup. */
  mfaSetupRequired: boolean;
}

export interface AuthContextType {
  user: User | null;
  /** Rejects with the API error: 401 "wrong email or password", or 401 with code
   * `mfa_required` when the account needs the authenticator app's `code` too. */
  login: (email: string, password: string, code?: string) => Promise<User>;
  logout: () => Promise<void>;
  /** Takes a fresh /me answer (after setting up two-factor sign-in, for example). */
  setMe: (me: MeResponse) => void;
  isLoading: boolean;
}

export const AuthContext = createContext<AuthContextType | null>(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

/** Configures sites (devices, points, cloud links, edge boxes, AI profiles): admins on their
 * sites, super admins everywhere. */
export const isAdminRole = (role: UserRole | undefined): boolean => role === 'site_admin' || role === 'super_admin';
