import { Link, useNavigate } from "react-router";
import { useAuth } from "../auth/AuthContext";
import { useFormSubmit } from "../auth/useFormSubmit";
import Alert from "../components/Alert";
import Field from "../components/Field";
import FlashMessage from "../components/FlashMessage";
import { MIN_PASSWORD_LENGTH, collectErrors, emailError, nameError, passwordError } from "../lib/validation";

export default function RegisterPage() {
  const { signUp } = useAuth();
  const navigate = useNavigate();

  const form = useFormSubmit(
    async ({ first_name, last_name, email, password, confirm }) => {
      const passwordProblem = passwordError(password, { minLength: MIN_PASSWORD_LENGTH });
      const errors = collectErrors({
        first_name: nameError(first_name, "imię"),
        last_name: nameError(last_name, "nazwisko"),
        email: emailError(email),
        password: passwordProblem,
        confirm: !passwordProblem && password !== confirm ? "Hasła nie są takie same." : null,
      });
      if (Object.keys(errors).length) return errors;
      await signUp({ email, password, firstName: first_name.trim(), lastName: last_name.trim() });
      navigate("/profile", { replace: true });
    },
    { fieldMap: { username: "email" } },
  );

  return (
    <section className="card narrow">
      <h1>Rejestracja</h1>
      <p className="lead">Załóż konto, aby korzystać z zajęć w studiu.</p>
      <FlashMessage />
      <form onSubmit={form.onSubmit} noValidate>
        <div className="field-row">
          <Field name="first_name" label="Imię" autoComplete="given-name" maxLength={100} error={form.errors.first_name} autoFocus />
          <Field name="last_name" label="Nazwisko" autoComplete="family-name" maxLength={100} error={form.errors.last_name} />
        </div>
        <Field name="email" label="E-mail" type="email" autoComplete="email" inputMode="email" error={form.errors.email} />
        <Field name="password" label="Hasło" type="password" autoComplete="new-password" error={form.errors.password} />
        <Field name="confirm" label="Powtórz hasło" type="password" autoComplete="new-password" error={form.errors.confirm} />
        {form.formError && <Alert>{form.formError}</Alert>}
        <button className="btn primary" type="submit" disabled={form.submitting}>
          {form.submitting ? "Tworzenie konta…" : "Utwórz konto"}
        </button>
      </form>
      <p className="switch">
        Masz już konto? <Link to="/login">Zaloguj się</Link>
      </p>
    </section>
  );
}
