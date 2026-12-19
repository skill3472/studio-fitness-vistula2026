import { useState } from "react";

export default function ConfirmButton({ label, question, confirmLabel = "Tak", onConfirm, busyLabel, className = "btn small", danger = false }) {
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);

  const confirm = async () => {
    setBusy(true);
    try {
      await onConfirm();
    } finally {
      setBusy(false);
      setAsking(false);
    }
  };

  if (!asking) {
    return (
      <button className={className} type="button" onClick={() => setAsking(true)}>
        {label}
      </button>
    );
  }

  return (
    <span className="confirm" role="group" aria-label={question}>
      <span className="confirm-question">{question}</span>
      <button className={`btn small${danger ? " danger" : " primary"}`} type="button" onClick={confirm} disabled={busy}>
        {busy ? busyLabel ?? "Chwileczkę…" : confirmLabel}
      </button>
      <button className="btn small" type="button" onClick={() => setAsking(false)} disabled={busy}>
        Nie
      </button>
    </span>
  );
}
