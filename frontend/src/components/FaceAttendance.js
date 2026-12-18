import React, { useRef, useEffect, useState } from "react";
import API from "../services/api";

function FaceAttendance({ student }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [result, setResult] = useState("");

  useEffect(() => {
    navigator.mediaDevices.getUserMedia({ video: true })
      .then(stream => {
        videoRef.current.srcObject = stream;
      });
  }, []);

  const markAttendance = async () => {
    const canvas = canvasRef.current;
    const video = videoRef.current;

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0);

    const imageData = canvas.toDataURL("image/jpeg");

    const res = await API.post("attendance/mark/", {
      student_id: student.student_id,
      image: imageData
    });

    setResult(
      `${res.data.status} (Confidence: ${res.data.confidence || 0}%)`
    );
  };

  return (
    <div className="container">
      <h2>Welcome, {student.name}</h2>

      <video ref={videoRef} autoPlay width="400" />
      <canvas ref={canvasRef} style={{ display: "none" }} />

      <br />
      <button onClick={markAttendance}>
        Mark Attendance
      </button>

      <h3>{result}</h3>
    </div>
  );
}

export default FaceAttendance;
