import React, { useState } from "react";
import { adminAPI } from "../services/api";
import "./Auth.css";

function AdminSignup({ onBack, onSuccess }) {
  const [form, setForm] = useState({
    name: "",
    username: "",
    email: "",
    password: "",
    confirmPassword: "",
    verificationCode: "",
  });
  const [error, setError] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [codeSent, setCodeSent] = useState(false);
  const [sendingCode, setSendingCode] = useState(false);
  const [loading, setLoading] = useState(false);
  const busy = loading || sendingCode;

  const updateField = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({
      ...current,
      [name]: value,
      ...(name === "email" ? { verificationCode: "" } : {}),
    }));
    if (name === "email") {
      setCodeSent(false);
      setStatusMessage("");
    }
  };

  const handleSendCode = async () => {
    setError("");
    setStatusMessage("");

    if (!form.email.trim()) {
      setError("Enter your email address first");
      return;
    }

    setSendingCode(true);
    try {
      const result = await adminAPI.sendVerificationCode(form.email.trim());
      if (!result.success) {
        setError(result.message || "Could not send the verification code.");
        return;
      }

      setCodeSent(true);
      setForm((current) => ({ ...current, verificationCode: "" }));
      setStatusMessage(result.message || "Check your email for the verification code.");
    } finally {
      setSendingCode(false);
    }
  };

  const handleSignup = async (event) => {
    event.preventDefault();
    setError("");
    setStatusMessage("");

    if (!codeSent || !form.verificationCode.trim()) {
      setError("Request and enter the email verification code before signing up");
      return;
    }

    if (form.password !== form.confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    const formData = {
      name: form.name.trim(),
      username: form.username.trim(),
      email: form.email.trim(),
      password: form.password,
      verification_code: form.verificationCode.trim(),
    };

    setLoading(true);
    try {
      const result = await adminAPI.register(formData);
      if (!result.success) {
        const fieldErrors =
          result.details && typeof result.details === "object"
            ? Object.values(result.details).flat().join(" ")
            : "";
        setError(fieldErrors || result.message || "Sign up failed. Please try again.");
        return;
      }

      onSuccess(result.message || "Admin account created. You can now log in.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-box">
        <h2>Admin Sign Up</h2>
        <p className="auth-subtitle">
          Verify your email address to create an admin account.
        </p>

        <form onSubmit={handleSignup}>
          <div className="form-group">
            <label htmlFor="admin-signup-name">Full name</label>
            <input
              id="admin-signup-name"
              name="name"
              type="text"
              autoComplete="name"
              value={form.name}
              onChange={updateField}
              disabled={busy}
              maxLength={150}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="admin-signup-username">Username</label>
            <input
              id="admin-signup-username"
              name="username"
              type="text"
              autoComplete="username"
              value={form.username}
              onChange={updateField}
              disabled={busy}
              minLength={3}
              maxLength={150}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="admin-signup-email">Email</label>
            <input
              id="admin-signup-email"
              name="email"
              type="email"
              autoComplete="email"
              value={form.email}
              onChange={updateField}
              disabled={busy}
              required
            />
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleSendCode}
              disabled={busy}
            >
              {sendingCode ? "Sending code..." : codeSent ? "Resend verification code" : "Send verification code"}
            </button>
          </div>

          {codeSent && (
            <div className="form-group">
              <label htmlFor="admin-signup-verification-code">Email verification code</label>
              <input
                id="admin-signup-verification-code"
                name="verificationCode"
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                value={form.verificationCode}
                onChange={updateField}
                disabled={busy}
                maxLength={6}
                pattern="[0-9]{6}"
                required
              />
            </div>
          )}

          {statusMessage && <div className="success-message" role="status">{statusMessage}</div>}

          <div className="form-group">
            <label htmlFor="admin-signup-password">Password</label>
            <input
              id="admin-signup-password"
              name="password"
              type="password"
              autoComplete="new-password"
              value={form.password}
              onChange={updateField}
              disabled={busy}
              minLength={8}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="admin-signup-confirm-password">Confirm password</label>
            <input
              id="admin-signup-confirm-password"
              name="confirmPassword"
              type="password"
              autoComplete="new-password"
              value={form.confirmPassword}
              onChange={updateField}
              disabled={busy}
              required
            />
          </div>

          {error && <div className="error-message" role="alert">{error}</div>}

          <button type="submit" className="btn btn-primary" disabled={busy}>
            {loading ? "Creating account..." : "Sign Up"}
          </button>
        </form>

        <button className="btn btn-secondary" onClick={onBack} disabled={busy}>
          Back to Admin Login
        </button>
      </div>
    </div>
  );
}

export default AdminSignup;
