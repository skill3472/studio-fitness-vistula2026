import { Link, useNavigate } from "react-router";
import { useAuth } from "../auth/AuthContext";
import { useFormSubmit } from "../auth/useFormSubmit";
import Alert from "../components/Alert";
import Field from "../components/Field";
import FlashMessage from "../components/FlashMessage";
import { homeForRole } from "../lib/roles";
import { collectErrors, emailError, passwordError } from "../lib/validation";

export default function LoginPage() {
  const { signIn } = useAuth();
  const navigate = useNavigate();

  const form = useFormSubmit(async ({ email, password }) => {
    const errors = collectErrors({
      email: emailError(email, { checkFormat: false }),
      password: passwordError(password),
    });
    if (Object.keys(errors).length) return errors;
    const user = await signIn(email, password);
    navigate(homeForRole(user.role), { replace: true });
  });

  return (
    <section className="card narrow">
      <h1>Logowanie</h1>
      <p className="lead">Zaloguj się na swoje konto w studiu.</p>
      <FlashMessage />
      <form onSubmit={form.onSubmit} noValidate>
        <Field name="email" label="E-mail" type="email" autoComplete="email" inputMode="email" error={form.errors.email} autoFocus />
        <Field name="password" label="Hasło" type="password" autoComplete="current-password" error={form.errors.password} />
        <p className="field-link">
          <Link to="/reset-password">Nie pamiętasz hasła?</Link>
        </p>
        {form.formError && <Alert>{form.formError}</Alert>}
        <button className="btn primary" type="submit" disabled={form.submitting}>
          {form.submitting ? "Logowanie…" : "Zaloguj się"}
        </button>
      </form>
      <p className="switch">
        Nie masz konta? <Link to="/register">Zarejestruj się</Link>
      </p>
    </section>
  );
}
