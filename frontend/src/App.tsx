import { useState } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate, useParams } from "react-router-dom";

import { AuthProvider, useAuth } from "./features/auth/AuthProvider";
import { LoginView } from "./features/auth/LoginView";
import { RequireAuth } from "./features/auth/RequireAuth";
import { EvalsView } from "./features/evals/EvalsView";
import { HomeView } from "./features/home/HomeView";
import { LibraryView } from "./features/library/LibraryView";
import { ImportReviewView } from "./features/library/ImportReviewView";
import { UnreadableReviewView } from "./features/library/UnreadableReviewView";
import { SearchView } from "./features/search/SearchView";
import { SettingsView } from "./features/settings/SettingsView";
import { Footer } from "./features/shell/Footer";
import { NAV_ITEMS } from "./features/shell/nav-items";
import { Sidebar } from "./features/shell/Sidebar";
import { Topbar } from "./features/shell/Topbar";
import { NotFoundView } from "./features/shell/Views";
import { TeamView } from "./features/team/TeamView";
import { DocumentView } from "./features/viewer/DocumentView";
import { QueryProvider } from "./shared/api/QueryProvider";
import { I18nProvider, useI18n } from "./shared/i18n/I18nProvider";
import { ThemeProvider } from "./shared/theme/ThemeProvider";

const CONTROL_CHAR_LIMIT = 0x20; // C0 (incluye `\t`, `\n`, `\r`)
const DELETE_CHAR = 0x7f;

/** `true` si la cadena contiene un carácter de control (C0 o DEL). */
function hasControlChars(value: string): boolean {
  for (const char of value) {
    const code = char.codePointAt(0) ?? 0;
    if (code < CONTROL_CHAR_LIMIT || code === DELETE_CHAR) {
      return true;
    }
  }
  return false;
}

/**
 * `IMP9-T01`: solo se aceptan rutas internas. Un `from` externo (`https://…`,
 * `//evil`) o ausente cae en `/` para no permitir open-redirect.
 *
 * `IMP9-T02-A02`: el parser WHATWG canonicaliza `\` a `/`, de modo que
 * `/\evil.example` resolvería a un origen externo. La guardia rechaza barras
 * invertidas y caracteres de control antes de devolver la ruta; cualquier valor
 * no seguro se normaliza a `/`.
 */
function safeInternalPath(value: unknown): string {
  if (
    typeof value !== "string" ||
    !value.startsWith("/") ||
    value.startsWith("//") ||
    value.includes("\\") ||
    hasControlChars(value)
  ) {
    return "/";
  }
  return value;
}

function LoginRoute() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, isLoading } = useAuth();
  const { t } = useI18n();
  const from = safeInternalPath((location.state as { from?: unknown } | null)?.from);
  // `B08`: mientras resuelve `<API>/auth/me` no se pinta el formulario ni se
  // redirige; así no hay parpadeo de «login» para una sesión válida.
  if (isLoading) {
    return (
      <p className="state-loading" role="status">
        {t("common.loading")}
      </p>
    );
  }
  if (isAuthenticated) {
    return <Navigate to={from} replace />;
  }
  return <LoginView onSuccess={() => navigate(from, { replace: true })} />;
}

function DocumentRoute() {
  const { id } = useParams<{ id: string }>();
  // `M06`: una clave por documento reinicia el visor (preview, pestaña,
  // página, errores y ObjectURL) al navegar de un comprobante a otro.
  return <DocumentView key={id ?? ""} documentId={id ?? ""} />;
}

function ProtectedView({ path }: { path: string }) {
  if (path === "/team") {
    return <TeamView />;
  }
  if (path === "/library") {
    return <LibraryView />;
  }
  if (path === "/search") {
    return <SearchView />;
  }
  if (path === "/evals") {
    return <EvalsView />;
  }
  if (path === "/settings") {
    return <SettingsView />;
  }
  return <NotFoundView />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginRoute />} />
      {/* Perfiles se retira: quien escriba la URL acaba en la Biblioteca. */}
      <Route path="/profiles" element={<Navigate to="/library" replace />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <HomeView />
          </RequireAuth>
        }
      />
      <Route
        path="/documents/:id"
        element={
          <RequireAuth>
            <DocumentRoute />
          </RequireAuth>
        }
      />
      <Route
        path="/import-review"
        element={
          <RequireAuth>
            <ImportReviewView />
          </RequireAuth>
        }
      />
      <Route
        path="/unreadable-review"
        element={
          <RequireAuth>
            <UnreadableReviewView />
          </RequireAuth>
        }
      />
      {NAV_ITEMS.filter((item) => item.to !== "/").map(({ to }) => (
        <Route
          key={to}
          path={to}
          element={
            <RequireAuth>
              <ProtectedView path={to} />
            </RequireAuth>
          }
        />
      ))}
      <Route
        path="*"
        element={
          <RequireAuth>
            <NotFoundView />
          </RequireAuth>
        }
      />
    </Routes>
  );
}

function Shell() {
  const { t } = useI18n();
  const { isAuthenticated } = useAuth();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  // La vista de acceso no tiene menú lateral: superficie limpia y centrada.
  const showSidebar = isAuthenticated && location.pathname !== "/login";

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        {t("a11y.skip")}
      </a>

      <Topbar
        menuOpen={menuOpen}
        showMenuButton={showSidebar}
        onToggleMenu={() => setMenuOpen((open) => !open)}
      />

      <div className="shell-body">
        {showSidebar ? (
          <Sidebar open={menuOpen} onNavigate={() => setMenuOpen(false)} />
        ) : null}

        {showSidebar && menuOpen ? (
          <button
            className="sidebar-backdrop"
            type="button"
            aria-label={t("a11y.menu.close")}
            onClick={() => setMenuOpen(false)}
          />
        ) : null}

        <main
          id="main-content"
          className={
            location.pathname === "/login" ? "main-content main-content-login" : "main-content"
          }
          tabIndex={-1}
          aria-label={t("a11y.main")}
        >
          <AppRoutes />
        </main>
      </div>

      <Footer />
    </div>
  );
}

export function App() {
  return (
    <I18nProvider>
      <ThemeProvider>
        <QueryProvider>
          <AuthProvider>
            <BrowserRouter>
              <Shell />
            </BrowserRouter>
          </AuthProvider>
        </QueryProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}
