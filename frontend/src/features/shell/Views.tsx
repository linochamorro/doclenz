import { Link } from "react-router-dom";

import { useI18n } from "../../shared/i18n/I18nProvider";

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
