"""E-Ticaret Mini Platformu — Flask + SQLite.
Ürün kataloğu, oturum tabanlı sepet, ödeme simülasyonu.
"""
import os
import sqlite3, os
from flask import Flask, request, redirect, url_for, render_template_string, session, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "shop-demo")
DB = os.path.join(os.path.dirname(__file__), "shop.db")

SEED = [
    ("Kablosuz Kulaklık", "Elektronik", 899.90, "🎧"),
    ("Mekanik Klavye", "Elektronik", 1299.00, "⌨️"),
    ("Kahve Makinesi", "Ev", 2499.50, "☕"),
    ("Spor Ayakkabı", "Giyim", 1599.00, "👟"),
    ("Sırt Çantası", "Aksesuar", 749.90, "🎒"),
    ("Akıllı Saat", "Elektronik", 3199.00, "⌚"),
    ("Yoga Matı", "Spor", 399.00, "🧘"),
    ("Masa Lambası", "Ev", 549.90, "💡"),
]


def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c


def init():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, category TEXT, price REAL, emoji TEXT)""")
        if not c.execute("SELECT 1 FROM products LIMIT 1").fetchone():
            c.executemany("INSERT INTO products(name,category,price,emoji) VALUES(?,?,?,?)", SEED)


BASE = """<!doctype html><html lang=tr><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>{{t}}</title><style>
body{font-family:system-ui,sans-serif;max-width:900px;margin:0 auto;padding:1rem;color:#0f172a}
header{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #e2e8f0;padding-bottom:.6rem}
a{color:#0891b2;text-decoration:none}.cart-link{background:#0891b2;color:#fff;padding:.4rem .8rem;border-radius:8px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:1rem;margin-top:1rem}
.card{border:1px solid #e2e8f0;border-radius:12px;padding:1rem;text-align:center}
.emoji{font-size:3rem}.price{color:#059669;font-weight:700;font-size:1.2rem}
button{background:#0891b2;color:#fff;border:0;padding:.5rem 1rem;border-radius:8px;cursor:pointer}
.cat{font-size:.8rem;color:#64748b}.flash{background:#dcfce7;padding:.6rem;border-radius:6px;margin:.5rem 0}
table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid #e2e8f0;padding:.6rem;text-align:left}
.filters a{margin-right:.6rem}</style></head><body>
<header><h1><a href="/">🛒 MiniShop</a></h1><a class=cart-link href="/cart">Sepet ({{count}})</a></header>
{% with m=get_flashed_messages() %}{% for x in m %}<div class=flash>{{x}}</div>{% endfor %}{% endwith %}
{{body|safe}}</body></html>"""


def cart_count():
    return sum(session.get("cart", {}).values())


@app.route("/")
def index():
    cat = request.args.get("cat", "")
    with db() as c:
        cats = [r["category"] for r in c.execute("SELECT DISTINCT category FROM products")]
        sql = "SELECT * FROM products" + (" WHERE category=?" if cat else "") + " ORDER BY name"
        prods = c.execute(sql, (cat,) if cat else ()).fetchall()
    body = '<p class=filters>Kategori: <a href="/">tümü</a> ' + \
        " ".join(f'· <a href="/?cat={x}">{x}</a>' for x in cats) + "</p><div class=grid>"
    for p in prods:
        body += f"""<div class=card><div class=emoji>{p['emoji']}</div><h3>{p['name']}</h3>
        <div class=cat>{p['category']}</div><div class=price>{p['price']:.2f} ₺</div>
        <form method=post action="/add/{p['id']}"><button>Sepete Ekle</button></form></div>"""
    body += "</div>"
    return render_template_string(BASE, t="MiniShop", body=body, count=cart_count())


@app.route("/add/<int:pid>", methods=["POST"])
def add(pid):
    cart = session.setdefault("cart", {})
    cart[str(pid)] = cart.get(str(pid), 0) + 1
    session.modified = True
    flash("Ürün sepete eklendi.")
    return redirect(request.referrer or url_for("index"))


@app.route("/cart")
def cart():
    cart = session.get("cart", {})
    if not cart:
        return render_template_string(BASE, t="Sepet", body="<p>Sepet boş.</p>", count=0)
    with db() as c:
        rows = c.execute(f"SELECT * FROM products WHERE id IN ({','.join('?'*len(cart))})",
                         list(cart)).fetchall()
    body = '<h2>Sepet</h2><table><tr><th>Ürün</th><th>Adet</th><th>Fiyat</th><th>Ara Toplam</th><th></th></tr>'
    total = 0
    for p in rows:
        q = cart[str(p["id"])]; sub = q * p["price"]; total += sub
        body += f"""<tr><td>{p['emoji']} {p['name']}</td><td>{q}</td><td>{p['price']:.2f}</td>
        <td>{sub:.2f} ₺</td><td><a href="/remove/{p['id']}">çıkar</a></td></tr>"""
    body += f"""<tr><td colspan=3><b>Toplam</b></td><td colspan=2><b>{total:.2f} ₺</b></td></tr></table>
    <form method=post action="/checkout"><button>Ödemeyi Tamamla</button></form>"""
    return render_template_string(BASE, t="Sepet", body=body, count=cart_count())


@app.route("/remove/<int:pid>")
def remove(pid):
    cart = session.get("cart", {}); cart.pop(str(pid), None); session.modified = True
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["POST"])
def checkout():
    session.pop("cart", None)
    body = "<h2>✅ Siparişiniz alındı!</h2><p>(ödeme simülasyonu) Teşekkürler.</p><a href='/'>Alışverişe dön</a>"
    return render_template_string(BASE, t="Tamam", body=body, count=0)



# --- hardened ---
@app.errorhandler(404)
def _err_404(e):
    return "404 - Sayfa bulunamadı", 404


@app.errorhandler(500)
def _err_500(e):
    return "500 - Sunucu hatası", 500


if __name__ == "__main__":
    init()
    port = int(os.environ.get("PORT", "5000"))
    host = os.environ.get("HOST", "127.0.0.1")
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug)
