import React, { useState, useEffect } from "react";
import StudentLogin from "./components/StudentLogin";
import StudentSignup from "./components/StudentSignup";
import AdminLogin from "./components/AdminLogin";
import AdminSignup from "./components/AdminSignup";
import AdminDashboard from "./components/AdminDashboard";
import StudentDashboard from "./components/StudentDashboard";
import AdminForgotPassword from "./components/AdminForgotPassword";
import StudentForgotPassword from "./components/StudentForgotPassword";
import "./App.css";

function App() {
  const [authMode, setAuthMode] = useState("role-select"); // role-select, student-login, student-signup, admin-login, admin-signup, student-dash, admin-dash, admin-forgot-password, student-forgot-password
  const [signupMessage, setSignupMessage] = useState("");
  const [adminSignupMessage, setAdminSignupMessage] = useState("");
  const [student, setStudent] = useState(() => {
    const saved = localStorage.getItem("student");
    return saved ? JSON.parse(saved) : null;
  });
  const [admin, setAdmin] = useState(() => {
    const saved = localStorage.getItem("admin");
    return saved ? JSON.parse(saved) : null;
  });

  // Auto-load previous session if exists
  useEffect(() => {
    if (student) {
      setAuthMode("student-dash");
    } else if (admin) {
      setAuthMode("admin-dash");
    } else {
      setAuthMode("role-select");
    }
  }, [admin, student]);

  const handleStudentLogin = (studentData) => {
    localStorage.setItem("student", JSON.stringify(studentData));
    setStudent(studentData);
    setAuthMode("student-dash");
  };

  const handleAdminLogin = (adminData) => {
    localStorage.setItem("admin", JSON.stringify(adminData));
    setAdmin(adminData);
    setAuthMode("admin-dash");
  };

  const handleLogout = (type) => {
    if (type === "student") {
      localStorage.removeItem("student");
      localStorage.removeItem("auth_token");
      setStudent(null);
      setAuthMode("role-select");
    } else if (type === "admin") {
      localStorage.removeItem("admin");
      localStorage.removeItem("auth_token");
      setAdmin(null);
      setAuthMode("role-select");
    }
  };

  // Role Selection Screen
  if (authMode === "role-select") {
    return (
      <div className="auth-container">
        <div className="role-select">
          <h1>AI Face Recognition Attendance System</h1>
          <p className="subtitle">Choose your role to continue</p>
          
          <div className="role-buttons">
            <button
              className="role-btn student-btn"
              onClick={() => setAuthMode("student-login")}
            >
              👤 Student Login
            </button>
            <button
              className="role-btn admin-btn"
              onClick={() => setAuthMode("admin-login")}
            >
              👨‍💼 Admin Login
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Student Login
  if (authMode === "student-login") {
    return (
      <StudentLogin
        onLogin={handleStudentLogin}
        onBack={() => setAuthMode("role-select")}
        onForgotPassword={() => setAuthMode("student-forgot-password")}
        onSignup={() => {
          setSignupMessage("");
          setAuthMode("student-signup");
        }}
        successMessage={signupMessage}
      />
    );
  }

  if (authMode === "student-signup") {
    return (
      <StudentSignup
        onBack={() => setAuthMode("student-login")}
        onSuccess={(message) => {
          setSignupMessage(message);
          setAuthMode("student-login");
        }}
      />
    );
  }

  // Admin Login
  if (authMode === "admin-login") {
    return (
      <AdminLogin
        onLogin={handleAdminLogin}
        onBack={() => setAuthMode("role-select")}
        onForgotPassword={() => setAuthMode("admin-forgot-password")}
        onSignup={() => {
          setAdminSignupMessage("");
          setAuthMode("admin-signup");
        }}
        successMessage={adminSignupMessage}
      />
    );
  }

  if (authMode === "admin-signup") {
    return (
      <AdminSignup
        onBack={() => setAuthMode("admin-login")}
        onSuccess={(message) => {
          setAdminSignupMessage(message);
          setAuthMode("admin-login");
        }}
      />
    );
  }

  // Student Dashboard
  if (authMode === "student-dash" && student) {
    return (
      <StudentDashboard
        student={student}
        onLogout={() => handleLogout("student")}
      />
    );
  }

  // Admin Dashboard
  if (authMode === "admin-dash" && admin) {
    return (
      <AdminDashboard
        admin={admin}
        onLogout={() => handleLogout("admin")}
      />
    );
  }

  // Admin Forgot Password
  if (authMode === "admin-forgot-password") {
    return (
      <AdminForgotPassword
        onBack={() => setAuthMode("admin-login")}
        onSuccess={() => setAuthMode("admin-login")}
      />
    );
  }

  // Student Forgot Password
  if (authMode === "student-forgot-password") {
    return (
      <StudentForgotPassword
        onBack={() => setAuthMode("student-login")}
        onSuccess={() => setAuthMode("student-login")}
      />
    );
  }

  return null;
}

export default App;

