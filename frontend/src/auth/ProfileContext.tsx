import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { ApiError, api } from "../lib/apiClient";
import { applyTheme } from "../lib/theme";
import type { Profile } from "../lib/types";
import { useAuth } from "./AuthContext";

interface ProfileContextValue {
  profile: Profile | null;
  loading: boolean;
  /** Set when the server refused this account outright — an address that
   *  isn't on the allowlist, say. Carries the server's own explanation,
   *  which is the only thing that tells the person what to do next. Without
   *  this the refusal was an unhandled rejection and the app simply never
   *  finished loading. */
  accessError: string | null;
  updateProfile: (patch: Partial<Pick<Profile, "avatar_data_url" | "theme">>) => Promise<void>;
}

const ProfileContext = createContext<ProfileContextValue | undefined>(undefined);

export function ProfileProvider({ children }: { children: ReactNode }) {
  const { session } = useAuth();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [accessError, setAccessError] = useState<string | null>(null);

  useEffect(() => {
    if (!session) {
      setProfile(null);
      setAccessError(null);
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setAccessError(null);
    api
      .get<Profile>("/auth/me")
      .then((result) => {
        if (cancelled) return;
        setProfile(result);
        applyTheme(result.theme);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        // A 403 here is the server saying this account may not use the app.
        // Anything else is a fault worth distinguishing, because "you aren't
        // authorized" and "the server is down" need different reactions.
        if (err instanceof ApiError && err.status === 403) {
          setAccessError(typeof err.detail === "string" ? err.detail : err.message);
        } else {
          setAccessError("Couldn't reach the server. Check your connection and try again.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function updateProfile(patch: Partial<Pick<Profile, "avatar_data_url" | "theme">>) {
    const updated = await api.patch<Profile>("/auth/me", patch);
    setProfile(updated);
    if (patch.theme) applyTheme(updated.theme);
  }

  return (
    <ProfileContext.Provider value={{ profile, loading, accessError, updateProfile }}>
      {children}
    </ProfileContext.Provider>
  );
}

export function useProfile(): ProfileContextValue {
  const ctx = useContext(ProfileContext);
  if (!ctx) {
    throw new Error("useProfile must be used within a ProfileProvider");
  }
  return ctx;
}
