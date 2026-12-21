import React, { useState } from "react";
import axios from "axios";
import { API_URL } from "../services/api";
import "./Auth.css";

function AdminForgotPassword({ onBack, onSuccess }) {
  const [step, setStep] = useState(1); // Step 1: Request code, Step 2: Reset password
  const [username, setUsername] = useState("");
  const [resetCode, setResetCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRequestCode = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setLoading(true);

    try {
      const response = await axios.post(`${API_URL}students/admin/forgot-password/`, {
        username: username,
      });

      setMessage(
        response.data.reset_code
          ? `Reset code: ${response.data.reset_code} (Valid for ${response.data.expires_in})`
          : response.data.message
      );
      setStep(2);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to generate reset code");
    } finally {
      setLoading(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");

    if (newPassword !== confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    if (newPassword.length < 6) {
      setError("Password must be at least 6 characters long");
      return;
    }

    setLoading(true);

    try {
      const response = await axios.post(`${API_URL}students/admin/reset-password/`, {
        username: username,
        reset_code: resetCode,
        new_password: newPassword,
      });

      setMessage(response.data.message);
      setTimeout(() => {
        if (onSuccess) onSuccess();
      }, 2000);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to reset password");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h2>Admin Password Reset</h2>

        {step === 1 ? (
          <form onSubmit={handleRequestCode}>
            <div className="form-group">
              <label>Username</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter your admin username"
                required
              />
            </div>

            {message && <div className="success-message">{message}</div>}
            {error && <div className="error-message">{error}</div>}

            <button type="submit" className="auth-button" disabled={loading}>
              {loading ? "Generating..." : "Get Reset Code"}
            </button>

            <div className="auth-links">
              <span onClick={onBack} className="link">
                Back to Login
              </span>
            </div>
          </form>
        ) : (
          <form onSubmit={handleResetPassword}>
            <div className="form-group">
              <label>Reset Code</label>
              <input
                type="text"
                value={resetCode}
                onChange={(e) => setResetCode(e.target.value)}
                placeholder="Enter 6-digit code"
                maxLength="6"
                required
              />
            </div>

            <div className="form-group">
              <label>New Password</label>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Enter new password"
                required
              />
            </div>

            <div className="form-group">
              <label>Confirm Password</label>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Confirm new password"
                required
              />
            </div>

            {message && <div className="success-message">{message}</div>}
            {error && <div className="error-message">{error}</div>}

            <button type="submit" className="auth-button" disabled={loading}>
              {loading ? "Resetting..." : "Reset Password"}
            </button>

            <div className="auth-links">
              <span onClick={() => setStep(1)} className="link">
                Request New Code
              </span>
              {" | "}
              <span onClick={onBack} className="link">
                Back to Login
              </span>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

export default AdminForgotPassword;
