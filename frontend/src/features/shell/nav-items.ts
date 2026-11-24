import type { ComponentType } from "react";
import { Activity, Home, Library, Search, Settings, Users } from "lucide-react";

import type { TranslationKey } from "../../shared/i18n/dictionaries";

export interface NavItem {
  to: string;
  label: TranslationKey;
  Icon: ComponentType<{ size?: number; "aria-hidden"?: boolean }>;
  /** Solo visible para sesiones con rol administrador (spec §2). */
  adminOnly?: boolean;
}

/** `Perfiles` se retira en IMP-T02: la administración de perfiles ya no está en el menú. */
export const NAV_ITEMS: readonly NavItem[] = [
  { to: "/", label: "nav.home", Icon: Home },
  { to: "/library", label: "nav.library", Icon: Library },
  { to: "/search", label: "nav.search", Icon: Search },
  { to: "/evals", label: "nav.evals", Icon: Activity },
  { to: "/settings", label: "nav.settings", Icon: Settings },
  { to: "/team", label: "nav.team", Icon: Users, adminOnly: true },
];
