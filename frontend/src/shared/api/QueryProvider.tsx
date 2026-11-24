/**
 * Proveedor de React Query compartido por la App y por los arneses de pruebas.
 * Extraerlo de `App.tsx` permite montar el `AuthProvider` real en tests sin
 * importar el paquete desde `tests/` (donde no se resuelve node_modules).
 */

import { useState, type ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

export interface QueryProviderProps {
  children: ReactNode;
  /** `false` en pruebas: evita reintentos y hace deterministas los estados. */
  retry?: number;
}

export function QueryProvider({ children, retry = 1 }: QueryProviderProps) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { retry, refetchOnWindowFocus: false },
        },
      }),
  );

  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
