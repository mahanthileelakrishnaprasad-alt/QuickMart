import { useEffect, useState } from "react";
import { api, rupee } from "../api";
export default function Orders() {
  const [orders, setOrders] = useState([]);
  useEffect(() => { api("/orders/").then(d => setOrders(d.results)); }, []);
  return (<div><h2>Order history</h2>{orders.length === 0 && <p>No orders yet.</p>}
    {orders.map(o => <div className="card" key={o.id}><b>Order #{o.id}</b> · {new Date(o.created_at).toLocaleString()} · {rupee(o.total)} · {o.payment_method} ({o.payment_status})
      <div className="small">Ship to: {o.shipping_address}</div>
      <ul>{o.items.map(i => <li key={i.id}>{i.product_name} × {i.quantity} — {i.vendor_name} — <i>{i.status}</i></li>)}</ul></div>)}</div>);
}
