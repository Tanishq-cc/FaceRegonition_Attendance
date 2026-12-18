import React from "react";

function Login({ onLogin }) {
  const handleLogin = () => {
    onLogin();
  };

  return (
    <div className="container">
      <h2>Admin Login</h2>
      <input placeholder="Username" />
      <input type="password" placeholder="Password" />
      <button onClick={handleLogin}>Login</button>
    </div>
  );
}

export default Login;
