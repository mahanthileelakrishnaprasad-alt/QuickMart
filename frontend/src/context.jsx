import { createContext, useContext, useEffect, useState } from "react";
import { api } from "./api";
const AuthCtx = createContext(), CartCtx = createContext();
export const useAuth = () => useContext(AuthCtx), useCart = () => useContext(CartCtx);

export function Providers({ children }) {
  const [user, setUser] = useState(null);
  const [cart, setCart] = useState(() => JSON.parse(localStorage.getItem("cart") || "[]"));
  useEffect(() => { if (localStorage.getItem("token")) api("/auth/me/").then(setUser).catch(() => localStorage.removeItem("token")); }, []);
  useEffect(() => localStorage.setItem("cart", JSON.stringify(cart)), [cart]);
  const login = (d) => { localStorage.setItem("token", d.token); setUser(d.user); };
  const logout = () => { localStorage.removeItem("token"); setUser(null); };
  const add = (p) => setCart((c) => c.some(i => i.id === p.id) ? c.map(i => i.id === p.id ? { ...i, qty: Math.min(i.qty + 1, p.stock) } : i) : [...c, { ...p, qty: 1 }]);
  const setQty = (id, qty) => setCart((c) => c.map(i => i.id === id ? { ...i, qty: Math.max(1, qty) } : i));
  const remove = (id) => setCart((c) => c.filter(i => i.id !== id));
  return <AuthCtx.Provider value={{ user, login, logout }}><CartCtx.Provider value={{ cart, add, setQty, remove, clear: () => setCart([]) }}>{children}</CartCtx.Provider></AuthCtx.Provider>;
}
