import { Link, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { useAuth, useCart } from "./context";
import Compare from "./pages/Compare";
import Shop, { Product } from "./pages/Shop";
import Cart from "./pages/Cart";
import Orders from "./pages/Orders";
import { Login, Register } from "./pages/Auth";
import Vendor from "./pages/Vendor";
import Admin from "./pages/Admin";

const Guard = ({ role, children }) => { const { user } = useAuth(); return !user ? <Navigate to="/login" /> : role && user.role !== role ? <Navigate to="/" /> : children; };

export default function App() {
  const { user, logout } = useAuth(), { cart } = useCart(), nav = useNavigate();
  return (<>
    <nav><b>QuickMart</b><Link to="/">Compare prices</Link><Link to="/shop">Marketplace</Link><Link to="/cart">Cart ({cart.reduce((n, i) => n + i.qty, 0)})</Link>
      {user && <Link to="/orders">My orders</Link>}{user?.role === "vendor" && <Link to="/vendor">Seller dashboard</Link>}{user?.role === "admin" && <Link to="/admin">Admin</Link>}
      <span className="sp" />{user ? <><span>{user.username} ({user.role})</span><button onClick={() => { logout(); nav("/"); }}>Logout</button></> : <><Link to="/login">Login</Link><Link to="/register">Register</Link></>}</nav>
    <main><Routes>
      <Route path="/" element={<Compare />} /><Route path="/shop" element={<Shop />} /><Route path="/shop/:id" element={<Product />} />
      <Route path="/cart" element={<Cart />} /><Route path="/orders" element={<Guard><Orders /></Guard>} />
      <Route path="/login" element={<Login />} /><Route path="/register" element={<Register />} />
      <Route path="/vendor" element={<Guard role="vendor"><Vendor /></Guard>} /><Route path="/admin" element={<Guard role="admin"><Admin /></Guard>} />
    </Routes></main></>);
}
