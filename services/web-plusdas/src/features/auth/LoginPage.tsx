import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "@/shared/hooks/useAuth";
import { errorCode, getErrorMessage, isUnauthorized } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Loader2, BarChart3 } from "lucide-react";

// Accounts are created by a super admin (no self-signup); the role comes with the account. An
// account with two-factor sign-in gets a second step: the code from its authenticator app.
export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [needsCode, setNeedsCode] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { user, login, isLoading } = useAuth();
  const navigate = useNavigate();
  // Where the user was going when they were sent here (DashboardLayout passes it).
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/sites";

  if (!isLoading && user) return <Navigate to={from} replace />;

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await login(email.trim(), password, needsCode ? code.trim() : undefined);
      navigate(from, { replace: true });
    } catch (loginError) {
      if (errorCode(loginError) === "mfa_required") {
        setNeedsCode(true);
      } else if (needsCode && isUnauthorized(loginError)) {
        setCode("");
        setError("Wrong or expired code. Enter the current code from your app.");
      } else {
        setPassword("");
        setNeedsCode(false);
        setCode("");
        setError(isUnauthorized(loginError)
          ? "Wrong email or password."
          : `Could not sign in: ${getErrorMessage(loginError)}`);
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-background via-muted/30 to-background p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="mx-auto w-16 h-16 bg-gradient-primary rounded-2xl flex items-center justify-center mb-4 shadow-industrial">
            <BarChart3 className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-foreground">PlusDAS</h1>
          <p className="text-muted-foreground mt-2">
            Advanced data historian and monitoring platform
          </p>
        </div>

        <Card className="card-industrial">
          <CardHeader className="text-center">
            <CardTitle className="text-2xl">Sign In</CardTitle>
            <CardDescription>Use the account your administrator gave you</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  autoComplete="username"
                  autoCapitalize="none"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="password">Password</Label>
                <Input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                />
              </div>

              {needsCode && (
                <div className="space-y-2">
                  <Label htmlFor="code">Authentication code</Label>
                  <Input
                    id="code"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    pattern="[0-9 ]{6,7}"
                    maxLength={7}
                    autoFocus
                    value={code}
                    onChange={(event) => setCode(event.target.value)}
                    required
                  />
                  <p className="text-xs text-muted-foreground">The 6-digit code from your authenticator app.</p>
                </div>
              )}

              {error && <p role="alert" className="text-sm text-destructive">{error}</p>}

              <Button type="submit" className="w-full btn-industrial" disabled={isSubmitting}>
                {isSubmitting ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Signing In...
                  </>
                ) : (
                  'Sign In'
                )}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
