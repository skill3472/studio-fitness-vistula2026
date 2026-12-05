import { useState } from "react";
import { EyeIcon, EyeOffIcon } from "./Icons";

export default function Field({ name, label, error, type = "text", ...inputProps }) {
  const [revealed, setRevealed] = useState(false);
  const isPassword = type === "password";
  const input = (
    <input
      name={name}
      type={isPassword && revealed ? "text" : type}
      aria-invalid={error ? "true" : "false"}
      {...inputProps}
    />
  );

  return (
    <label className="field">
      <span>{label}</span>
      {isPassword ? (
        <div className="input-wrap">
          {input}
          <button
            className="reveal"
            type="button"
            onClick={() => setRevealed(value => !value)}
            aria-pressed={revealed}
            aria-label={revealed ? "Ukryj hasło" : "Pokaż hasło"}
            title={revealed ? "Ukryj hasło" : "Pokaż hasło"}
          >
            {revealed ? <EyeOffIcon /> : <EyeIcon />}
          </button>
        </div>
      ) : (
        input
      )}
      {error && <small className="field-error">{error}</small>}
    </label>
  );
}
