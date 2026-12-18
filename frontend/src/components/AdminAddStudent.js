import React, { useState } from "react";
import API from "../services/api";

function AdminAddStudent() {
  const [form, setForm] = useState({
    username: "",
    password: "",
    name: "",
    email: "",
  });
  const [face, setFace] = useState(null);
  const [msg, setMsg] = useState("");

  const submit = async () => {
    const data = new FormData();
    Object.keys(form).forEach(k => data.append(k, form[k]));
    data.append("face_image", face);

    try {
      const res = await API.post(
        "students/admin/create-student/",
        data
      );
      setMsg(res.data.message);
    } catch (err) {
      setMsg(err.response.data.error || "Error");
    }
  };

  return (
    <div className="container">
      <h2>Add Student</h2>

      <input placeholder="Username"
        onChange={e => setForm({...form, username: e.target.value})} />

      <input type="password" placeholder="Password"
        onChange={e => setForm({...form, password: e.target.value})} />

      <input placeholder="Name"
        onChange={e => setForm({...form, name: e.target.value})} />

      <input placeholder="Email"
        onChange={e => setForm({...form, email: e.target.value})} />

      <input type="file"
        accept="image/*"
        onChange={e => setFace(e.target.files[0])} />

      <button onClick={submit}>Register Student</button>

      <p>{msg}</p>
    </div>
  );
}

export default AdminAddStudent;
