import React, { useEffect, useState } from "react";
import API from "../services/api";

function AttendanceReport() {
  const [records, setRecords] = useState([]);

  useEffect(() => {
    API.get("attendance/report/")
      .then((res) => setRecords(res.data));
  }, []);

  return (
    <div className="container">
      <h2>Attendance Report</h2>

      <table border="1">
        <thead>
          <tr>
            <th>Student ID</th>
            <th>Date</th>
            <th>Time</th>
            <th>Status</th>
            <th>Confidence</th>
          </tr>
        </thead>

        <tbody>
          {records.map((r) => (
            <tr key={r.id}>
              <td>{r.student}</td>
              <td>{r.date}</td>
              <td>{r.time}</td>
              <td>{r.status}</td>
              <td>{r.confidence}%</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default AttendanceReport;
