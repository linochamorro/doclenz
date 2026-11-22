/**
 * Declaración mínima de la API de Node que usa la configuración de Vite.
 * Evita añadir `@types/node`, que queda fuera de las dependencias autorizadas G-8.
 */
declare module "node:url" {
  export function fileURLToPath(url: string | URL): string;
}
