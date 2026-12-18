import React from "react";

function Dashboard({ setPage }) {
  return (
    <div className="container">
      <h2>Admin Dashboard</h2>

      <button onClick={() => setPage("capture")}>
        Capture Face & Mark Attendance
      </button>

      <button onClick={() => setPage("report")}>
        View Attendance Report
      </button>
    </div>
  );
}

export default Dashboard;
