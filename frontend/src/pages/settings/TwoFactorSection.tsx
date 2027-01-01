import { useCallback, useEffect, useState } from "react";
import {
  listFactors,
  removeFactor,
  startEnrollment,
  verifyCode,
  type EnrolledFactor,
  type EnrollmentStart,
} from "../../lib/mfa";

/** Setting up, checking and removing the authenticator-app second factor.
 *
 *  Everything here talks to Supabase directly rather than through our API,
 *  which is deliberate: it has to keep working while the backend is refusing
 *  password-only sessions, or someone who hasn't enrolled could never enrol.
 */
export function TwoFactorSection() {
  const [factors, setFactors] = useState<EnrolledFactor[] | null>(null);
  const [enrolling, setEnrolling] = useState<EnrollmentStart | null>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Distinct from `error`: a failed load means we do not know whether a
  // factor exists, so the section must not claim "Off" — that would tell
  // someone their account is unprotected when it may not be — nor sit on
  // "Loading..." for good.
  const [loadFailed, setLoadFailed] = useState(false);

  const refresh = useCallback(() => {
    setLoadFailed(false);
    listFactors()
      .then((result) => {
        setFactors(result);
        setError(null);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : String(err));
        setLoadFailed(true);
      });
  }, []);

  useEffect(refresh, [refresh]);

  const verified = factors?.filter((f) => f.verified) ?? [];
  const abandoned = factors?.filter((f) => !f.verified) ?? [];

  async function begin() {
    setError(null);
    setBusy(true);
    try {
      setEnrolling(await startEnrollment());
      setCode("");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function finish(event: React.FormEvent) {
    event.preventDefault();
    if (!enrolling || busy) return;
    setBusy(true);
    setError(null);
    try {
      await verifyCode(enrolling.factorId, code.trim());
      setEnrolling(null);
      setCode("");
      refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "That code wasn't accepted.");
      setCode("");
    } finally {
      setBusy(false);
    }
  }

  async function cancel() {
    // Abandoning leaves an unverified factor behind, so clean it up rather
    // than letting them accumulate every time someone changes their mind.
    if (enrolling) {
      await removeFactor(enrolling.factorId).catch(() => undefined);
    }
    setEnrolling(null);
    setCode("");
    setError(null);
    refresh();
  }

  async function remove(factorId: string) {
    if (!window.confirm("Remove two-step sign-in? Your password alone will get in again.")) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await removeFactor(factorId);
      refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="detail-section">
      <h2>Two-step sign-in</h2>
      <div className="form-card stack-sm">
        {error && <div className="alert-error">{error}</div>}

        {enrolling ? (
          <form className="stack-sm" onSubmit={finish}>
            <p>
              Scan this with an authenticator app — Google Authenticator, Microsoft Authenticator,
              1Password and Authy all work — then type the 6-digit code it shows.
            </p>
            <img className="qr" src={enrolling.qrCode} alt="Setup QR code" />
            <details>
              <summary>Can't scan it?</summary>
              <p className="muted">Type this into the app by hand instead:</p>
              <code className="secret">{enrolling.secret}</code>
            </details>
            <input
              className="code-input"
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="000000"
              aria-label="Six-digit code"
            />
            <div className="button-row">
              <button type="submit" className="btn-primary" disabled={busy || code.length < 6}>
                {busy ? "Checking..." : "Turn on"}
              </button>
              <button type="button" onClick={cancel} disabled={busy}>
                Cancel
              </button>
            </div>
          </form>
        ) : loadFailed ? (
          <button type="button" onClick={refresh} disabled={busy}>
            Try again
          </button>
        ) : factors === null ? (
          <p className="muted">Loading...</p>
        ) : verified.length > 0 ? (
          <>
            <p>
              <strong>On.</strong> Signing in asks for a code from your authenticator app as well
              as your password.
            </p>
            {verified.map((factor) => (
              <div key={factor.id} className="button-row">
                <span>{factor.friendlyName ?? "Authenticator app"}</span>
                <button type="button" className="btn-danger" onClick={() => remove(factor.id)} disabled={busy}>
                  Remove
                </button>
              </div>
            ))}
          </>
        ) : (
          <>
            <p>
              <strong>Off.</strong> Your password is the only thing protecting the shop's
              inventory and supplier prices. Turning this on means a stolen password isn't
              enough on its own.
            </p>
            <button type="button" className="btn-primary" onClick={begin} disabled={busy}>
              Set up
            </button>
          </>
        )}

        {abandoned.length > 0 && !enrolling && (
          <p className="muted">
            {abandoned.length} unfinished setup{abandoned.length > 1 ? "s" : ""} from a previous
            attempt.{" "}
            <button type="button" className="btn-link" onClick={() => abandoned.forEach((f) => remove(f.id))}>
              Clear
            </button>
          </p>
        )}
      </div>
    </section>
  );
}
