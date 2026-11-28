import os
import hmac
import secrets
import sqlite3
from pathlib import Path
from flask import Flask, abort, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "kunci-dev-warung-kita-ganti-saat-deploy")
DB = Path(__file__).resolve().parent / "toko.db"

# Daftar produk. Ubah sesuai kebutuhan Anda.
PRODUK = [
    {"id": 1, "nama": "Kopi Robusta 250 g", "harga": 45000, "ikon": "☕", "kategori": "Minuman", "info": "Sangrai medium, aroma pekat."},
    {"id": 2, "nama": "Gula Aren Cair", "harga": 28000, "ikon": "🍯", "kategori": "Makanan", "info": "Botol 500 ml, tanpa pengawet."},
    {"id": 3, "nama": "Keripik Pisang", "harga": 18000, "ikon": "🍌", "kategori": "Makanan", "info": "Renyah, rasa cokelat."},
    {"id": 4, "nama": "Teh Melati 100 g", "harga": 22000, "ikon": "🍵", "kategori": "Minuman", "info": "Daun teh pilihan, wangi melati."},
    {"id": 5, "nama": "Sambal Terasi", "harga": 25000, "ikon": "🌶️", "kategori": "Makanan", "info": "Pedas sedang, tahan 3 bulan."},
    {"id": 6, "nama": "Madu Hutan 500 ml", "harga": 65000, "ikon": "🐝", "kategori": "Minuman", "info": "Madu murni, tanpa campuran."},
]
PRODUK_BY_ID = {p["id"]: p for p in PRODUK}


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS pesanan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT, telepon TEXT, alamat TEXT, total INTEGER,
            dibuat TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS item_pesanan (
            pesanan_id INTEGER, nama_produk TEXT, harga INTEGER, jumlah INTEGER
        );
        """)


@app.template_filter("rupiah")
def rupiah(n):
    return "Rp" + f"{n:,.0f}".replace(",", ".")


def isi_keranjang():
    """Ubah isi session menjadi daftar item lengkap + total."""
    items, total = [], 0
    for pid, qty in session.get("keranjang", {}).items():
        p = PRODUK_BY_ID.get(int(pid))
        if p:
            qty = max(0, min(int(qty), 99))
            if qty == 0:
                continue
            sub = p["harga"] * qty
            items.append({**p, "jumlah": qty, "subtotal": sub})
            total += sub
    return items, total


@app.context_processor
def data_global():
    token = session.setdefault("csrf_token", secrets.token_hex(32))
    return {"jumlah_keranjang": sum(session.get("keranjang", {}).values()), "csrf_token": token}


@app.before_request
def cek_csrf():
    if request.method == "POST":
        token_form = request.form.get("csrf_token", "")
        token_session = session.get("csrf_token", "")
        if not token_session or not hmac.compare_digest(token_form, token_session):
            abort(400, description="Permintaan tidak valid. Muat ulang halaman lalu coba lagi.")


@app.route("/")
def beranda():
    return render_template("index.html", produk=PRODUK)


@app.route("/tambah/<int:pid>", methods=["POST"])
def tambah(pid):
    if pid in PRODUK_BY_ID:
        k = session.get("keranjang", {})
        k[str(pid)] = min(int(k.get(str(pid), 0)) + 1, 99)
        session["keranjang"] = k
        flash(f"{PRODUK_BY_ID[pid]['nama']} masuk ke keranjang.")
    return redirect(request.referrer or url_for("beranda"))


@app.route("/keranjang")
def keranjang():
    items, total = isi_keranjang()
    return render_template("keranjang.html", items=items, total=total)


@app.route("/ubah/<int:pid>", methods=["POST"])
def ubah(pid):
    k = session.get("keranjang", {})
    qty = request.form.get("jumlah", type=int, default=0)
    if pid not in PRODUK_BY_ID:
        flash("Produk tidak ditemukan.")
        return redirect(url_for("keranjang"))
    if qty is None or qty < 0:
        flash("Jumlah produk tidak valid.")
    elif qty > 0:
        k[str(pid)] = min(qty, 99)
    else:
        k.pop(str(pid), None)
    session["keranjang"] = k
    return redirect(url_for("keranjang"))


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, total = isi_keranjang()
    if not items:
        flash("Keranjang masih kosong.")
        return redirect(url_for("beranda"))
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        telepon = request.form.get("telepon", "").strip()
        alamat = request.form.get("alamat", "").strip()
        if not (nama and telepon and alamat) or len(nama) > 100 or len(telepon) > 20 or len(alamat) > 500:
            flash("Lengkapi nama, nomor telepon, dan alamat.")
            return render_template("checkout.html", items=items, total=total)
        with db() as con:
            cur = con.execute(
                "INSERT INTO pesanan (nama, telepon, alamat, total) VALUES (?,?,?,?)",
                (nama, telepon, alamat, total))
            for i in items:
                con.execute("INSERT INTO item_pesanan VALUES (?,?,?,?)",
                            (cur.lastrowid, i["nama"], i["harga"], i["jumlah"]))
        session.pop("keranjang", None)
        return redirect(url_for("selesai", oid=cur.lastrowid))
    return render_template("checkout.html", items=items, total=total)


@app.route("/pesanan/<int:oid>")
def selesai(oid):
    return render_template("selesai.html", oid=oid)


init_db()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
