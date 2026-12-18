import React, { useState } from "react";
import { studentAPI } from "../services/api";
import "./Auth.css";

function StudentSignup({ onBack, onSuccess }) {
  const [form, setForm] = useState({
    name: "",
    username: "",
    email: "",
    password: "",
    confirmPassword: "",
    verificationCode: "",
  });
  const [faceImage, setFaceImage] = useState(null);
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
      const result = await studentAPI.sendVerificationCode(form.email.trim());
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

    if (form.password.length < 6) {
      setError("Password must be at least 6 characters long");
      return;
    }

    if (form.password !== form.confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    if (!faceImage) {
      setError("Please upload a clear face photo");
      return;
    }

    const formData = new FormData();
    formData.append("name", form.name.trim());
    formData.append("username", form.username.trim());
    formData.append("email", form.email.trim());
    formData.append("password", form.password);
    formData.append("verification_code", form.verificationCode.trim());
    formData.append("face_image", faceImage);

    setLoading(true);
    try {
      const result = await studentAPI.register(formData);
      if (!result.success) {
        const fieldErrors =
          result.details && typeof result.details === "object"
            ? Object.values(result.details).flat().join(" ")
            : "";
        setError(fieldErrors || result.message || "Sign up failed. Please try again.");
        return;
      }

      onSuccess(result.message || "Account created. You can now log in.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-box">
        <h2>Student Sign Up</h2>
        <p className="auth-subtitle">
          Create an account and upload a clear photo with one visible face.
        </p>

        <form onSubmit={handleSignup}>
          <div className="form-group">
            <label htmlFor="signup-name">Full name</label>
            <input
              id="signup-name"
              name="name"
              type="text"
              autoComplete="name"
              value={form.name}
              onChange={updateField}
              disabled={busy}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="signup-username">Username</label>
            <input
              id="signup-username"
              name="username"
              type="text"
              autoComplete="username"
              value={form.username}
              onChange={updateField}
              disabled={busy}
              minLength={3}
              maxLength={50}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="signup-email">Email</label>
            <input
              id="signup-email"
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
              <label htmlFor="signup-verification-code">Email verification code</label>
              <input
                id="signup-verification-code"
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
            <label htmlFor="signup-password">Password</label>
            <input
              id="signup-password"
              name="password"
              type="password"
              autoComplete="new-password"
              value={form.password}
              onChange={updateField}
              disabled={busy}
              minLength={6}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="signup-confirm-password">Confirm password</label>
            <input
              id="signup-confirm-password"
              name="confirmPassword"
              type="password"
              autoComplete="new-password"
              value={form.confirmPassword}
              onChange={updateField}
              disabled={busy}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="signup-face-image">Face photo</label>
            <input
              id="signup-face-image"
              type="file"
              accept="image/*"
              onChange={(event) => setFaceImage(event.target.files[0] || null)}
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
          Back to Student Login
        </button>
      </div>
    </div>
  );
}

export default StudentSignup;
