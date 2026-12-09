/**
 * `CA-01` (`IMP16-T01`): acceso en dos columnas equilibradas desde 960 px.
 *
 * Izquierda: panel visual con hero (`/login-hero.png`) y propuesta de valor.
 * Si el recurso no existe o falla (`naturalWidth === 0`) se retira la imagen y
 * queda una ilustración SVG sobria Navy/Slate, de modo que nunca se pinta una
 * imagen rota. Derecha: la tarjeta de «Iniciar sesión» con su validación,
 * estados y accesibilidad intactos. En móvil se apila en una columna.
 *
 * Dirección A · Mesa de trabajo Navy · cero gradientes.
 */

import { useState, type FormEvent } from "react";

import { ApiError } from "../../shared/api/client";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { useAuth } from "./AuthProvider";

export interface LoginViewProps {
  /** Permite al contenedor redirigir tras un acceso correcto sin acoplar la vista al router. */
  onSuccess?: () => void;
}

type HeroStatus = "fallback" | "image" | "failed";

/**
 * Ilustración vectorial de respaldo: comprobantes SUNAT apilados con una marca
 * de verificación. Usa tokens del tema para conservar contraste en Claro y
 * Oscuro; es decorativa (`aria-hidden`).
 */
function LoginHeroIllustration() {
  return (
    <svg
      className="login-hero-illustration"
      data-testid="login-hero-fallback"
      viewBox="0 0 640 400"
      role="presentation"
      aria-hidden="true"
      focusable="false"
      preserveAspectRatio="xMidYMid meet"
    >
      <rect x="0" y="0" width="640" height="400" rx="16" fill="var(--color-muted)" />
      <g opacity="0.45" stroke="var(--color-border-strong)" strokeWidth="1">
        <path d="M40 96h560M40 200h560M40 304h560" />
        <path d="M160 40v320M480 40v320" />
      </g>

      {/* Hoja posterior: boleta. */}
      <g transform="rotate(-6 250 224)">
        <rect
          x="150"
          y="86"
          width="196"
          height="248"
          rx="10"
          fill="var(--color-surface)"
          stroke="var(--color-border)"
          strokeWidth="2"
        />
        <rect x="170" y="112" width="84" height="10" rx="5" fill="var(--color-border-strong)" />
        <rect x="170" y="136" width="132" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="170" y="152" width="112" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="170" y="184" width="156" height="1.5" fill="var(--color-border)" />
        <rect x="170" y="198" width="120" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="170" y="214" width="96" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="170" y="230" width="132" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="270" y="278" width="56" height="14" rx="7" fill="var(--color-accent)" />
      </g>

      {/* Hoja frontal: factura destacada. */}
      <g transform="rotate(4 396 206)">
        <rect
          x="300"
          y="70"
          width="204"
          height="272"
          rx="10"
          fill="var(--color-surface)"
          stroke="var(--color-primary)"
          strokeWidth="2"
        />
        <rect x="322" y="96" width="96" height="12" rx="6" fill="var(--color-primary)" />
        <rect x="322" y="122" width="140" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="322" y="138" width="108" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="322" y="168" width="160" height="1.5" fill="var(--color-border)" />
        <rect x="322" y="182" width="128" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="322" y="198" width="148" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="322" y="214" width="96" height="7" rx="3.5" fill="var(--color-muted)" />
        <rect x="322" y="246" width="160" height="1.5" fill="var(--color-border)" />
        <rect x="322" y="262" width="72" height="9" rx="4.5" fill="var(--color-border-strong)" />
        <rect x="406" y="258" width="76" height="18" rx="4" fill="var(--color-accent-soft)" />
      </g>

      {/* Sello de verificación. */}
      <g transform="translate(486 292)">
        <circle cx="0" cy="0" r="40" fill="var(--color-accent)" />
        <path
          d="M-17 1l12 12 24-26"
          fill="none"
          stroke="var(--color-accent-foreground)"
          strokeWidth="7"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </g>

      {/* Línea de base y acentos sobrios. */}
      <rect x="150" y="352" width="354" height="2" rx="1" fill="var(--color-border)" />
      <circle cx="150" cy="352" r="4" fill="var(--color-accent)" />
    </svg>
  );
}

export function LoginView({ onSuccess }: LoginViewProps) {
  const { t } = useI18n();
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  // `CA-01`: la ilustración SVG se pinta siempre; la imagen solo reemplaza al
  // confirmarse con dimensiones reales. Un fallo retira la imagen rota.
  const [heroStatus, setHeroStatus] = useState<HeroStatus>("fallback");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorKey(null);

    if (username.trim() === "" || password === "") {
      setErrorKey("auth.error.required");
      return;
    }

    setSubmitting(true);
    try {
      await login({ username: username.trim(), password });
      onSuccess?.();
    } catch (error) {
      setErrorKey(
        error instanceof ApiError && error.status === 401
          ? "auth.error.invalidCredentials"
          : "auth.error.generic",
      );
    } finally {
      setSubmitting(false);
    }
  }

  const points: TranslationKey[] = [
    "auth.hero.point.ocr",
    "auth.hero.point.search",
    "auth.hero.point.batch",
  ];

  return (
    <section className="view login-view">
      <div className="login-split">
        <aside
          className="login-hero"
          data-testid="login-hero"
          data-hero-state={heroStatus === "image" ? "image" : "fallback"}
          aria-labelledby="login-hero-title"
        >
          <div className="login-hero-media">
            <LoginHeroIllustration />
            {heroStatus !== "failed" ? (
              <img
                className="login-hero-image"
                data-testid="login-hero-image"
                src="/login-hero.png"
                alt=""
                aria-hidden="true"
                decoding="async"
                onLoad={(event) => {
                  // Un recurso roto también dispara `load` en algunos navegadores.
                  setHeroStatus(event.currentTarget.naturalWidth > 0 ? "image" : "failed");
                }}
                onError={() => setHeroStatus("failed")}
              />
            ) : null}
          </div>

          <p className="login-hero-eyebrow">{t("auth.hero.eyebrow")}</p>
          <h1 id="login-hero-title" className="login-hero-title">
            {t("auth.hero.title")}
          </h1>
          <p className="login-hero-summary">{t("auth.hero.summary")}</p>
          <ul className="login-hero-points">
            {points.map((key) => (
              <li key={key} data-testid="login-hero-point">
                {t(key)}
              </li>
            ))}
          </ul>
        </aside>

        <div className="login-panel">
          <header className="view-header login-panel-header">
            <h2>{t("auth.title")}</h2>
            <p className="view-subtitle">{t("auth.subtitle")}</p>
          </header>

          <form className="panel login-form" onSubmit={handleSubmit} noValidate>
            <div className="field">
              <label htmlFor="login-username">{t("auth.username")}</label>
              <input
                id="login-username"
                name="username"
                type="text"
                autoComplete="username"
                required
                aria-required="true"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                disabled={submitting}
              />
            </div>

            <div className="field">
              <label htmlFor="login-password">{t("auth.password")}</label>
              <input
                id="login-password"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                aria-required="true"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                disabled={submitting}
              />
            </div>

            {errorKey ? (
              <p className="form-error" role="alert">
                {t(errorKey)}
              </p>
            ) : null}

            <button className="button-primary" type="submit" disabled={submitting}>
              {submitting ? t("auth.submitting") : t("auth.submit")}
            </button>
          </form>
        </div>
      </div>
    </section>
  );
}
