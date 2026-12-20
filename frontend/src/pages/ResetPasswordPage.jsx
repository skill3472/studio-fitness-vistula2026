import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { confirmPasswordReset, requestPasswordReset, verifyResetCode } from "../api/auth";
import { useAuth } from "../auth/AuthContext";
import { useFormSubmit } from "../auth/useFormSubmit";
import Alert from "../components/Alert";
import Field from "../components/Field";
import { MIN_PASSWORD_LENGTH, collectErrors, emailError, passwordError } from "../lib/validation";

const CODE_PATTERN = /^\d{6}$/;

function EmailStep({ onSent }) {
  const form = useFormSubmit(async ({ email }) => {
    const errors = collectErrors({ email: emailError(email) });
    if (Object.keys(errors).length) return errors;
    await requestPasswordReset(email);
    onSent(email);
  });

  return (
    <form onSubmit={form.onSubmit} noValidate>
      <p className="lead">Podaj e-mail swojego konta. Wyślemy na niego kod do ustawienia nowego hasła.</p>
      <Field name="email" label="E-mail" type="email" autoComplete="email" inputMode="email" error={form.errors.email} autoFocus />
      {form.formError && <Alert>{form.formError}</Alert>}
      <button className="btn primary" type="submit" disabled={form.submitting}>
        {form.submitting ? "Wysyłanie…" : "Wyślij kod"}
      </button>
    </form>
  );
}

function CodeStep({ email, onVerified, onRestart }) {
  const [resent, setResent] = useState(false);
  const form = useFormSubmit(async ({ code }) => {
    const value = code.trim();
    if (!CODE_PATTERN.test(value)) return { code: "Kod ma 6 cyfr." };
    await verifyResetCode(email, value);
    onVerified(value);
  });

  const resend = async () => {
    setResent(false);
    try {
      await requestPasswordReset(email);
    } finally {
      setResent(true);
    }
  };

  return (
    <form onSubmit={form.onSubmit} noValidate>
      <Alert type="info">
        Jeśli konto <strong>{email}</strong> istnieje, wysłaliśmy na nie 6-cyfrowy kod. Sprawdź też folder ze spamem.
      </Alert>
      <Field name="code" label="Kod z e-maila" autoComplete="one-time-code" inputMode="numeric" maxLength={6} error={form.errors.code} autoFocus />
      {form.formError && <Alert>{form.formError}</Alert>}
      {resent && <Alert type="success">Jeśli od poprzedniej wiadomości minęła co najmniej minuta, wysłaliśmy nowy kod.</Alert>}
      <button className="btn primary" type="submit" disabled={form.submitting}>
        {form.submitting ? "Sprawdzanie…" : "Dalej"}
      </button>
      <p className="switch">
        Nie dostałeś kodu?{" "}
        <button className="link-button" type="button" onClick={resend}>
          Wyślij ponownie
        </button>{" "}
        ·{" "}
        <button className="link-button" type="button" onClick={onRestart}>
          Zmień e-mail
        </button>
      </p>
    </form>
  );
}

function PasswordStep({ email, code, onDone, onExpired }) {
  const form = useFormSubmit(async ({ password, confirm }) => {
    const passwordProblem = passwordError(password, { minLength: MIN_PASSWORD_LENGTH });
    const errors = collectErrors({
      password: passwordProblem,
      confirm: !passwordProblem && password !== confirm ? "Hasła nie są takie same." : null,
    });
    if (Object.keys(errors).length) return errors;
    try {
      await confirmPasswordReset(email, code, password);
    } catch (error) {
      if (error.status === 400) {
        onExpired(error.message);
        return {};
      }
      throw error;
    }
    onDone();
  });

  return (
    <form onSubmit={form.onSubmit} noValidate>
      <p className="lead">Kod jest poprawny. Ustaw nowe hasło do konta {email}.</p>
      <Field name="password" label="Nowe hasło" type="password" autoComplete="new-password" error={form.errors.password} autoFocus />
      <Field name="confirm" label="Powtórz nowe hasło" type="password" autoComplete="new-password" error={form.errors.confirm} />
      {form.formError && <Alert>{form.formError}</Alert>}
      <button className="btn primary" type="submit" disabled={form.submitting}>
        {form.submitting ? "Zapisywanie…" : "Ustaw nowe hasło"}
      </button>
    </form>
  );
}

export default function ResetPasswordPage() {
  const { showFlash } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [notice, setNotice] = useState("");

  const restart = (message = "") => {
    setCode("");
    setEmail("");
    setNotice(message);
  };

  const done = () => {
    showFlash("Hasło zostało zmienione. Zaloguj się nowym hasłem.", "success", "/login");
    navigate("/login", { replace: true });
  };

  return (
    <section className="card narrow">
      <h1>Nie pamiętasz hasła?</h1>
      {notice && <Alert>{notice} Poproś o nowy kod.</Alert>}
      {!email && (
        <EmailStep
          onSent={value => {
            setNotice("");
            setEmail(value);
          }}
        />
      )}
      {email && !code && <CodeStep email={email} onVerified={setCode} onRestart={() => restart()} />}
      {email && code && <PasswordStep email={email} code={code} onDone={done} onExpired={restart} />}
      <p className="switch">
        Pamiętasz hasło? <Link to="/login">Zaloguj się</Link>
      </p>
    </section>
  );
}
