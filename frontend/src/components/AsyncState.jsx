import Alert from "./Alert";

export default function AsyncState({ loading, error, onRetry, loadingText = "Wczytywanie…" }) {
  if (error) {
    return (
      <div className="async-error">
        <Alert>{error}</Alert>
        {onRetry && (
          <button className="btn small" type="button" onClick={onRetry}>
            Spróbuj ponownie
          </button>
        )}
      </div>
    );
  }
  if (loading) return <p className="muted-text">{loadingText}</p>;
  return null;
}
