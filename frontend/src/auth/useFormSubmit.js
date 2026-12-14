import { useState } from "react";
import { normalizeEmail } from "../lib/validation";

export function useFormSubmit(handler, { fieldMap = {} } = {}) {
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async event => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form));
    if ("email" in values) values.email = normalizeEmail(values.email);
    setErrors({});
    setFormError("");
    setSubmitting(true);
    try {
      const result = await handler(values, form);
      if (result && Object.keys(result).length) setErrors(result);
    } catch (error) {
      if (error.handled) return;
      const mapped = Object.fromEntries(
        Object.entries(error.fields ?? {}).map(([field, message]) => [fieldMap[field] ?? field, message]),
      );
      const known = Object.keys(mapped).filter(field => form.elements[field]);
      if (known.length) {
        setErrors(Object.fromEntries(known.map(field => [field, mapped[field]])));
        if (known.length < Object.keys(mapped).length) setFormError(error.message);
      } else {
        setFormError(error.message);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return { errors, formError, submitting, onSubmit };
}
