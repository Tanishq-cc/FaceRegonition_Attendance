import React, { useState, useRef, useEffect } from "react";
import API from "../services/api";
import "./Dashboard.css";

function StudentDashboard({ student, onLogout }) {
  const [activeTab, setActiveTab] = useState("attendance");
  const [videoRef, setVideoRef] = useState(null);
  const [canvasRef, setCanvasRef] = useState(null);
  const [attendanceResult, setAttendanceResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [stream, setStream] = useState(null);
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const videoRefActual = useRef(null);
  const canvasRefActual = useRef(null);

  useEffect(() => {
    setVideoRef(videoRefActual);
    setCanvasRef(canvasRefActual);
    return () => {
      if (stream) {
        stream.getTracks().forEach((track) => track.stop());
      }
    };
  }, [stream]);

  const startCamera = async () => {
    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 } },
      });
      videoRefActual.current.srcObject = mediaStream;
      setStream(mediaStream);
    } catch (err) {
      console.error("Error accessing camera:", err);
      alert("Unable to access camera. Please check permissions.");
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      setStream(null);
    }
  };

  const markAttendance = async () => {
    setLoading(true);
    setAttendanceResult(null);

    try {
      const canvas = canvasRefActual.current;
      const video = videoRefActual.current;

      if (!video || !canvas) {
        alert("Camera not initialized");
        return;
      }

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;

      const ctx = canvas.getContext("2d");
      ctx.drawImage(video, 0, 0);

      const imageData = canvas.toDataURL("image/jpeg", 0.9);

      const res = await API.post("attendance/mark/", {
        student_id: student.id,
        image: imageData,
      });

      setAttendanceResult({
        status: res.data.status,
        confidence: res.data.confidence || 0,
        message: res.data.message || "",
      });
    } catch (err) {
      const errorData = err.response?.data || {};
      setAttendanceResult({
        status: "Error",
        confidence: 0,
        message:
          errorData.error ||
          errorData.message ||
          "Failed to mark attendance",
      });
    } finally {
      setLoading(false);
    }
  };

  const fetchHistory = async () => {
    setHistoryLoading(true);
    try {
      const res = await API.get(
        `attendance/student/${student.id}/history/`
      );
      setHistory(res.data);
    } catch (err) {
      console.error("Error fetching history:", err);
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === "history") {
      fetchHistory();
    }
  }, [activeTab]);

  return (
    <div className="dashboard-container">
      <header className="dashboard-header">
        <div className="header-content">
          <h1>Student Attendance System</h1>
          <div className="header-actions">
            <span className="user-info">👤 {student.name}</span>
            <button className="btn btn-danger" onClick={onLogout}>
              Logout
            </button>
          </div>
        </div>
      </header>

      <div className="dashboard-body">
        <div className="tabs">
          <button
            className={`tab ${activeTab === "attendance" ? "active" : ""}`}
            onClick={() => setActiveTab("attendance")}
          >
            📸 Mark Attendance
          </button>
          <button
            className={`tab ${activeTab === "history" ? "active" : ""}`}
            onClick={() => setActiveTab("history")}
          >
            📋 Attendance History
          </button>
        </div>

        <div className="tab-content">
          {activeTab === "attendance" && (
            <div className="attendance-section">
              <h2>Mark Attendance</h2>
              <p className="instructions">
                Click "Start Camera" to enable your webcam, then click "Mark Attendance"
                to record your presence.
              </p>

              <div className="camera-container">
                <video
                  ref={videoRefActual}
                  autoPlay
                  playsInline
                  width="480"
                  height="360"
                  className="video-feed"
                />
                <canvas
                  ref={canvasRefActual}
                  style={{ display: "none" }}
                />
              </div>

              <div className="camera-controls">
                {!stream ? (
                  <button
                    className="btn btn-primary"
                    onClick={startCamera}
                  >
                    📷 Start Camera
                  </button>
                ) : (
                  <>
                    <button
                      className="btn btn-success"
                      onClick={markAttendance}
                      disabled={loading}
                    >
                      {loading ? "Processing..." : "✓ Mark Attendance"}
                    </button>
                    <button
                      className="btn btn-secondary"
                      onClick={stopCamera}
                      disabled={loading}
                    >
                      Stop Camera
                    </button>
                  </>
                )}
              </div>

              {attendanceResult && (
                <div
                  className={`result-box ${attendanceResult.status.toLowerCase()}`}
                >
                  <h3>
                    {attendanceResult.status === "Present"
                      ? "✓ Present"
                      : attendanceResult.status === "Absent"
                      ? "✗ Absent"
                      : "⚠ Error"}
                  </h3>
                  <p className="result-message">{attendanceResult.message}</p>
                  {attendanceResult.confidence > 0 && (
                    <p className="result-confidence">
                      Confidence: {attendanceResult.confidence.toFixed(2)}%
                    </p>
                  )}
                </div>
              )}
            </div>
          )}

          {activeTab === "history" && (
            <div className="history-section">
              <h2>Attendance History</h2>

              {historyLoading ? (
                <p className="loading">Loading history...</p>
              ) : history.summary ? (
                <>
                  <div className="summary-stats">
                    <div className="stat-card">
                      <div className="stat-value">{history.summary.total_records}</div>
                      <div className="stat-label">Total Records</div>
                    </div>
                    <div className="stat-card">
                      <div className="stat-value">{history.summary.present}</div>
                      <div className="stat-label">Present</div>
                    </div>
                    <div className="stat-card">
                      <div className="stat-value">{history.summary.absent}</div>
                      <div className="stat-label">Absent</div>
                    </div>
                    <div className="stat-card">
                      <div className="stat-value">
                        {history.summary.attendance_percentage.toFixed(1)}%
                      </div>
                      <div className="stat-label">Attendance %</div>
                    </div>
                  </div>

                  <table className="attendance-table">
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Time</th>
                        <th>Status</th>
                        <th>Confidence</th>
                      </tr>
                    </thead>
                    <tbody>
                      {history.records && history.records.length > 0 ? (
                        history.records.map((record, idx) => (
                          <tr key={idx}>
                            <td>{record.date}</td>
                            <td>{record.time}</td>
                            <td className={`status-${record.status.toLowerCase()}`}>
                              {record.status}
                            </td>
                            <td>{record.confidence.toFixed(2)}%</td>
                          </tr>
                        ))
                      ) : (
                        <tr>
                          <td colSpan="4" className="no-records">
                            No attendance records yet
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </>
              ) : (
                <p className="no-records">No data available</p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default StudentDashboard;
