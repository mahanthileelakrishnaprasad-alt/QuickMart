import { useEffect, useState } from "react";
import { api, err, rupee, timeAgo } from "../api";
import { useAuth } from "../context";

export default function Compare() {
  const [f, setF] = useState({ q: "", sort: "price_asc", in_stock: false, platform: "", min_price: "", max_price: "" });
  const [rows, setRows] = useState([]), [platforms, setPlatforms] = useState([]), [msg, setMsg] = useState(""), { user } = useAuth();
  const load = () => { const p = new URLSearchParams(); Object.entries(f).forEach(([k, v]) => v !== "" && v !== false && p.set(k, v === true ? "1" : v));
    api("/comparison/products/?" + p).then(d => { setRows(d.results); setMsg(""); }).catch(e => setMsg(err(e))); };
  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [f]);
  useEffect(() => { api("/comparison/platforms/").then(d => setPlatforms(d.results)); }, []);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const refresh = async () => { try { await api("/comparison/refresh/", { method: "POST" }); setMsg("Refresh started — data will update in a few seconds."); setTimeout(load, 6000); } catch (e) { setMsg(err(e)); } };
  return (<div>
    <h2>Compare grocery prices</h2>
    <div className="bar">
      <input placeholder="Search product e.g. milk" value={f.q} onChange={set("q")} />
      <select value={f.sort} onChange={set("sort")}><option value="price_asc">Price: low → high</option><option value="price_desc">Price: high → low</option><option value="name">Name</option></select>
      <select value={f.platform} onChange={set("platform")}><option value="">All platforms</option>{platforms.map(p => <option key={p.id} value={p.slug}>{p.name}</option>)}</select>
      <input className="n" type="number" placeholder="Min ₹" value={f.min_price} onChange={set("min_price")} /><input className="n" type="number" placeholder="Max ₹" value={f.max_price} onChange={set("max_price")} />
      <label><input type="checkbox" checked={f.in_stock} onChange={set("in_stock")} /> In stock only</label>
      {user?.role === "admin" && <button onClick={refresh}>Refresh prices</button>}
    </div>
    {msg && <p className="msg">{msg}</p>}
    {rows.length === 0 && <p>No products. {user?.role === "admin" ? "Click “Refresh prices”." : "Ask an admin to refresh prices (or run `python manage.py refresh_prices`)."}</p>}
    {rows.map(r => (<div className="card row" key={r.id}>
      <img src={r.image_url} width="64" height="64" alt="" /><div className="grow"><b>{r.name}</b><div>{r.prices.map(p => (
        <div key={p.platform} className={"chip" + (p.is_lowest ? " best" : "") + (p.available ? "" : " off")}>
          <b>{rupee(p.price)}</b>{p.discount_percent > 0 && <span className="tag">{p.discount_percent}% off</span>}{p.is_lowest && <span className="tag g">Lowest</span>}
          <div className="small">{p.platform} · {p.available ? "In stock" : "Unavailable"}{p.delivery_minutes ? ` · ${p.delivery_minutes} min` : ""}</div>
          <div className="small">Updated {timeAgo(p.updated_at)}</div></div>))}</div></div></div>))}
  </div>);
}
