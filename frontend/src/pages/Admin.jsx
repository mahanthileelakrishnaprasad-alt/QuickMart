import { useEffect, useState } from "react";
import { api, err, rupee } from "../api";

export default function Admin() {
  const [tab, setTab] = useState("vendors"), [data, setData] = useState({ vendors: [], products: [], categories: [], orders: [], pending: [], settlements: [] }), [msg, setMsg] = useState(""), [cat, setCat] = useState("");
  const load = async () => { const g = (p) => api(p).then(d => d.results ?? d);
    const [vendors, products, categories, orders, pending, settlements] = await Promise.all([g("/vendors/"), g("/products/?all=1"), g("/categories/"), g("/orders/"), g("/settlements/pending/"), g("/settlements/")]);
    setData({ vendors, products, categories, orders, pending, settlements }); };
  useEffect(() => { load(); }, []);
  const act = async (fn) => { try { await fn(); setMsg(""); load(); } catch (e) { setMsg(err(e)); } };
  const d = data;
  return (<div><h2>Admin panel</h2><div className="bar">{["vendors", "products", "categories", "orders", "settlements"].map(t => <button key={t} className={tab === t ? "p" : ""} onClick={() => setTab(t)}>{t}</button>)}</div>
    {msg && <p className="msg">{msg}</p>}
    {tab === "vendors" && <table><thead><tr><th>Shop</th><th>User</th><th>Status</th><th>Commission %</th><th /></tr></thead><tbody>{d.vendors.map(v => <tr key={v.id}><td>{v.shop_name}</td><td>{v.username}</td><td><b>{v.status}</b></td>
      <td><input className="n" type="number" defaultValue={v.commission_rate} onBlur={e => e.target.value !== String(v.commission_rate) && act(() => api(`/vendors/${v.id}/`, { method: "PATCH", body: { commission_rate: e.target.value } }))} /></td>
      <td><button onClick={() => act(() => api(`/vendors/${v.id}/approve/`, { method: "POST" }))}>Approve</button> <button onClick={() => act(() => api(`/vendors/${v.id}/reject/`, { method: "POST" }))}>Reject</button></td></tr>)}</tbody></table>}
    {tab === "products" && <table><thead><tr><th>Name</th><th>Vendor</th><th>Category</th><th>Price</th><th>Stock</th><th>Active</th><th /></tr></thead><tbody>{d.products.map(p => <tr key={p.id}><td>{p.name}</td><td>{p.vendor_name}</td><td>{p.category_name}</td><td>{rupee(p.price)}</td><td>{p.stock}</td><td>{p.is_active ? "Yes" : "No"}</td>
      <td><button onClick={() => act(() => api(`/products/${p.id}/`, { method: "PATCH", body: { is_active: !p.is_active } }))}>{p.is_active ? "Deactivate" : "Activate"}</button> <button onClick={() => confirm("Delete?") && act(() => api(`/products/${p.id}/`, { method: "DELETE" }))}>Delete</button></td></tr>)}</tbody></table>}
    {tab === "categories" && <div><div className="bar"><input placeholder="New category" value={cat} onChange={e => setCat(e.target.value)} /><button className="p" onClick={() => act(async () => { await api("/categories/", { method: "POST", body: { name: cat } }); setCat(""); })}>Add</button></div>
      <ul>{d.categories.map(c => <li key={c.id}>{c.name} <button onClick={() => act(() => api(`/categories/${c.id}/`, { method: "DELETE" }))}>Delete</button></li>)}</ul></div>}
    {tab === "orders" && d.orders.map(o => <div className="card" key={o.id}><b>#{o.id}</b> {o.customer} · {rupee(o.total)} · {o.payment_method}/{o.payment_status}<ul>{o.items.map(i => <li key={i.id}>{i.product_name} × {i.quantity} — {i.vendor_name} — {i.status} — commission {rupee(i.commission_amount)}</li>)}</ul></div>)}
    {tab === "settlements" && <div><h3>Pending payouts</h3>{d.pending.length === 0 ? <p>Nothing to settle (only delivered orders are settled).</p> : <ul>{d.pending.map(p => <li key={p.vendor}>{p.vendor_name}: {rupee(p.amount)} ({p.items} items)</li>)}</ul>}
      <button className="p" disabled={!d.pending.length} onClick={() => act(() => api("/settlements/run/", { method: "POST" }))}>Run settlement</button>
      <h3>History</h3><ul>{d.settlements.map(s => <li key={s.id}>#{s.id} {s.vendor_name} — {rupee(s.amount)} — {new Date(s.created_at).toLocaleString()}</li>)}</ul></div>}</div>);
}
