import React, { useEffect, useRef, useState } from "react";
import API from "../services/api";

function FaceCapture() {
  const videoRef = useRef(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    navigator.mediaDevices
      .getUserMedia({ video: true })
      .then((stream) => {
        videoRef.current.srcObject = stream;
      });
  }, []);

  const markAttendance = async () => {
    const res = await API.post("attendance/mark/");
    setMessage(res.data.message || res.data.error);
  };

  return (
    <div className="container">
      <h2>Face Recognition Attendance</h2>

      <video ref={videoRef} autoPlay width="400" />

      <br />
      <button onClick={markAttendance}>Mark Attendance</button>

      <p>{message}</p>
    </div>
  );
}

export default FaceCapture;
