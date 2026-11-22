/**
 * Proveedor de sesión de F04-T02. El usuario se deriva de `useMe()` y esa
 * consulta solo se monta cuando existe un token de sesión; así se evita una
 * petición innecesaria (y ruido en consola) en visitas anónimas.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { readAccessToken } from "../../shared/api/client";
import { useLogin, useLogout, useMe } from "../../shared/api/hooks";
import type { LoginRequest, UserResponse } from "../../shared/api/v1-planned-types";

export interface AuthContextValue {
  user: UserResponse | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (credentials: LoginRequest) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

/** Monte condicional del hook congelado `useMe`, solo con sesión activa. */
function MeResolver({
  onResolved,
}: {
  onResolved: (user: UserResponse | null, loading: boolean) => void;
}) {
  const { data, isLoading } = useMe();

  useEffect(() => {
    onResolved(data ?? null, isLoading);
  }, [data, isLoading, onResolved]);

  return null;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [hasToken, setHasToken] = useState(() => readAccessToken() !== null);
  const [user, setUser] = useState<UserResponse | null>(null);
  const [meLoading, setMeLoading] = useState(false);

  const { mutateAsync: loginRequest } = useLogin();
  const { mutateAsync: logoutRequest } = useLogout();

  const onResolved = useCallback((next: UserResponse | null, loading: boolean) => {
    setUser(next);
    setMeLoading(loading);
  }, []);

  const login = useCallback(
    async (credentials: LoginRequest) => {
      await loginRequest(credentials);
      setHasToken(true);
    },
    [loginRequest],
  );

  const logout = useCallback(async () => {
    await logoutRequest();
    setHasToken(false);
    setUser(null);
  }, [logoutRequest]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: hasToken,
      isLoading: hasToken && meLoading,
      login,
      logout,
    }),
    [user, hasToken, meLoading, login, logout],
  );

  return (
    <AuthContext.Provider value={value}>
      {hasToken ? <MeResolver onResolved={onResolved} /> : null}
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth requires an AuthProvider ancestor");
  }
  return context;
}
