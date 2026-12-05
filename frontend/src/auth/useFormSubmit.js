import { useState } from "react";
import { normalizeEmail } from "../lib/validation";

export function useFormSubmit(handler) {
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async event => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    if ("email" in values) values.email = normalizeEmail(values.email);
    setErrors({});
    setFormError("");
    setSubmitting(true);
    try {
      const result = await handler(values);
      if (result && Object.keys(result).length) setErrors(result);
    } catch (error) {
      if (!error.handled) setFormError(error.message);
    } finally {
      setSubmitting(false);
    }
  };

  return { errors, formError, submitting, onSubmit };
}
