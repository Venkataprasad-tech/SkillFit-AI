import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { adminLogin } from "../services/authService";
import { useAuth } from "../context/AuthContext";


const AdminLogin = () => {
  const navigate = useNavigate();

  const { login } = useAuth();

  const [form, setForm] = useState({
    email: "",
    password: "",
  });

  const [error, setError] = useState("");


  const handleChange = (event) => {
    setForm({
      ...form,
      [event.target.name]: event.target.value,
    });
  };


  const handleSubmit = async (event) => {
    event.preventDefault();

    setError("");

    try {
      const tokens = await adminLogin(form);

      login(tokens, "admin");

      navigate("/admin");
    } catch (error) {
      setError(
        error.response?.data?.detail ||
        "Admin login failed"
      );
    }
  };


  return (
    <div>
      <h1>Admin Login</h1>

      {error && <p>{error}</p>}

      <form onSubmit={handleSubmit}>

        <input
          name="email"
          type="email"
          placeholder="Admin Email"
          value={form.email}
          onChange={handleChange}
        />

        <input
          name="password"
          type="password"
          placeholder="Password"
          value={form.password}
          onChange={handleChange}
        />

        <button type="submit">
          Admin Login
        </button>

      </form>
    </div>
  );
};


export default AdminLogin;