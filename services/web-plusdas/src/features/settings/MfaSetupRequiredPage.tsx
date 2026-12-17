import { LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/shared/hooks/useAuth";
import { TwoFactorCard } from "./components/TwoFactorCard";

// Shown instead of the app to an admin or super admin who hasn't set up two-factor sign-in yet:
// every API refuses them (403 mfa_setup_required) until they do. Once confirmed, the auth context
// takes the new /me and the app opens.
export default function MfaSetupRequiredPage() {
  const { user, logout } = useAuth();
  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <div className="w-full max-w-lg space-y-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Set up two-factor sign-in</h1>
          <p className="text-muted-foreground mt-1">
            {user?.email}: your role configures sites, so every login also asks for a code from an
            authenticator app on your phone. Set it up once to continue.
          </p>
        </div>
        <TwoFactorCard />
        <Button variant="ghost" onClick={() => void logout()}><LogOut className="w-4 h-4 mr-2" />Log out</Button>
      </div>
    </div>
  );
}
