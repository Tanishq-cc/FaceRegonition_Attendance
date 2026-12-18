import React, { useEffect, useState } from "react";
import API from "../services/api";
import AttendanceAnalytics from "./AttendanceAnalytics";
import "./AdminDashboard.css";

function AdminDashboard({ admin, onLogout }) {
  const [activeTab, setActiveTab] = useState("students");

  // ===== ADD STUDENT STATE =====
  const [form, setForm] = useState({
    username: "",
    password: "",
    name: "",
    email: "",
  });
  const [face, setFace] = useState(null);
  const [previewImage, setPreviewImage] = useState(null);
  const [addStudentMessage, setAddStudentMessage] = useState({
    type: "",
    text: "",
  });
  const [addStudentLoading, setAddStudentLoading] = useState(false);

  // ===== STUDENT MANAGEMENT STATE =====
  const [students, setStudents] = useState([]);
  const [filteredStudents, setFilteredStudents] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [sortBy, setSortBy] = useState("name");
  const [studentsLoading, setStudentsLoading] = useState(false);
  const [studentsError, setStudentsError] = useState(null);

  // ===== DELETE CONFIRMATION MODAL STATE =====
  const [deleteModal, setDeleteModal] = useState({
    isOpen: false,
    studentId: null,
    studentName: "",
  });
  const [deleteLoading, setDeleteLoading] = useState(false);

  // ===== STATISTICS STATE =====
  const [statistics, setStatistics] = useState(null);
  const [statsLoading, setStatsLoading] = useState(false);

  // ===== ATTENDANCE MONITORING STATE =====
  const [attendanceData, setAttendanceData] = useState(null);
  const [attendanceLoading, setAttendanceLoading] = useState(false);
  const [attendanceError, setAttendanceError] = useState(null);

  // ============================================================================
  // FETCH DATA ON COMPONENT MOUNT
  // ============================================================================
  useEffect(() => {
    fetchStudents();
    fetchStatistics();
    if (activeTab === "monitoring") {
      fetchAttendanceData();
    }
  }, []);

  // Refetch attendance data when tab changes
  useEffect(() => {
    if (activeTab === "monitoring") {
      fetchAttendanceData();
    }
  }, [activeTab]);

  // ============================================================================
  // API CALLS - STUDENTS
  // ============================================================================
  const fetchStudents = async () => {
    setStudentsLoading(true);
    setStudentsError(null);

    try {
      const response = await API.get("students/admin/students/");
      setStudents(response.data.students || []);
      applySearchAndSort(response.data.students || []);
    } catch (err) {
      console.error("Error fetching students:", err);
      setStudentsError(
        err.response?.data?.error ||
          "Failed to load students. Please refresh."
      );
    } finally {
      setStudentsLoading(false);
    }
  };

  const fetchStatistics = async () => {
    setStatsLoading(true);

    try {
      const response = await API.get("students/admin/statistics/");
      setStatistics(response.data.statistics);
    } catch (err) {
      console.error("Error fetching statistics:", err);
    } finally {
      setStatsLoading(false);
    }
  };

  const fetchAttendanceData = async () => {
    setAttendanceLoading(true);
    setAttendanceError(null);

    try {
      const response = await API.get("attendance/admin/dashboard/");
      setAttendanceData(response.data);
    } catch (err) {
      console.error("Error fetching attendance:", err);
      setAttendanceError(
        err.response?.data?.error ||
          "Failed to load attendance data. Please refresh."
      );
    } finally {
      setAttendanceLoading(false);
    }
  };

  const deleteStudent = async () => {
    if (!deleteModal.studentId) return;

    setDeleteLoading(true);

    try {
      await API.delete(`students/admin/delete/${deleteModal.studentId}/`);

      // Remove student from list
      setStudents(
        students.filter((s) => s.id !== deleteModal.studentId)
      );

      // Close modal and refresh
      setDeleteModal({ isOpen: false, studentId: null, studentName: "" });
      fetchStudents();
      fetchStatistics();
      
      // Show success message
      setAddStudentMessage({
        type: "success",
        text: `✓ Student "${deleteModal.studentName}" deleted successfully!`,
      });
      setTimeout(() => {
        setAddStudentMessage({ type: "", text: "" });
      }, 4000);
    } catch (err) {
      console.error("Error deleting student:", err);
      setAddStudentMessage({
        type: "error",
        text:
          err.response?.data?.error ||
          "Error deleting student. Please try again.",
      });
    } finally {
      setDeleteLoading(false);
    }
  };

  // ============================================================================
  // SEARCH, FILTER & SORT
  // ============================================================================
  const applySearchAndSort = (studentsArray) => {
    let filtered = Array.isArray(studentsArray) ? [...studentsArray] : [];

    // Apply search
    if (searchTerm.trim()) {
      const term = searchTerm.toLowerCase();
      filtered = filtered.filter(
        (student) =>
          student.name.toLowerCase().includes(term) ||
          student.username.toLowerCase().includes(term) ||
          student.email.toLowerCase().includes(term)
      );
    }

    // Apply sort
    switch (sortBy) {
      case "name":
        filtered.sort((a, b) => a.name.localeCompare(b.name));
        break;
      case "attendance_asc":
        filtered.sort(
          (a, b) =>
            (a.attendance_summary?.percentage || 0) -
            (b.attendance_summary?.percentage || 0)
        );
        break;
      case "attendance_desc":
        filtered.sort(
          (a, b) =>
            (b.attendance_summary?.percentage || 0) -
            (a.attendance_summary?.percentage || 0)
        );
        break;
      case "date_newest":
        filtered.sort(
          (a, b) =>
            new Date(b.created_at || 0) - new Date(a.created_at || 0)
        );
        break;
      case "date_oldest":
        filtered.sort(
          (a, b) =>
            new Date(a.created_at || 0) - new Date(b.created_at || 0)
        );
        break;
      default:
        break;
    }

    setFilteredStudents(filtered);
  };

  useEffect(() => {
    applySearchAndSort(students);
  }, [searchTerm, sortBy, students]);

  // ============================================================================
  // ADD STUDENT HANDLERS
  // ============================================================================
  const handleInputChange = (field, value) => {
    setForm({ ...form, [field]: value });
  };

  const handleImageSelect = (e) => {
    const file = e.target.files[0];
    if (file) {
      setFace(file);
      const reader = new FileReader();
      reader.onload = (event) => {
        setPreviewImage(event.target.result);
      };
      reader.readAsDataURL(file);
    }
  };

  const validateForm = () => {
    if (!form.username.trim()) return "Username is required";
    if (!form.password.trim()) return "Password is required";
    if (!form.name.trim()) return "Name is required";
    if (!form.email.trim()) return "Email is required";
    if (!form.email.includes("@")) return "Invalid email address";
    if (!face) return "Face image is required";
    return null;
  };

  const handleAddStudent = async (e) => {
    e.preventDefault();
    setAddStudentMessage({ type: "", text: "" });

    const validationError = validateForm();
    if (validationError) {
      setAddStudentMessage({ type: "error", text: validationError });
      return;
    }

    setAddStudentLoading(true);

    try {
      const data = new FormData();
      data.append("username", form.username.trim());
      data.append("password", form.password);
      data.append("name", form.name.trim());
      data.append("email", form.email.trim());
      data.append("face_image", face);

      await API.post("students/admin/create-student/", data);

      setAddStudentMessage({
        type: "success",
        text: `✓ Student "${form.username}" created successfully!`,
      });

      // Reset form
      setForm({
        username: "",
        password: "",
        name: "",
        email: "",
      });
      setFace(null);
      setPreviewImage(null);

      // Refresh students list
      fetchStudents();
      fetchStatistics();

      // Clear message after 4 seconds
      setTimeout(() => {
        setAddStudentMessage({ type: "", text: "" });
      }, 4000);
    } catch (err) {
      const errorData = err.response?.data || {};
      const errorMsg =
        errorData.error ||
        errorData.detail ||
        "Error creating student. Please try again.";
      setAddStudentMessage({
        type: "error",
        text:
          typeof errorMsg === "string"
            ? errorMsg
            : JSON.stringify(errorMsg),
      });
    } finally {
      setAddStudentLoading(false);
    }
  };

  // ============================================================================
  // OPEN DELETE MODAL
  // ============================================================================
  const openDeleteModal = (studentId, studentName) => {
    setDeleteModal({
      isOpen: true,
      studentId,
      studentName,
    });
  };

  const closeDeleteModal = () => {
    setDeleteModal({ isOpen: false, studentId: null, studentName: "" });
  };

  // ============================================================================
  // RENDER - MAIN
  // ============================================================================
  return (
    <div className="admin-dashboard-container">
      {/* ===== HEADER ===== */}
      <header className="admin-header">
        <div className="header-content">
          <div className="header-left">
            <h1>🎓 Admin Dashboard</h1>
            <p className="subtitle">Professional Attendance Management System</p>
          </div>
          <div className="header-actions">
            <span className="user-badge">👨‍💼 {admin.username}</span>
            <button className="btn-logout" onClick={onLogout}>
              🚪 Logout
            </button>
          </div>
        </div>
      </header>

      {/* ===== MAIN CONTENT ===== */}
      <main className="admin-main">
        {/* ===== TABS NAVIGATION ===== */}
        <div className="tabs-navigation">
          <button
            className={`tab-btn ${activeTab === "add-student" ? "active" : ""}`}
            onClick={() => setActiveTab("add-student")}
          >
            ➕ Add Student
          </button>
          <button
            className={`tab-btn ${activeTab === "students" ? "active" : ""}`}
            onClick={() => setActiveTab("students")}
          >
            👥 Student Management ({students.length})
          </button>
          <button
            className={`tab-btn ${activeTab === "monitoring" ? "active" : ""}`}
            onClick={() => setActiveTab("monitoring")}
          >
            📊 Attendance Monitoring
          </button>
          <button
            className={`tab-btn ${activeTab === "analytics" ? "active" : ""}`}
            onClick={() => setActiveTab("analytics")}
          >
            📈 Analytics & Reports
          </button>
        </div>

        {/* ===== TAB CONTENT ===== */}
        <div className="tabs-container">
          {/* ===== ADD STUDENT TAB ===== */}
          {activeTab === "add-student" && (
            <div className="tab-content add-student-tab">
              <div className="content-card">
                <h2>Register New Student</h2>
                <p className="instructions">
                  Fill in student details and upload a clear face image for
                  face recognition enrollment.
                </p>

                <form onSubmit={handleAddStudent} className="student-form">
                  <div className="form-row">
                    <div className="form-group full-width">
                      <label htmlFor="username">Username *</label>
                      <input
                        id="username"
                        type="text"
                        placeholder="Unique username"
                        value={form.username}
                        onChange={(e) =>
                          handleInputChange("username", e.target.value)
                        }
                        disabled={addStudentLoading}
                      />
                    </div>
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label htmlFor="password">Password *</label>
                      <input
                        id="password"
                        type="password"
                        placeholder="Secure password"
                        value={form.password}
                        onChange={(e) =>
                          handleInputChange("password", e.target.value)
                        }
                        disabled={addStudentLoading}
                      />
                    </div>
                    <div className="form-group">
                      <label htmlFor="name">Full Name *</label>
                      <input
                        id="name"
                        type="text"
                        placeholder="Student full name"
                        value={form.name}
                        onChange={(e) =>
                          handleInputChange("name", e.target.value)
                        }
                        disabled={addStudentLoading}
                      />
                    </div>
                  </div>

                  <div className="form-row">
                    <div className="form-group full-width">
                      <label htmlFor="email">Email *</label>
                      <input
                        id="email"
                        type="email"
                        placeholder="student@example.com"
                        value={form.email}
                        onChange={(e) =>
                          handleInputChange("email", e.target.value)
                        }
                        disabled={addStudentLoading}
                      />
                    </div>
                  </div>

                  <div className="form-row">
                    <div className="form-group full-width">
                      <label htmlFor="face_image">Face Image *</label>
                      <input
                        id="face_image"
                        type="file"
                        accept="image/*"
                        onChange={handleImageSelect}
                        disabled={addStudentLoading}
                      />
                      <p className="form-hint">
                        Upload a clear face image (JPG, PNG). Image must
                        contain exactly one face.
                      </p>
                    </div>
                  </div>

                  {previewImage && (
                    <div className="image-preview">
                      <h4>📷 Face Preview</h4>
                      <img src={previewImage} alt="Face preview" />
                    </div>
                  )}

                  {addStudentMessage.text && (
                    <div className={`message ${addStudentMessage.type}`}>
                      {addStudentMessage.text}
                    </div>
                  )}

                  <button
                    type="submit"
                    className="btn btn-primary btn-lg"
                    disabled={addStudentLoading}
                  >
                    {addStudentLoading
                      ? "⏳ Creating Student..."
                      : "✓ Register Student"}
                  </button>
                </form>

                <div className="guidelines">
                  <h3>📋 Guidelines for Face Image</h3>
                  <ul>
                    <li>Image must contain exactly ONE clear face</li>
                    <li>Face should be visible and well-lit</li>
                    <li>Face should be facing forward (frontal view)</li>
                    <li>No sunglasses or heavy makeup</li>
                    <li>Recommended image size: 400x500 pixels or larger</li>
                  </ul>
                </div>
              </div>
            </div>
          )}

          {/* ===== STUDENT MANAGEMENT TAB ===== */}
          {activeTab === "students" && (
            <div className="tab-content students-tab">
              {/* Statistics Cards */}
              {!statsLoading && statistics && (
                <div className="stats-grid">
                  <div className="stat-card">
                    <div className="stat-icon">👥</div>
                    <div className="stat-details">
                      <div className="stat-value">
                        {statistics.total_students}
                      </div>
                      <div className="stat-label">Total Students</div>
                    </div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-icon">📅</div>
                    <div className="stat-details">
                      <div className="stat-value">
                        {statistics.total_attendance_records}
                      </div>
                      <div className="stat-label">Records</div>
                    </div>
                  </div>

                  <div className="stat-card stat-positive">
                    <div className="stat-icon">✅</div>
                    <div className="stat-details">
                      <div className="stat-value">
                        {statistics.total_present}
                      </div>
                      <div className="stat-label">Total Present</div>
                    </div>
                  </div>

                  <div className="stat-card stat-negative">
                    <div className="stat-icon">❌</div>
                    <div className="stat-details">
                      <div className="stat-value">
                        {statistics.total_absent}
                      </div>
                      <div className="stat-label">Total Absent</div>
                    </div>
                  </div>
                </div>
              )}

              {/* Search & Sort */}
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
                    <option value="attendance_desc">
                      Sort by Attendance (High)
                    </option>
                    <option value="attendance_asc">
                      Sort by Attendance (Low)
                    </option>
                    <option value="date_newest">Sort by Date (Newest)</option>
                    <option value="date_oldest">Sort by Date (Oldest)</option>
                  </select>
                </div>
              </div>

              {/* Loading State */}
              {studentsLoading && (
                <div className="state-container loading-state">
                  <div className="spinner"></div>
                  <p>Loading students...</p>
                </div>
              )}

              {/* Error State */}
              {studentsError && (
                <div className="state-container error-state">
                  <p>⚠️ {studentsError}</p>
                  <button className="btn btn-secondary" onClick={fetchStudents}>
                    Retry
                  </button>
                </div>
              )}

              {/* Empty State */}
              {!studentsLoading &&
                !studentsError &&
                filteredStudents.length === 0 && (
                  <div className="state-container empty-state">
                    <p>
                      {searchTerm
                        ? "No students found matching your search."
                        : "No students registered yet."}
                    </p>
                  </div>
                )}

              {/* Students Table */}
              {!studentsLoading &&
                !studentsError &&
                filteredStudents.length > 0 && (
                  <div className="table-wrapper">
                    <table className="students-table">
                      <thead>
                        <tr>
                          <th>#</th>
                          <th>Name</th>
                          <th>Username</th>
                          <th>Email</th>
                          <th>Registered</th>
                          <th>Attendance</th>
                          <th>Total</th>
                          <th>✅ Present</th>
                          <th>❌ Absent</th>
                          <th>%</th>
                          <th>Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredStudents.map((student, index) => {
                          const summary = student.attendance_summary || {
                            total_records: 0,
                            present: 0,
                            absent: 0,
                            percentage: 0,
                          };
                          const attendanceColor =
                            summary.percentage >= 75
                              ? "#27ae60"
                              : summary.percentage >= 50
                              ? "#f39c12"
                              : "#e74c3c";

                          return (
                            <tr key={student.id}>
                              <td className="text-center">{index + 1}</td>
                              <td className="font-semibold">{student.name}</td>
                              <td>
                                <code className="username-code">
                                  {student.username}
                                </code>
                              </td>
                              <td className="text-muted">{student.email}</td>
                              <td className="text-muted text-sm">
                                {new Date(
                                  student.created_at
                                ).toLocaleDateString()}
                              </td>
                              <td>
                                <div
                                  className="attendance-bar"
                                  style={{
                                    width: "100%",
                                    height: "20px",
                                    backgroundColor: "#ecf0f1",
                                    borderRadius: "4px",
                                    overflow: "hidden",
                                  }}
                                >
                                  <div
                                    style={{
                                      width: `${summary.percentage}%`,
                                      height: "100%",
                                      backgroundColor: attendanceColor,
                                      transition: "width 0.3s ease",
                                    }}
                                  ></div>
                                </div>
                              </td>
                              <td className="text-center">{summary.total_records}</td>
                              <td className="text-center text-success">
                                {summary.present}
                              </td>
                              <td className="text-center text-danger">
                                {summary.absent}
                              </td>
                              <td className="text-center font-semibold">
                                <span
                                  style={{ color: attendanceColor }}
                                >
                                  {summary.percentage.toFixed(1)}%
                                </span>
                              </td>
                              <td className="text-center">
                                <button
                                  className="btn btn-danger btn-sm"
                                  onClick={() =>
                                    openDeleteModal(
                                      student.id,
                                      student.name
                                    )
                                  }
                                  title="Delete student"
                                >
                                  🗑️
                                </button>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}

              {filteredStudents.length > 0 && (
                <div className="table-footer">
                  <p>
                    Showing <strong>{filteredStudents.length}</strong> of{" "}
                    <strong>{students.length}</strong> students
                  </p>
                </div>
              )}
            </div>
          )}

          {/* ===== ATTENDANCE MONITORING TAB ===== */}
          {activeTab === "monitoring" && (
            <div className="tab-content monitoring-tab">
              {/* Loading State */}
              {attendanceLoading && (
                <div className="state-container loading-state">
                  <div className="spinner"></div>
                  <p>Loading attendance data...</p>
                </div>
              )}

              {/* Error State */}
              {attendanceError && (
                <div className="state-container error-state">
                  <p>⚠️ {attendanceError}</p>
                  <button
                    className="btn btn-secondary"
                    onClick={fetchAttendanceData}
                  >
                    Retry
                  </button>
                </div>
              )}

              {/* Attendance Content */}
              {!attendanceLoading && !attendanceError && attendanceData && (
                <div className="attendance-container">
                  <h2>📊 Real-Time Attendance Overview</h2>

                  {/* Quick Stats */}
                  <div className="quick-stats">
                    <div className="quick-stat-item">
                      <span className="label">Students with Records:</span>
                      <span className="value">
                        {attendanceData.students.filter(
                          (s) =>
                            s.attendance_summary.total_records > 0
                        ).length}
                      </span>
                    </div>
                    <div className="quick-stat-item">
                      <span className="label">Avg Attendance:</span>
                      <span className="value">
                        {(
                          attendanceData.students.reduce(
                            (sum, s) =>
                              sum + s.attendance_summary.percentage,
                            0
                          ) / attendanceData.students.length
                        ).toFixed(1)}
                        %
                      </span>
                    </div>
                  </div>

                  {/* Attendance Table */}
                  <div className="table-wrapper">
                    <table className="attendance-table">
                      <thead>
                        <tr>
                          <th>#</th>
                          <th>Name</th>
                          <th>Username</th>
                          <th>Total Records</th>
                          <th>Present</th>
                          <th>Absent</th>
                          <th>Attendance %</th>
                          <th>Last Attendance</th>
                        </tr>
                      </thead>
                      <tbody>
                        {attendanceData.students.map((student, index) => {
                          const {
                            percentage,
                            total_records,
                            present,
                            absent,
                          } = student.attendance_summary;
                          const attendanceColor =
                            percentage >= 80
                              ? "#27ae60"
                              : percentage >= 70
                              ? "#f39c12"
                              : "#e74c3c";

                          return (
                            <tr key={student.id}>
                              <td className="text-center">{index + 1}</td>
                              <td className="font-semibold">{student.name}</td>
                              <td>
                                <code className="username-code">
                                  {student.username}
                                </code>
                              </td>
                              <td className="text-center">{total_records}</td>
                              <td className="text-center text-success">
                                ✅ {present}
                              </td>
                              <td className="text-center text-danger">
                                ❌ {absent}
                              </td>
                              <td className="text-center">
                                <div
                                  style={{
                                    display: "flex",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    gap: "8px",
                                  }}
                                >
                                  <span
                                    style={{
                                      color: attendanceColor,
                                      fontWeight: "bold",
                                    }}
                                  >
                                    {percentage.toFixed(1)}%
                                  </span>
                                  <div
                                    style={{
                                      width: "100px",
                                      height: "6px",
                                      backgroundColor: "#ecf0f1",
                                      borderRadius: "3px",
                                      overflow: "hidden",
                                    }}
                                  >
                                    <div
                                      style={{
                                        width: `${percentage}%`,
                                        height: "100%",
                                        backgroundColor: attendanceColor,
                                      }}
                                    ></div>
                                  </div>
                                </div>
                              </td>
                              <td className="text-muted text-sm">
                                {student.last_attendance ? (
                                  <div>
                                    <div>
                                      {new Date(
                                        student.last_attendance.date
                                      ).toLocaleDateString()}
                                    </div>
                                    <div>
                                      {student.last_attendance.time.substring(
                                        0,
                                        5
                                      )}{" "}
                                      ({student.last_attendance.status})
                                    </div>
                                  </div>
                                ) : (
                                  <span className="text-muted">No record</span>
                                )}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* ===== ANALYTICS TAB ===== */}
          {activeTab === "analytics" && (
            <div className="tab-content analytics-tab">
              <AttendanceAnalytics />
            </div>
          )}
        </div>
      </main>

      {/* ===== DELETE CONFIRMATION MODAL ===== */}
      {deleteModal.isOpen && (
        <div className="modal-overlay" onClick={closeDeleteModal}>
          <div
            className="modal-content"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <h2>⚠️ Delete Student</h2>
              <button
                className="modal-close"
                onClick={closeDeleteModal}
              >
                ✕
              </button>
            </div>

            <div className="modal-body">
              <p>
                Are you sure you want to delete{" "}
                <strong>{deleteModal.studentName}</strong>?
              </p>
              <p className="warning-text">
                This action will delete the student and all their attendance
                records. This cannot be undone.
              </p>
            </div>

            <div className="modal-footer">
              <button
                className="btn btn-secondary"
                onClick={closeDeleteModal}
                disabled={deleteLoading}
              >
                Cancel
              </button>
              <button
                className="btn btn-danger"
                onClick={deleteStudent}
                disabled={deleteLoading}
              >
                {deleteLoading ? "Deleting..." : "🗑️ Delete"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default AdminDashboard;
