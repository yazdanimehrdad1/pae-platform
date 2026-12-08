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
}

export interface AuthContextType {
  user: User | null;
  /** Rejects with the API error (e.g. 401 "wrong email or password"). */
  login: (email: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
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
