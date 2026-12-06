/**
 * Configuración dividida en pestañas accesibles (RF-10): Personal para todos
 * y Sistema solo para administradores (`canManageSystem`).
 */

import { useRef, useState, type KeyboardEvent } from "react";

import { canManageSystem } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { BackButton } from "../../shared/ui/BackButton";
import { useAuth } from "../auth/AuthProvider";
import { PersonalTab } from "./components/PersonalTab";
import { SystemTab } from "./components/SystemTab";

type TabId = "personal" | "system";

interface TabDef {
  id: TabId;
  label: TranslationKey;
  enabled: boolean;
}

export function SettingsView() {
  const { t } = useI18n();
  const { user } = useAuth();
  const [active, setActive] = useState<TabId>("personal");
  const tabRefs = useRef<Record<TabId, HTMLButtonElement | null>>({
    personal: null,
    system: null,
  });

  const tabs: TabDef[] = [
    { id: "personal", label: "settings.tab.personal", enabled: true },
    { id: "system", label: "settings.tab.system", enabled: canManageSystem(user) },
  ];
  const visibleTabs = tabs.filter((tab) => tab.enabled);
  const current: TabId = visibleTabs.some((tab) => tab.id === active) ? active : "personal";

  function handleKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") {
      nextIndex = (index + 1) % visibleTabs.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex = (index - 1 + visibleTabs.length) % visibleTabs.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = visibleTabs.length - 1;
    }
    if (nextIndex === null) {
      return;
    }
    event.preventDefault();
    const next = visibleTabs[nextIndex];
    setActive(next.id);
    tabRefs.current[next.id]?.focus();
  }

  return (
    <section className="view">
      <header className="view-header">
        <BackButton fallback="/library" testId="settings-back" />
        <h1>{t("view.settings.title")}</h1>
        <p className="view-subtitle">{t("view.settings.subtitle")}</p>
      </header>

      <div className="settings-tabs" role="tablist" aria-label={t("settings.tabs.label")}>
        {visibleTabs.map((tab, index) => (
          <button
            key={tab.id}
            ref={(element) => {
              tabRefs.current[tab.id] = element;
            }}
            type="button"
            role="tab"
            id={`settings-tab-${tab.id}`}
            aria-selected={current === tab.id}
            aria-controls={`settings-panel-${tab.id}`}
            tabIndex={current === tab.id ? 0 : -1}
            onClick={() => setActive(tab.id)}
            onKeyDown={(event) => handleKeyDown(event, index)}
          >
            {t(tab.label)}
          </button>
        ))}
      </div>

      {!canManageSystem(user) ? (
        <p className="notice" role="note">
          {t("settings.system.readonly.notice")}
        </p>
      ) : null}

      <div
        role="tabpanel"
        id="settings-panel-personal"
        aria-labelledby="settings-tab-personal"
        hidden={current !== "personal"}
      >
        <PersonalTab />
      </div>

      {canManageSystem(user) ? (
        <div
          role="tabpanel"
          id="settings-panel-system"
          aria-labelledby="settings-tab-system"
          hidden={current !== "system"}
        >
          <SystemTab />
        </div>
      ) : null}
    </section>
  );
}
