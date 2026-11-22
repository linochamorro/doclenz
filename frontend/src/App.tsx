import { useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes, useNavigate, useParams } from "react-router-dom";

import { AuthProvider } from "./features/auth/AuthProvider";
import { LoginView } from "./features/auth/LoginView";
import { RequireAuth } from "./features/auth/RequireAuth";
import { EvalsView } from "./features/evals/EvalsView";
import { LibraryView } from "./features/library/LibraryView";
import { ProfilesView } from "./features/profiles/ProfilesView";
import { SearchView } from "./features/search/SearchView";
import { SettingsView } from "./features/settings/SettingsView";
import { NAV_ITEMS } from "./features/shell/nav-items";
import { Sidebar } from "./features/shell/Sidebar";
import { Topbar } from "./features/shell/Topbar";
import { NotFoundView, PlaceholderView } from "./features/shell/Views";
import { TeamView } from "./features/team/TeamView";
import { DocumentView } from "./features/viewer/DocumentView";
import { I18nProvider, useI18n } from "./shared/i18n/I18nProvider";
import { ThemeProvider } from "./shared/theme/ThemeProvider";

function LoginRoute() {
  const navigate = useNavigate();
  return <LoginView onSuccess={() => navigate("/", { replace: true })} />;
}

function DocumentRoute() {
  const { id } = useParams<{ id: string }>();
  return <DocumentView documentId={id ?? ""} />;
}

function ProtectedView({ path }: { path: string }) {
  if (path === "/team") {
    return <TeamView />;
  }
  if (path === "/library") {
    return <LibraryView />;
  }
  if (path === "/profiles") {
    return <ProfilesView />;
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
  return <PlaceholderView path={path} />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginRoute />} />
      {/* La portada permanece pública para que el shell sea navegable SIN sesión. */}
      <Route path="/" element={<PlaceholderView path="/" />} />
      <Route
        path="/documents/:id"
        element={
          <RequireAuth>
            <DocumentRoute />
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
      <Route path="*" element={<NotFoundView />} />
    </Routes>
  );
}

function Shell() {
  const { t } = useI18n();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        {t("a11y.skip")}
      </a>

      <Topbar menuOpen={menuOpen} onToggleMenu={() => setMenuOpen((open) => !open)} />

      <div className="shell-body">
        <Sidebar open={menuOpen} onNavigate={() => setMenuOpen(false)} />

        {menuOpen ? (
          <button
            className="sidebar-backdrop"
            type="button"
            aria-label={t("a11y.menu.close")}
            onClick={() => setMenuOpen(false)}
          />
        ) : null}

        <main id="main-content" className="main-content" tabIndex={-1} aria-label={t("a11y.main")}>
          <AppRoutes />
        </main>
      </div>
    </div>
  );
}

export function App() {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      }),
  );

  return (
    <I18nProvider>
      <ThemeProvider>
        <QueryClientProvider client={queryClient}>
          <AuthProvider>
            <BrowserRouter>
              <Shell />
            </BrowserRouter>
          </AuthProvider>
        </QueryClientProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}
