import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, rupee } from "../api";
import { useCart } from "../context";

export default function Shop() {
  const [items, setItems] = useState([]), [cats, setCats] = useState([]), [q, setQ] = useState(""), [cat, setCat] = useState("");
  useEffect(() => { api("/categories/").then(setCats); }, []);
  useEffect(() => { const t = setTimeout(() => api(`/products/?q=${encodeURIComponent(q)}&category=${cat}`).then(d => setItems(d.results)), 250); return () => clearTimeout(t); }, [q, cat]);
  return (<div><h2>Marketplace</h2>
    <div className="bar"><input placeholder="Search products" value={q} onChange={e => setQ(e.target.value)} />
      <select value={cat} onChange={e => setCat(e.target.value)}><option value="">All categories</option>{cats.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
    <div className="grid">{items.map(p => <div className="card" key={p.id}><img src={p.image_url} alt="" /><h4><Link to={`/shop/${p.id}`}>{p.name}</Link></h4>
      <b>{rupee(p.price)}</b><div className="small">{p.vendor_name} · {p.category_name}</div><div className="small">{p.stock > 0 ? `${p.stock} in stock` : "Out of stock"}</div></div>)}
      {items.length === 0 && <p>No products found.</p>}</div></div>);
}

export function Product() {
  const { id } = useParams(), [p, setP] = useState(null), { add } = useCart(), nav = useNavigate();
  useEffect(() => { api(`/products/${id}/`).then(setP).catch(() => nav("/shop")); }, [id]);
  if (!p) return null;
  return (<div className="card"><img src={p.image_url} style={{ maxWidth: 360 }} alt="" /><h2>{p.name}</h2><p>{p.description}</p><h3>{rupee(p.price)}</h3>
    <div className="small">Sold by {p.vendor_name} · {p.category_name} · {p.stock} in stock</div><br />
    <button className="p" disabled={!p.stock} onClick={() => { add(p); nav("/cart"); }}>Add to cart</button></div>);
}
