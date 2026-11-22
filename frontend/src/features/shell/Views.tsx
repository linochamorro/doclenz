import { Link } from "react-router-dom";

import { useI18n } from "../../shared/i18n/I18nProvider";
import { VIEW_COPY } from "./nav-items";

export function PlaceholderView({ path }: { path: string }) {
  const { t } = useI18n();
  const copy = VIEW_COPY[path];

  return (
    <section className="view">
      <header className="view-header">
        <h1>{t(copy.title)}</h1>
        <p className="view-subtitle">{t(copy.subtitle)}</p>
      </header>
      <div className="empty-state" role="status">
        <h2>{t("state.empty.title")}</h2>
        <p>{t("view.placeholder")}</p>
        <p className="empty-state-hint">{t("state.empty.description")}</p>
      </div>
    </section>
  );
}

export function NotFoundView() {
  const { t } = useI18n();

  return (
    <section className="view">
      <header className="view-header">
        <h1>{t("view.notfound.title")}</h1>
        <p className="view-subtitle">{t("view.notfound.subtitle")}</p>
      </header>
      <Link className="button-primary" to="/">
        {t("view.notfound.link")}
      </Link>
    </section>
  );
}
