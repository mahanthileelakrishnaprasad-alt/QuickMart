import { useEffect, useState } from "react";
import { api, err, rupee } from "../api";
import { useAuth } from "../context";

const NEXT = { placed: ["confirmed", "cancelled"], confirmed: ["shipped", "cancelled"], shipped: ["delivered"], delivered: [], cancelled: [] };
const blank = { name: "", category: "", description: "", price: "", stock: 0, image_url: "", is_active: true };

export default function Vendor() {
  const { user } = useAuth(), [products, setProducts] = useState([]), [items, setItems] = useState([]), [cats, setCats] = useState([]);
  const [pend, setPend] = useState([]), [form, setForm] = useState(null), [msg, setMsg] = useState("");
  const load = () => { api("/products/?mine=1").then(d => setProducts(d.results)); api("/vendor/order-items/").then(d => setItems(d.results)); api("/settlements/pending/").then(setPend); };
  useEffect(() => { api("/categories/").then(setCats); if (user.vendor_status === "approved") load(); }, []);
  if (user.vendor_status !== "approved") return <p className="msg">Your seller account is <b>{user.vendor_status}</b>. An admin must approve it before you can sell.</p>;
  const save = async (e) => { e.preventDefault(); try { await api(form.id ? `/products/${form.id}/` : "/products/", { method: form.id ? "PUT" : "POST", body: form }); setForm(null); setMsg(""); load(); } catch (x) { setMsg(err(x)); } };
  const del = async (id) => { if (confirm("Delete product?")) { await api(`/products/${id}/`, { method: "DELETE" }).catch(x => setMsg(err(x))); load(); } };
  const setStatus = async (id, status) => { try { await api(`/vendor/order-items/${id}/`, { method: "PATCH", body: { status } }); load(); } catch (x) { setMsg(err(x)); } };
  const f = (k) => (e) => setForm({ ...form, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  return (<div><h2>{user.shop_name} — seller dashboard</h2>{msg && <p className="msg">{msg}</p>}
    <p>Pending payout: <b>{rupee(pend[0]?.amount || 0)}</b> <span className="small">(delivered orders, after commission)</span></p>
    <h3>Products <button onClick={() => setForm({ ...blank, category: cats[0]?.id })}>+ Add</button></h3>
    {form && <form className="card" onSubmit={save}><div className="bar"><input placeholder="Name" value={form.name} onChange={f("name")} required />
      <select value={form.category} onChange={f("category")}>{cats.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
      <input className="n" type="number" step="0.01" placeholder="Price" value={form.price} onChange={f("price")} required /><input className="n" type="number" min="0" placeholder="Stock" value={form.stock} onChange={f("stock")} />
      <input placeholder="Image URL" value={form.image_url} onChange={f("image_url")} /><label><input type="checkbox" checked={form.is_active} onChange={f("is_active")} /> Active</label></div>
      <textarea placeholder="Description" value={form.description} onChange={f("description")} style={{ width: "100%" }} /><button className="p">Save</button> <button type="button" onClick={() => setForm(null)}>Cancel</button></form>}
    <table><thead><tr><th>Name</th><th>Price</th><th>Stock</th><th>Active</th><th /></tr></thead><tbody>{products.map(p => <tr key={p.id}><td>{p.name}</td><td>{rupee(p.price)}</td><td>{p.stock}</td><td>{p.is_active ? "Yes" : "No"}</td>
      <td><button onClick={() => setForm({ ...p })}>Edit</button> <button onClick={() => del(p.id)}>Delete</button></td></tr>)}</tbody></table>
    <h3>Customer orders</h3><table><thead><tr><th>#</th><th>Customer</th><th>Item</th><th>Total</th><th>Your payout</th><th>Status</th></tr></thead><tbody>{items.map(i => <tr key={i.id}><td>{i.order}</td><td>{i.customer}</td><td>{i.product_name} × {i.quantity}</td>
      <td>{rupee(i.line_total)}</td><td>{rupee(i.vendor_payout)} <span className="small">(fee {rupee(i.commission_amount)})</span></td>
      <td><b>{i.status}</b> {NEXT[i.status].map(s => <button key={s} onClick={() => setStatus(i.id, s)}>→ {s}</button>)}</td></tr>)}</tbody></table></div>);
}
