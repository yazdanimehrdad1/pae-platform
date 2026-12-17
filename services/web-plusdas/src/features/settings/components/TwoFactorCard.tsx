import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { ShieldCheck } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { securityApi } from "@/api";
import { getErrorMessage } from "@/api/client";
import type { TotpSetup } from "@/api/types/me";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/shared/hooks/useAuth";
import { toast } from "@/shared/hooks/useToast";

// Two-factor sign-in with an authenticator app (TOTP: Google or Microsoft Authenticator,
// 1Password, ...). Required for site admins and super admins (the app shows only this card until it
// is set up), optional for engineers, who may also turn it off again.
export function TwoFactorCard() {
  const { user, setMe } = useAuth();
  const [setup, setSetup] = useState<TotpSetup | null>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);

  const start = useMutation({
    mutationFn: securityApi.startMfaSetup,
    onSuccess: started => { setSetup(started); setError(null); },
    onError: startError => setError(getErrorMessage(startError)),
  });
  const confirm = useMutation({
    mutationFn: () => securityApi.confirmMfa(code.trim()),
    onSuccess: me => {
      setSetup(null);
      setCode("");
      setMe(me);
      toast({ title: "Two-factor sign-in is on", description: "Every login now asks for a code from your app." });
    },
    onError: confirmError => { setCode(""); setError(getErrorMessage(confirmError)); },
  });
  const disable = useMutation({
    mutationFn: () => securityApi.disableMfa(code.trim()),
    onSuccess: () => {
      setCode("");
      if (user) setMe({ id: Number(user.id), email: user.email, display_name: user.name, role: user.role,
        all_sites: user.allSites, site_ids: user.siteIds, mfa_enabled: false, mfa_setup_required: false });
      toast({ title: "Two-factor sign-in is off" });
    },
    onError: disableError => { setCode(""); setError(getErrorMessage(disableError)); },
  });

  if (!user) return null;
  const required = user.role !== "engineer";

  const codeField = (
    <div className="space-y-1">
      <Label htmlFor="totp-code">Code from the app</Label>
      <Input id="totp-code" inputMode="numeric" autoComplete="one-time-code" maxLength={7}
        value={code} onChange={event => setCode(event.target.value)} />
    </div>
  );

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-gradient-primary rounded-lg flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-white" />
          </div>
          <div>
            <CardTitle>Two-factor sign-in</CardTitle>
            <CardDescription>
              {user.mfaEnabled
                ? "On: every login asks for a code from your authenticator app."
                : required
                  ? "Your role requires it: set it up to continue."
                  : "Optional: a code from an authenticator app at every login."}
            </CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4 sm:max-w-md">
        {!user.mfaEnabled && !setup && (
          <Button onClick={() => start.mutate()} disabled={start.isPending}>Set up two-factor sign-in</Button>
        )}

        {!user.mfaEnabled && setup && (
          <form className="space-y-4" onSubmit={event => { event.preventDefault(); setError(null); confirm.mutate(); }}>
            <ol className="list-decimal pl-5 space-y-2 text-sm text-muted-foreground">
              <li>
                In your authenticator app, add an account and scan this code:
                {/* White box with a margin: scanners need dark modules on a light background, in dark mode too. */}
                <QRCodeSVG value={setup.uri} size={176} marginSize={2} bgColor="#ffffff" fgColor="#000000"
                  title="Two-factor setup QR code" className="mt-2 rounded" />
              </li>
              <li>
                Can't scan it? Choose to enter a setup key instead, and type this key (time-based):
                <code className="block mt-1 break-all rounded bg-muted px-2 py-1 font-mono text-foreground select-all">{setup.secret}</code>
                On this phone, you can <a className="underline" href={setup.uri}>open it in the app</a> instead.
              </li>
              <li>Type the 6-digit code the app shows.</li>
            </ol>
            {codeField}
            <Button type="submit" disabled={confirm.isPending || code.trim().length < 6}>Confirm</Button>
          </form>
        )}

        {user.mfaEnabled && !required && (
          <form className="space-y-4" onSubmit={event => { event.preventDefault(); setError(null); disable.mutate(); }}>
            {codeField}
            <Button type="submit" variant="outline" disabled={disable.isPending || code.trim().length < 6}>
              Turn off
            </Button>
          </form>
        )}

        {user.mfaEnabled && required && (
          <p className="text-sm text-muted-foreground">Lost your phone? A super admin can reset it for you.</p>
        )}

        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
      </CardContent>
    </Card>
  );
}
