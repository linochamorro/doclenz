/**
 * Proveedor de sesión. `D07`/`D09`: la sesión vive en una cookie `HttpOnly`
 * del backend, así que el estado siempre se resuelve con `GET <API>/auth/me`
 * (sin token en `localStorage`). `isLoading` arranca en `true` hasta la
 * primera resolución para que ninguna vista protegida parpadee como
 * anónima. Un 401 —o cualquier error de `me`— baja la sesión de inmediato.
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
import { useQueryClient } from "@tanstack/react-query";

import { onUnauthorized } from "../../shared/api/client";
import { keys, useLogin, useLogout, useMe } from "../../shared/api/hooks";
import type { LoginRequest, UserResponse } from "../../shared/api/v1-planned-types";

export interface AuthContextValue {
  user: UserResponse | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (credentials: LoginRequest) => Promise<void>;
  logout: () => Promise<void>;
  /** `IMP21-T02` (`CA-02`): refleja al instante el perfil guardado (Topbar). */
  updateUser: (user: UserResponse) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const queryClient = useQueryClient();

  const { mutateAsync: loginRequest } = useLogin();
  const { mutateAsync: logoutRequest } = useLogout();
  const me = useMe();

  /** Limpieza atómica e idempotente del estado de sesión en React. */
  const clearAuth = useCallback(() => {
    setUser(null);
    setIsLoading(false);
  }, []);

  // `client.ts` notifica el 401; aquí solo se refleja en el estado.
  useEffect(() => onUnauthorized(clearAuth), [clearAuth]);

  // La cookie la valida el backend: el primer `/me` decide quién es quién.
  useEffect(() => {
    if (me.isPending) {
      return;
    }
    if (me.isError) {
      setUser(null);
      setIsLoading(false);
      return;
    }
    setUser(me.data ?? null);
    setIsLoading(false);
  }, [me.data, me.isPending, me.isError]);

  const login = useCallback(
    async (credentials: LoginRequest) => {
      // `isLoading` describe solo la resolución inicial de la cookie: el
      // envío del formulario usa el `submitting` local de `LoginView`. Si el
      // POST falla, no se toca el estado y el error permanece visible.
      await loginRequest(credentials);
      // Refresca `me` antes de resolver: el usuario queda disponible para
      // `LoginRoute` sin pasar por un estado de carga global.
      await queryClient.invalidateQueries({ queryKey: keys.me });
      const current = queryClient.getQueryData<UserResponse>(keys.me);
      if (current) {
        setUser(current);
      }
    },
    [loginRequest, queryClient],
  );

  const logout = useCallback(async () => {
    try {
      // Revoca `session_version` y limpia la cookie en el backend.
      await logoutRequest();
    } finally {
      clearAuth();
    }
  }, [logoutRequest, clearAuth]);

  /**
   * `IMP21-T02` (`CA-02`): el perfil viene de `PATCH auth/me`; se actualiza el
   * estado de React y la caché de `keys.me` a la vez para que `Topbar` muestre
   * el nuevo `display_name` sin recargar ni esperar otra consulta.
   */
  const updateUser = useCallback(
    (next: UserResponse) => {
      setUser(next);
      queryClient.setQueryData(keys.me, next);
    },
    [queryClient],
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: user !== null,
      isLoading,
      login,
      logout,
      updateUser,
    }),
    [user, isLoading, login, logout, updateUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth requires an AuthProvider ancestor");
  }
  return context;
}
