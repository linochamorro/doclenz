/**
 * Proveedor de sesión. El usuario se deriva de `useMe()` y esa consulta solo
 * se monta cuando existe un token. Con token inicial, `isLoading` arranca en
 * `true` para que ninguna vista protegida se renderice con `user = null`
 * (sin «vista fantasma»). Un 401 —o cualquier error de `useMe`— baja la
 * sesión de inmediato.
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

import { onUnauthorized, readAccessToken } from "../../shared/api/client";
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
  onError,
}: {
  onResolved: (user: UserResponse | null, loading: boolean) => void;
  onError: () => void;
}) {
  const { data, isLoading, isError } = useMe();

  useEffect(() => {
    if (isError) {
      onError();
      return;
    }
    onResolved(data ?? null, isLoading);
  }, [data, isLoading, isError, onResolved, onError]);

  return null;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [hasToken, setHasToken] = useState(() => readAccessToken() !== null);
  const [user, setUser] = useState<UserResponse | null>(null);
  const [meLoading, setMeLoading] = useState(() => readAccessToken() !== null);

  const { mutateAsync: loginRequest } = useLogin();
  const { mutateAsync: logoutRequest } = useLogout();

  /** Limpieza atómica e idempotente de la sesión en el cliente. */
  const clearAuth = useCallback(() => {
    setHasToken(false);
    setUser(null);
    setMeLoading(false);
  }, []);

  // `client.ts` limpia el token en 401; aquí solo se refleja en el estado.
  useEffect(() => onUnauthorized(clearAuth), [clearAuth]);

  const onResolved = useCallback((next: UserResponse | null, loading: boolean) => {
    setUser(next);
    setMeLoading(loading);
  }, []);

  const login = useCallback(
    async (credentials: LoginRequest) => {
      await loginRequest(credentials);
      setHasToken(true);
      setMeLoading(true);
    },
    [loginRequest],
  );

  const logout = useCallback(async () => {
    await logoutRequest();
    clearAuth();
  }, [logoutRequest, clearAuth]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: hasToken,
      isLoading: hasToken && meLoading,
      login,
      logout,
    }),
    [user, hasToken, login, logout],
  );

  return (
    <AuthContext.Provider value={value}>
      {hasToken ? <MeResolver onResolved={onResolved} onError={clearAuth} /> : null}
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
