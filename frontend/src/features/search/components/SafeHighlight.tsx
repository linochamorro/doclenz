/**
 * Resaltado seguro: construye nodos React (`<mark>`) a partir de coincidencias
 * de texto. Nunca inyecta HTML: el contenido hostil del documento
 * (`<script>`, atributos `onerror`, entidades) se renderiza como texto literal
 * porque React escapa cada nodo de cadena.
 */

import { Fragment } from "react";

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/**
 * `IMP24-T02` Loop 1: flags reales del resaltado. `exact` usa `u` para
 * plegado Unicode (p. ej. Kelvin `K`/`k` y `ſ`/`s`) sin normalizar tildes;
 * sin `exact` se conserva exactamente el comportamiento previo (`gi`).
 */
export function highlightFlags(exact: boolean): string {
  return exact ? "giu" : "gi";
}

/** Extrae la frase entre comillas y el resto de palabras de una consulta. */
export function termsFromQuery(query: string): string[] {
  const phrases: string[] = [];
  const rest = query.replace(/"([^"]+)"/g, (_match, phrase: string) => {
    const clean = phrase.trim();
    if (clean !== "") {
      phrases.push(clean);
    }
    return " ";
  });
  const words = rest
    .split(/\s+/)
    .map((word) => word.trim())
    .filter((word) => word !== "");
  return [...phrases, ...words];
}

export interface SafeHighlightProps {
  text: string;
  terms: string[];
  /** `IMP24-T02` (`CA-02`): resaltado literal sensible a tildes. */
  exact?: boolean;
}

export function SafeHighlight({ text, terms, exact = false }: SafeHighlightProps) {
  const usable = terms.map((term) => term.trim()).filter((term) => term !== "");
  if (usable.length === 0) {
    return <>{text}</>;
  }

  const pattern = usable.map(escapeRegExp).join("|");
  // La bandera `i` pliega mayúsculas/minúsculas Unicode sin normalizar tildes
  // ni diacríticos: «PRÓCERES» resalta «próceres» pero nunca «PROCERES».
  const parts = text.split(new RegExp(`(${pattern})`, highlightFlags(exact)));

  return (
    <>
      {parts.map((part, index) =>
        index % 2 === 1 ? (
          <mark key={index}>{part}</mark>
        ) : (
          <Fragment key={index}>{part}</Fragment>
        ),
      )}
    </>
  );
}
