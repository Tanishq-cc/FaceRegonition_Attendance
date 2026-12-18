import React, { useState, useEffect } from "react";
import API from "../services/api";
import "./AttendanceAnalytics.css";

function AttendanceAnalytics() {
  const [analyticsData, setAnalyticsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [dateRange, setDateRange] = useState({
    startDate: "",
    endDate: "",
  });

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const fetchAnalytics = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await API.get("attendance/analytics/");
      setAnalyticsData(response.data);
    } catch (err) {
      console.error("Error fetching analytics:", err);
      setError("Failed to load analytics data");
    } finally {
      setLoading(false);
    }
  };

  const exportData = async (format) => {
    try {
      const response = await API.get(`attendance/export/?format=${format}`, {
        responseType: "blob",
      });

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute(
        "download",
        `attendance_report_${new Date().toISOString().split("T")[0]}.${format}`
      );
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      console.error("Export error:", err);
      alert("Failed to export data. Please try again.");
    }
  };

  if (loading) {
    return (
      <div className="analytics-container">
        <div className="loading-state">
          <div className="spinner"></div>
          <p>Loading analytics...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="analytics-container">
        <div className="error-state">
          <p>⚠️ {error}</p>
          <button className="btn btn-secondary" onClick={fetchAnalytics}>
            Retry
          </button>
        </div>
      </div>
    );
  }

  const { overview, topPerformers, lowAttendance, monthlyTrend } =
    analyticsData || {};

  return (
    <div className="analytics-container">
      <div className="analytics-header">
        <h2>📊 Attendance Analytics Dashboard</h2>
        <div className="export-buttons">
          <button
            className="btn btn-success"
            onClick={() => exportData("csv")}
          >
            📥 Export CSV
          </button>
          <button
            className="btn btn-primary"
            onClick={() => exportData("excel")}
          >
            📥 Export Excel
          </button>
        </div>
      </div>

      {/* Overview Cards */}
      {overview && (
        <div className="overview-grid">
          <div className="analytics-card">
            <div className="card-icon">👥</div>
            <div className="card-content">
              <h3>{overview.totalStudents}</h3>
              <p>Total Students</p>
            </div>
          </div>

          <div className="analytics-card">
            <div className="card-icon">📝</div>
            <div className="card-content">
              <h3>{overview.totalRecords}</h3>
              <p>Total Records</p>
            </div>
          </div>

          <div className="analytics-card card-success">
            <div className="card-icon">✅</div>
            <div className="card-content">
              <h3>{overview.totalPresent}</h3>
              <p>Total Present</p>
            </div>
          </div>

          <div className="analytics-card card-danger">
            <div className="card-icon">❌</div>
            <div className="card-content">
              <h3>{overview.totalAbsent}</h3>
              <p>Total Absent</p>
            </div>
          </div>

          <div className="analytics-card card-info">
            <div className="card-icon">📊</div>
            <div className="card-content">
              <h3>{overview.averageAttendance}%</h3>
              <p>Average Attendance</p>
            </div>
          </div>
        </div>
      )}

      {/* Top Performers */}
      {topPerformers && topPerformers.length > 0 && (
        <div className="section-card">
          <h3>🏆 Top Performers (Highest Attendance)</h3>
          <div className="table-wrapper">
            <table className="analytics-table">
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Name</th>
                  <th>Username</th>
                  <th>Present</th>
                  <th>Total Records</th>
                  <th>Attendance %</th>
                </tr>
              </thead>
              <tbody>
                {topPerformers.map((student, index) => (
                  <tr key={student.id}>
                    <td className="text-center font-bold">
                      {index === 0 && "🥇"}
                      {index === 1 && "🥈"}
                      {index === 2 && "🥉"}
                      {index > 2 && `#${index + 1}`}
                    </td>
                    <td className="font-semibold">{student.name}</td>
                    <td>
                      <code>{student.username}</code>
                    </td>
                    <td className="text-center text-success">{student.present}</td>
                    <td className="text-center">{student.total}</td>
                    <td className="text-center">
                      <div className="progress-bar-container">
                        <div
                          className="progress-bar"
                          style={{
                            width: `${student.percentage}%`,
                            backgroundColor: "#27ae60",
                          }}
                        ></div>
                        <span className="progress-label">
                          {student.percentage.toFixed(1)}%
                        </span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Low Attendance Alert */}
      {lowAttendance && lowAttendance.length > 0 && (
        <div className="section-card section-warning">
          <h3>⚠️ Low Attendance Alert (Below 75%)</h3>
          <div className="table-wrapper">
            <table className="analytics-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Username</th>
                  <th>Present</th>
                  <th>Absent</th>
                  <th>Total</th>
                  <th>Attendance %</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {lowAttendance.map((student) => (
                  <tr key={student.id}>
                    <td className="font-semibold">{student.name}</td>
                    <td>
                      <code>{student.username}</code>
                    </td>
                    <td className="text-center text-success">{student.present}</td>
                    <td className="text-center text-danger">{student.absent}</td>
                    <td className="text-center">{student.total}</td>
                    <td className="text-center">
                      <div className="progress-bar-container">
                        <div
                          className="progress-bar"
                          style={{
                            width: `${student.percentage}%`,
                            backgroundColor:
                              student.percentage >= 50 ? "#f39c12" : "#e74c3c",
                          }}
                        ></div>
                        <span className="progress-label">
                          {student.percentage.toFixed(1)}%
                        </span>
                      </div>
                    </td>
                    <td className="text-center">
                      <span className="badge badge-danger">At Risk</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Monthly Trend Chart (Simple Visual) */}
      {monthlyTrend && monthlyTrend.length > 0 && (
        <div className="section-card">
          <h3>📈 Monthly Attendance Trend</h3>
          <div className="chart-container">
            <div className="bar-chart">
              {monthlyTrend.map((month) => {
                const maxValue = Math.max(
                  ...monthlyTrend.map((m) => m.totalRecords)
                );
                const heightPercent = (month.totalRecords / maxValue) * 100;

                return (
                  <div key={month.month} className="bar-item">
                    <div className="bar-wrapper">
                      <div
                        className="bar"
                        style={{
                          height: `${heightPercent}%`,
                        }}
                        title={`${month.present} Present, ${month.absent} Absent`}
                      ></div>
                    </div>
                    <div className="bar-label">
                      <div className="month-name">{month.month}</div>
                      <div className="month-stats">
                        <span className="stat-present">✅ {month.present}</span>
                        <span className="stat-absent">❌ {month.absent}</span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default AttendanceAnalytics;
