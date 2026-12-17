// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { authApi, securityApi } from '@/api';
import type { MeResponse } from '@/api/types/me';
import { AuthProvider } from '@/shared/contexts/auth';
import { useAuth } from '@/shared/hooks/useAuth';
import MfaSetupRequiredPage from '@/features/settings/MfaSetupRequiredPage';

const NEW_ADMIN: MeResponse = {
  id: 4, email: 'sam@example.com', display_name: 'Sam', role: 'site_admin',
  all_sites: false, site_ids: [1], mfa_enabled: false, mfa_setup_required: true,
};

afterEach(() => vi.restoreAllMocks());

// What DashboardLayout does: the setup page instead of the app while the account needs it.
function Gate() {
  const { user } = useAuth();
  if (!user) return null;
  return user.mfaSetupRequired ? <MfaSetupRequiredPage /> : <p>the app</p>;
}

function renderApp() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <Gate />
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe('an admin without two-factor sign-in', () => {
  it('sees only its setup until confirmed, then the app', async () => {
    vi.spyOn(authApi, 'me').mockResolvedValue(NEW_ADMIN);
    vi.spyOn(securityApi, 'startMfaSetup').mockResolvedValue({ secret: 'JBSWY3DPEHPK3PXP', uri: 'otpauth://totp/x' });
    const confirm = vi.spyOn(securityApi, 'confirmMfa')
      .mockResolvedValue({ ...NEW_ADMIN, mfa_enabled: true, mfa_setup_required: false });
    renderApp();
    expect(await screen.findByText('Set up two-factor sign-in', { selector: 'h1' })).toBeTruthy();
    expect(screen.queryByText('the app')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Set up two-factor sign-in' }));
    expect(await screen.findByText('JBSWY3DPEHPK3PXP')).toBeTruthy();
    // The QR code (the same otpauth:// link) to scan, next to the key to type.
    expect(screen.getByTitle('Two-factor setup QR code')).toBeTruthy();
    fireEvent.change(screen.getByLabelText('Code from the app'), { target: { value: '123456' } });
    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }));
    await waitFor(() => expect(confirm).toHaveBeenCalledWith('123456'));
    expect(await screen.findByText('the app')).toBeTruthy();
  });
});
