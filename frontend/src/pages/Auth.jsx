import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, err } from "../api";
import { useAuth } from "../context";

function AuthForm({ mode }) {
  const [f, setF] = useState({ username: "", email: "", password: "", role: "customer", shop_name: "" }), [msg, setMsg] = useState(""), { login } = useAuth(), nav = useNavigate();
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const submit = async (e) => { e.preventDefault();
    try { const d = await api(`/auth/${mode}/`, { method: "POST", body: mode === "login" ? { username: f.username, password: f.password } : f }); login(d); nav(d.user.role === "vendor" ? "/vendor" : d.user.role === "admin" ? "/admin" : "/shop"); }
    catch (x) { setMsg(err(x)); } };
  return (<form className="card auth" onSubmit={submit}><h2>{mode === "login" ? "Login" : "Register"}</h2>
    <input placeholder="Username" value={f.username} onChange={set("username")} required />
    {mode === "register" && <input placeholder="Email" type="email" value={f.email} onChange={set("email")} />}
    <input placeholder="Password" type="password" value={f.password} onChange={set("password")} required />
    {mode === "register" && <><select value={f.role} onChange={set("role")}><option value="customer">I want to buy</option><option value="vendor">I want to sell</option></select>
      {f.role === "vendor" && <input placeholder="Shop name" value={f.shop_name} onChange={set("shop_name")} required />}</>}
    {msg && <p className="msg">{msg}</p>}<button className="p">{mode === "login" ? "Login" : "Create account"}</button>
    <p className="small">{mode === "login" ? <>No account? <Link to="/register">Register</Link></> : <>Have an account? <Link to="/login">Login</Link></>}</p></form>);
}
export const Login = () => <AuthForm mode="login" />, Register = () => <AuthForm mode="register" />;
