import React, { useState } from "react";
import API from "../services/api";
import "./Auth.css";

function StudentLogin({ onLogin, onBack, onForgotPassword, onSignup, successMessage }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);


  const handleLogin = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    if (!username.trim() || !password.trim()) {
      setError("Please enter both username and password");
      setLoading(false);
      return;
    }

    try {
      const res = await API.post("students/login/", {
        username: username.trim(),
        password,
      });

      // Store student data
      const studentData = {
        id: res.data.id,
        student_id: res.data.student_id,
        username: res.data.username,
        name: res.data.name,
        email: res.data.email
      };
      
      localStorage.setItem("student", JSON.stringify(studentData));
      onLogin(studentData);
    } catch (err) {
      setError(err.response?.data?.error || "Login failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-box">
        <h2>Student Login</h2>
        <p className="auth-subtitle">Enter your credentials</p>

        <form onSubmit={handleLogin}>
          <div className="form-group">
            <label htmlFor="username">Username</label>
            <input
              id="username"
              type="text"
              placeholder="Enter your username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={loading}
            />
          </div>

          {error && <div className="error-message">{error}</div>}

          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? "Logging in..." : "Login"}
          </button>
        </form>

        {successMessage && (
          <div className="success-message" role="status">{successMessage}</div>
        )}

        <div className="auth-links">
          <button type="button" onClick={onForgotPassword} className="link">
            Forgot Password?
          </button>
          <button type="button" onClick={onSignup} className="link">
            New student? Sign up
          </button>
        </div>

        <button className="btn btn-secondary" onClick={onBack} disabled={loading}>
          Back to Role Selection
        </button>

        <div className="demo-hint">
          <p>Demo credentials:</p>
          <p>Username: <strong>harsh</strong> | Password: <strong>harsh123</strong></p>
          <p>Username: <strong>student1</strong> | Password: <strong>pass123</strong></p>
        </div>
      </div>
    </div>
  );
}

export default StudentLogin;

