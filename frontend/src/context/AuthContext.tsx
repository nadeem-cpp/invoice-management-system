import { createContext, useContext, useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router";
import { clearToken, getToken } from "../lib/api";

// Paths that don't need a login (was publicPaths in the old middleware.ts).
const PUBLIC_PATHS = ["/", "/auth/login", "/auth/signup", "/sample"];

function isPublic(pathname: string) {
  const path = pathname.length > 1 ? pathname.replace(/\/$/, "") : pathname;
  return PUBLIC_PATHS.includes(path);
}

function tokenIsValid(token: string | null): boolean {
  if (!token) return false;
  try {
    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    return !payload.exp || Date.now() < payload.exp * 1000;
  } catch {
    return false;
  }
}

type AuthContextType = { loggedIn: boolean; ready: boolean };

const AuthContext = createContext<AuthContextType>({ loggedIn: false, ready: false });

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const [state, setState] = useState<AuthContextType>({ loggedIn: false, ready: false });

  useEffect(() => {
    const token = getToken();
    const loggedIn = tokenIsValid(token);
    if (token && !loggedIn) clearToken();

    if (!loggedIn && !isPublic(pathname)) {
      navigate("/auth/login", { replace: true });
      return;
    }
    setState({ loggedIn, ready: true });
  }, [pathname, navigate]);

  return (
    <AuthContext.Provider value={state}>
      {state.ready || isPublic(pathname) ? children : null}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
