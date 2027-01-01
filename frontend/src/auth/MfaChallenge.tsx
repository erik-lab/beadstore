import { useEffect, useRef, useState } from "react";
import { useAuth } from "./AuthContext";
import { firstVerifiedFactorId, verifyCode } from "../lib/mfa";

/** The step between signing in and seeing the app, for anyone with a factor.
 *
 *  Shown by ProtectedRoute rather than by the login page, because a session
 *  restored from storage on a later visit also sits at aal1 and needs the
 *  same step — putting it on the login form would skip it entirely for
 *  anyone who never signs in again.
 */
export function MfaChallenge({ onVerified }: { onVerified: () => void }) {
  const { signOut } = useAuth();
  const [code, setCode] = useState("");
  const [factorId, setFactorId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    firstVerifiedFactorId()
      .then(setFactorId)
      .catch(() => setError("Couldn't reach the sign-in service. Check your connection and reload."));
    input.current?.focus();
  }, []);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!factorId || busy) return;
    setBusy(true);
    setError(null);
    try {
      await verifyCode(factorId, code.trim());
      onVerified();
    } catch (err) {
      // Supabase's own wording here is usable, and it distinguishes a wrong
      // code from an expired challenge — both of which the person can act on.
      setError(err instanceof Error ? err.message : "That code wasn't accepted.");
      setCode("");
      input.current?.focus();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-screen">
      <form className="auth-card stack-sm" onSubmit={submit}>
        <h1>Enter your code</h1>
        <p className="muted">
          Open your authenticator app and type the 6-digit code for Patti Back Office.
        </p>

        {error && <div className="alert-error">{error}</div>}

        <input
          ref={input}
          className="code-input"
          value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
          // A numeric keypad on a phone, and the OS offer to fill the code.
          inputMode="numeric"
          autoComplete="one-time-code"
          placeholder="000000"
          aria-label="Six-digit code"
        />

        <button type="submit" className="btn-primary" disabled={busy || code.length < 6 || !factorId}>
          {busy ? "Checking..." : "Continue"}
        </button>

        <button type="button" className="btn-link" onClick={signOut}>
          Sign in as someone else
        </button>
      </form>
    </div>
  );
}
