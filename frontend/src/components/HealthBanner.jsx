import { AlertIcon } from "./Icons";

export default function HealthBanner({ checking, onRetry }) {
  return (
    <div className="health-banner" role="alert">
      <div className="health-banner-inner">
        <AlertIcon />
        <p>
          <strong>Brak połączenia z serwerem.</strong> Logowanie i dane konta mogą chwilowo nie działać. Ponawiamy próbę automatycznie.
        </p>
        <button className="btn small" type="button" onClick={onRetry} disabled={checking}>
          {checking ? "Sprawdzanie…" : "Spróbuj teraz"}
        </button>
      </div>
    </div>
  );
}
