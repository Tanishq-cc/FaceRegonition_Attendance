import React, { useEffect, useState } from "react";
import API from "../services/api";
import "./AttendanceMonitoringPanel.css";

function AttendanceMonitoringPanel() {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [sortBy, setSortBy] = useState("name");

  // ============================================================================
  // FETCH DATA ON COMPONENT MOUNT
  // ============================================================================
  useEffect(() => {
    fetchAttendanceDashboard();
  }, []);

  const fetchAttendanceDashboard = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await API.get("attendance/admin/dashboard/");
      setDashboardData(response.data);
    } catch (err) {
      console.error("Error fetching dashboard:", err);
      setError(
        err.response?.data?.error ||
          "Failed to load attendance dashboard. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  // ============================================================================
  // FILTER & SORT STUDENTS
  // ============================================================================
  const getFilteredAndSortedStudents = () => {
    if (!dashboardData || !dashboardData.students) return [];

    let students = [...dashboardData.students];

    // Apply search filter
    if (searchTerm.trim()) {
      const term = searchTerm.toLowerCase();
      students = students.filter(
        (student) =>
          student.name.toLowerCase().includes(term) ||
          student.username.toLowerCase().includes(term) ||
          student.email.toLowerCase().includes(term)
      );
    }

    // Apply sorting
    switch (sortBy) {
      case "name":
        students.sort((a, b) => a.name.localeCompare(b.name));
        break;
      case "attendance_asc":
        students.sort(
          (a, b) =>
            a.attendance_summary.percentage - b.attendance_summary.percentage
        );
        break;
      case "attendance_desc":
        students.sort(
          (a, b) =>
            b.attendance_summary.percentage - a.attendance_summary.percentage
        );
        break;
      default:
        break;
    }

    return students;
  };

  // ============================================================================
  // GET ATTENDANCE COLOR CLASS
  // ============================================================================
  const getAttendanceColorClass = (percentage) => {
    if (percentage >= 80) return "excellent";
    if (percentage >= 70) return "good";
    if (percentage >= 60) return "satisfactory";
    return "poor";
  };

  // ============================================================================
  // GET STATUS BADGE COLOR
  // ============================================================================
  const getStatusBadgeColor = (percentage) => {
    if (percentage >= 75) return "#27ae60";
    if (percentage >= 50) return "#f39c12";
    return "#e74c3c";
  };

  // ============================================================================
  // CALCULATE DASHBOARD STATISTICS
  // ============================================================================
  const calculateStats = () => {
    if (!dashboardData || !dashboardData.students) {
      return {
        totalStudents: 0,
        avgAttendance: 0,
        totalPresent: 0,
        totalAbsent: 0,
      };
    }

    const students = dashboardData.students;
    const avgAttendance =
      students.length > 0
        ? (
            students.reduce(
              (sum, s) => sum + s.attendance_summary.percentage,
              0
            ) / students.length
          ).toFixed(2)
        : 0;

    const totalPresent = students.reduce(
      (sum, s) => sum + s.attendance_summary.present,
      0
    );

    const totalAbsent = students.reduce(
      (sum, s) => sum + s.attendance_summary.absent,
      0
    );

    return {
      totalStudents: students.length,
      avgAttendance,
      totalPresent,
      totalAbsent,
    };
  };

  const stats = calculateStats();
  const filteredStudents = getFilteredAndSortedStudents();

  // ============================================================================
  // RENDER
  // ============================================================================
  return (
    <div className="monitoring-panel">
      {/* ===== HEADER ===== */}
      <div className="panel-header">
        <div className="header-top">
          <h1>📊 Attendance Monitoring Dashboard</h1>
          <button className="btn-refresh" onClick={fetchAttendanceDashboard}>
            🔄 Refresh Data
          </button>
        </div>
      </div>

      {/* ===== STATISTICS CARDS ===== */}
      {!loading && !error && (
        <div className="stats-container">
          <div className="stat-card">
            <div className="stat-icon">👥</div>
            <div className="stat-content">
              <div className="stat-value">{stats.totalStudents}</div>
              <div className="stat-label">Total Students</div>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon">📈</div>
            <div className="stat-content">
              <div className="stat-value">{stats.avgAttendance}%</div>
              <div className="stat-label">Avg Attendance</div>
            </div>
          </div>

          <div className="stat-card stat-positive">
            <div className="stat-icon">✅</div>
            <div className="stat-content">
              <div className="stat-value">{stats.totalPresent}</div>
              <div className="stat-label">Total Present</div>
            </div>
          </div>

          <div className="stat-card stat-negative">
            <div className="stat-icon">❌</div>
            <div className="stat-content">
              <div className="stat-value">{stats.totalAbsent}</div>
              <div className="stat-label">Total Absent</div>
            </div>
          </div>
        </div>
      )}

      {/* ===== SEARCH & FILTER ===== */}
      {!loading && !error && (
        <div className="controls-section">
          <div className="search-box">
            <input
              type="text"
              placeholder="🔍 Search by name, username, or email..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="search-input"
            />
          </div>

          <div className="sort-box">
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="sort-select"
            >
              <option value="name">Sort by Name</option>
              <option value="attendance_desc">Sort by Attendance (High to Low)</option>
              <option value="attendance_asc">Sort by Attendance (Low to High)</option>
            </select>
          </div>
        </div>
      )}

      {/* ===== LOADING STATE ===== */}
      {loading && (
        <div className="state-message loading-state">
          <div className="spinner"></div>
          <p>Loading attendance data...</p>
        </div>
      )}

      {/* ===== ERROR STATE ===== */}
      {error && (
        <div className="state-message error-state">
          <p>⚠️ {error}</p>
          <button className="btn-retry" onClick={fetchAttendanceDashboard}>
            Retry
          </button>
        </div>
      )}

      {/* ===== EMPTY STATE ===== */}
      {!loading && !error && filteredStudents.length === 0 && (
        <div className="state-message empty-state">
          <p>
            {searchTerm
              ? "No students found matching your search."
              : "No students registered yet."}
          </p>
        </div>
      )}

      {/* ===== ATTENDANCE TABLE ===== */}
      {!loading && !error && filteredStudents.length > 0 && (
        <div className="table-container">
          <table className="attendance-table">
            <thead>
              <tr>
                <th className="col-id">#</th>
                <th className="col-name">Student Name</th>
                <th className="col-username">Username</th>
                <th className="col-email">Email</th>
                <th className="col-total">Total Records</th>
                <th className="col-present">Present</th>
                <th className="col-absent">Absent</th>
                <th className="col-percentage">Attendance %</th>
              </tr>
            </thead>
            <tbody>
              {filteredStudents.map((student, index) => {
                const { percentage, total_records, present, absent } =
                  student.attendance_summary;
                const colorClass = getAttendanceColorClass(percentage);
                const statusColor = getStatusBadgeColor(percentage);

                return (
                  <tr key={student.id} className={`row-${colorClass}`}>
                    <td className="col-id">{index + 1}</td>
                    <td className="col-name">
                      <span className="student-name">{student.name}</span>
                    </td>
                    <td className="col-username">
                      <code className="username-badge">{student.username}</code>
                    </td>
                    <td className="col-email">{student.email}</td>
                    <td className="col-total">
                      <span className="badge badge-neutral">{total_records}</span>
                    </td>
                    <td className="col-present">
                      <span className="badge badge-success">
                        ✅ {present}
                      </span>
                    </td>
                    <td className="col-absent">
                      <span className="badge badge-danger">
                        ❌ {absent}
                      </span>
                    </td>
                    <td className="col-percentage">
                      <div className="percentage-container">
                        <div className="percentage-value">
                          <span
                            className="percentage-text"
                            style={{ color: statusColor }}
                          >
                            {percentage.toFixed(2)}%
                          </span>
                        </div>
                        <div className="progress-bar">
                          <div
                            className="progress-fill"
                            style={{
                              width: `${percentage}%`,
                              backgroundColor: statusColor,
                            }}
                          ></div>
                        </div>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* ===== FOOTER INFO ===== */}
      {!loading && !error && filteredStudents.length > 0 && (
        <div className="table-footer">
          <p>
            Showing <strong>{filteredStudents.length}</strong> of{" "}
            <strong>{dashboardData?.total_students}</strong> students
          </p>
        </div>
      )}
    </div>
  );
}

export default AttendanceMonitoringPanel;
