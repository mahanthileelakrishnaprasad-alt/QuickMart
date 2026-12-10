import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, err, rupee } from "../api";
import { useAuth, useCart } from "../context";

export default function Cart() {
  const { cart, setQty, remove, clear } = useCart(), { user } = useAuth(), nav = useNavigate();
  const [address, setAddress] = useState(""), [method, setMethod] = useState("card"), [msg, setMsg] = useState("");
  const total = cart.reduce((s, i) => s + i.price * i.qty, 0);
  const place = async () => {
    try { await api("/orders/", { method: "POST", body: { items: cart.map(i => ({ product: i.id, quantity: i.qty })), shipping_address: address, payment_method: method } }); clear(); nav("/orders"); }
    catch (e) { setMsg(err(e)); }
  };
  if (!cart.length) return <p>Your cart is empty. <Link to="/shop">Browse products</Link></p>;
  return (<div><h2>Cart</h2>
    {cart.map(i => <div className="card row" key={i.id}><div className="grow"><b>{i.name}</b><div className="small">{i.vendor_name}</div></div>
      <input className="n" type="number" min="1" max={i.stock} value={i.qty} onChange={e => setQty(i.id, +e.target.value)} /><b>{rupee(i.price * i.qty)}</b><button onClick={() => remove(i.id)}>Remove</button></div>)}
    <h3>Total {rupee(total)}</h3>
    {!user ? <p><Link to="/login">Login</Link> to check out.</p> : <div className="card"><h4>Checkout</h4>
      <input style={{ width: "100%" }} placeholder="Shipping address" value={address} onChange={e => setAddress(e.target.value)} />
      <p><label><input type="radio" checked={method === "card"} onChange={() => setMethod("card")} /> Card (mock, paid)</label>{" "}<label><input type="radio" checked={method === "cod"} onChange={() => setMethod("cod")} /> Cash on delivery</label></p>
      {msg && <p className="msg">{msg}</p>}<button className="p" disabled={!address} onClick={place}>Place order</button></div>}</div>);
}
