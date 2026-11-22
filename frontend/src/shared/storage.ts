/**
 * Acceso a almacenamiento local con degradación controlada.
 * Permite que el shell funcione también en entornos sin `localStorage`
 * (renderizado estático o pruebas sin origen).
 */

const memoryStore = new Map<string, string>();

type StorageLike = Pick<Storage, "getItem" | "setItem" | "removeItem">;

function storage(): StorageLike | null {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      return window.localStorage;
    }
  } catch {
    // El navegador puede bloquear el acceso a almacenamiento.
  }
  return null;
}

export function readStoredValue(key: string): string | null {
  const store = storage();
  if (store) {
    try {
      return store.getItem(key);
    } catch {
      // Se cae al almacenamiento en memoria.
    }
  }
  return memoryStore.get(key) ?? null;
}

export function writeStoredValue(key: string, value: string): void {
  const store = storage();
  if (store) {
    try {
      store.setItem(key, value);
      return;
    } catch {
      // Se cae al almacenamiento en memoria.
    }
  }
  memoryStore.set(key, value);
}

export function removeStoredValue(key: string): void {
  const store = storage();
  if (store) {
    try {
      store.removeItem(key);
    } catch {
      // Se cae al almacenamiento en memoria.
    }
  }
  memoryStore.delete(key);
}
