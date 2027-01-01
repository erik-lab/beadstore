import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { MfaChallenge } from "../auth/MfaChallenge";
import { readMfaState, type MfaState } from "../lib/mfa";
import { useProfile } from "../auth/ProfileContext";

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { session, loading, signOut } = useAuth();
  const { accessError } = useProfile();
  const [mfa, setMfa] = useState<MfaState | null>(null);

  const check = useCallback(() => {
    if (!session) {
      setMfa(null);
      return;
    }
    readMfaState().then(setMfa);
  }, [session]);

  useEffect(check, [check]);

  if (loading) {
    return <div className="page-loading">Loading...</div>;
  }

  if (!session) {
    return <Navigate to="/login" replace />;
  }

  // The server refused this account. Say so, instead of leaving a shell
  // that never finishes loading — which is what happened before, because
  // nothing caught the rejection.
  if (accessError) {
    return (
      <div className="auth-screen">
        <div className="auth-card stack-sm">
          <h1>No access</h1>
          <p>{accessError}</p>
          <button type="button" className="btn-primary" onClick={signOut}>
            Sign out
          </button>
        </div>
      </div>
    );
  }

  // Still asking. Showing the app here and pulling it away a moment later
  // would be worse than a brief wait.
  if (mfa === null) {
    return <div className="page-loading">Loading...</div>;
  }

  // Only this one state blocks. "none" (nothing enrolled) and "unknown" (the
  // check itself failed) both fall through: the backend decides whether a
  // factor is actually required, and a network blip here must not look like
  // a locked account.
  if (mfa.kind === "challenge-required") {
    return <MfaChallenge onVerified={check} />;
  }

  return <>{children}</>;
}
