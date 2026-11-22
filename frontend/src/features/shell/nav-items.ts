import type { ComponentType } from "react";
import { Activity, Home, Layers, Library, Search, Settings, Users } from "lucide-react";

import type { TranslationKey } from "../../shared/i18n/dictionaries";

export interface NavItem {
  to: string;
  label: TranslationKey;
  Icon: ComponentType<{ size?: number; "aria-hidden"?: boolean }>;
  /** Solo visible para sesiones con rol administrador (spec §2). */
  adminOnly?: boolean;
}

export const NAV_ITEMS: readonly NavItem[] = [
  { to: "/", label: "nav.home", Icon: Home },
  { to: "/library", label: "nav.library", Icon: Library },
  { to: "/search", label: "nav.search", Icon: Search },
  { to: "/profiles", label: "nav.profiles", Icon: Layers },
  { to: "/evals", label: "nav.evals", Icon: Activity },
  { to: "/settings", label: "nav.settings", Icon: Settings },
  { to: "/team", label: "nav.team", Icon: Users, adminOnly: true },
];

export const VIEW_COPY: Readonly<Record<string, { title: TranslationKey; subtitle: TranslationKey }>> =
  {
    "/": { title: "view.home.title", subtitle: "view.home.subtitle" },
    "/library": { title: "view.library.title", subtitle: "view.library.subtitle" },
    "/search": { title: "view.search.title", subtitle: "view.search.subtitle" },
    "/profiles": { title: "view.profiles.title", subtitle: "view.profiles.subtitle" },
    "/evals": { title: "view.evals.title", subtitle: "view.evals.subtitle" },
    "/settings": { title: "view.settings.title", subtitle: "view.settings.subtitle" },
    "/team": { title: "view.team.title", subtitle: "view.team.subtitle" },
  };
