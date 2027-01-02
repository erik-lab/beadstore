import { supabase } from "./supabaseClient";

/** Supabase's Authenticator Assurance Level.
 *
 *  `aal1` is a password alone; `aal2` means a second factor was verified in
 *  this session. The pair of current and next level is what distinguishes
 *  "has no factor" from "has one but hasn't used it yet", which is the
 *  distinction the whole rollout depends on:
 *
 *  | current | next  | meaning                                   |
 *  |---------|-------|-------------------------------------------|
 *  | aal1    | aal1  | no factor enrolled                        |
 *  | aal1    | aal2  | factor enrolled, not yet verified here     |
 *  | aal2    | aal2  | verified                                  |
 *  | aal2    | aal1  | factor was removed; this token is stale   |
 *
 *  Source: https://supabase.com/docs/guides/auth/auth-mfa/totp
 */
export type AssuranceLevel = "aal1" | "aal2";

export type MfaState =
  | { kind: "none" } // nothing enrolled
  | { kind: "challenge-required" } // enrolled, needs a code now
  | { kind: "satisfied" } // second factor verified this session
  | { kind: "unknown" }; // couldn't ask — never used to block

/** What this session needs, if anything.
 *
 *  Never throws and never reports a requirement it isn't sure of: if the
 *  call fails, the answer is "unknown" and the caller lets the user through
 *  to meet the backend's own check. A transient network error must not
 *  present as a locked account.
 */
export async function readMfaState(): Promise<MfaState> {
  try {
    const { data, error } = await supabase.auth.mfa.getAuthenticatorAssuranceLevel();
    if (error || !data) return { kind: "unknown" };
    if (data.currentLevel === "aal2") return { kind: "satisfied" };
    if (data.nextLevel === "aal2" && data.nextLevel !== data.currentLevel) {
      return { kind: "challenge-required" };
    }
    return { kind: "none" };
  } catch {
    return { kind: "unknown" };
  }
}

export interface EnrollmentStart {
  factorId: string;
  /** An SVG already encoded as a data URL — goes straight into an <img src>. */
  qrCode: string;
  /** Shown as text for anyone who can't scan the code. */
  secret: string;
}

/** What the authenticator app shows in its list.
 *
 *  Without this, Supabase falls back to the origin the enrolment came from,
 *  which produced entries reading "localhost (3000:erik@...)" — unidentifiable
 *  in an app holding a dozen codes, and the same name whether it came from a
 *  dev machine or production. The authenticator shows "<issuer> (<email>)".
 */
const ISSUER = "Patti Back Office";

export async function startEnrollment(): Promise<EnrollmentStart> {
  const { data, error } = await supabase.auth.mfa.enroll({
    factorType: "totp",
    issuer: ISSUER,
    // Ours, not the phone's: this is the label in Settings, where it
    // distinguishes one device from another.
    friendlyName: `Authenticator (${new Date().toLocaleDateString()})`,
  });
  if (error || !data) throw new Error(error?.message ?? "Could not start setup.");
  return { factorId: data.id, qrCode: data.totp.qr_code, secret: data.totp.secret };
}

/** Check a code against a factor. Used both to finish enrolment and to step
 *  up an existing session — Supabase treats them as the same challenge. */
export async function verifyCode(factorId: string, code: string): Promise<void> {
  const challenge = await supabase.auth.mfa.challenge({ factorId });
  if (challenge.error) throw new Error(challenge.error.message);

  const verified = await supabase.auth.mfa.verify({
    factorId,
    challengeId: challenge.data.id,
    code,
  });
  if (verified.error) throw new Error(verified.error.message);
}

/** Supabase surfaces a dead network as the browser's own "Failed to fetch",
 *  sometimes thrown and sometimes returned in `error`. Either way it is not
 *  something to put in front of a person, so both routes come through here. */
function unreachable(message: string | undefined): string {
  if (!message) return "Could not read your sign-in settings.";
  return /failed to fetch|network|load failed/i.test(message)
    ? "Couldn't reach the sign-in service. Check your connection and try again."
    : message;
}

export interface EnrolledFactor {
  id: string;
  friendlyName: string | null;
  /** Supabase keeps a factor that was started and never confirmed. Those are
   *  worth showing separately so a half-finished attempt can be cleared. */
  verified: boolean;
}

export async function listFactors(): Promise<EnrolledFactor[]> {
  // Unlike getAuthenticatorAssuranceLevel, this one goes to the network, so
  // it can reject outright rather than return an error — a bare "Failed to
  // fetch" is no use to anyone reading it.
  let data, error;
  try {
    ({ data, error } = await supabase.auth.mfa.listFactors());
  } catch (thrown) {
    throw new Error(unreachable(thrown instanceof Error ? thrown.message : ""));
  }
  if (error || !data) throw new Error(unreachable(error?.message));
  return (data.all ?? []).map((factor) => ({
    id: factor.id,
    friendlyName: factor.friendly_name ?? null,
    verified: factor.status === "verified",
  }));
}

export async function removeFactor(factorId: string): Promise<void> {
  const { error } = await supabase.auth.mfa.unenroll({ factorId });
  if (error) throw new Error(error.message);
  // Supabase only drops the session back to aal1 at the next refresh, so ask
  // for one now — otherwise the app still believes a factor is in force.
  await supabase.auth.refreshSession();
}

/** The factor to challenge against at sign-in: the first verified one. */
export async function firstVerifiedFactorId(): Promise<string | null> {
  const factors = await listFactors();
  return factors.find((f) => f.verified)?.id ?? null;
}
