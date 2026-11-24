/**
 * Reexport del router en memoria desde `src/`. Los arneses de `tests/frontend/`
 * viven fuera de `frontend/` y no resuelven los paquetes del árbol de
 * node_modules del frontend; aquí se resuelven con normalidad.
 */

export { MemoryRouter } from "react-router-dom";
