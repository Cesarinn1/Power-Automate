import hashlib
import os
from datetime import datetime
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for

from database import generar_folio, get_connection, init_db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-insegura")

init_db()


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/")
def index():
    return redirect(url_for("pedidos"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = get_connection()
        user = conn.execute(
            "SELECT * FROM usuarios WHERE username = ? AND password = ?",
            (username, hash_password(password)),
        ).fetchone()
        conn.close()

        if user:
            session["username"] = user["username"]
            session["nombre"] = user["nombre"]
            return redirect(url_for("pedidos"))
        else:
            error = "Usuario o contraseña incorrectos."

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/pedidos")
@login_required
def pedidos():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM pedidos ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("pedidos.html", pedidos=rows, usuario=session["nombre"])


@app.route("/pedidos/nuevo", methods=["GET", "POST"])
@login_required
def nuevo_pedido():
    errores = []
    folio_generado = None

    if request.method == "POST":
        cliente = request.form.get("cliente", "").strip()
        rfc_cliente = request.form.get("rfc_cliente", "").strip().upper()
        tipo_servicio = request.form.get("tipo_servicio", "").strip()
        origen = request.form.get("origen", "").strip()
        destino = request.form.get("destino", "").strip()
        incoterm = request.form.get("incoterm", "").strip().upper()
        monto_str = request.form.get("monto", "").strip()
        moneda = request.form.get("moneda", "MXN").strip()

        if not cliente:
            errores.append("El campo Cliente es obligatorio.")
        if not rfc_cliente:
            errores.append("El campo RFC es obligatorio.")
        if not tipo_servicio:
            errores.append("Seleccione el tipo de servicio.")
        if not origen:
            errores.append("El campo Origen es obligatorio.")
        if not destino:
            errores.append("El campo Destino es obligatorio.")
        if not incoterm:
            errores.append("El campo Incoterm es obligatorio.")

        monto = None
        if not monto_str:
            errores.append("El campo Monto es obligatorio.")
        else:
            try:
                monto = float(monto_str.replace(",", ""))
                if monto <= 0:
                    errores.append("El monto debe ser mayor a cero.")
            except ValueError:
                errores.append("El monto debe ser un número válido.")

        if not errores:
            conn = get_connection()
            folio = generar_folio(conn)
            conn.execute(
                """INSERT INTO pedidos
                   (folio, cliente, rfc_cliente, tipo_servicio, origen, destino,
                    incoterm, monto, moneda, estatus, capturado_por)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Registrado', ?)""",
                (folio, cliente, rfc_cliente, tipo_servicio, origen, destino,
                 incoterm, monto, moneda, session["username"]),
            )
            conn.commit()
            conn.close()
            folio_generado = folio

    return render_template(
        "nuevo_pedido.html",
        errores=errores,
        folio_generado=folio_generado,
        usuario=session["nombre"],
        form=request.form if request.method == "POST" else {},
    )


@app.route("/pedidos/<folio>")
@login_required
def detalle_pedido(folio):
    conn = get_connection()
    pedido = conn.execute("SELECT * FROM pedidos WHERE folio = ?", (folio,)).fetchone()
    conn.close()
    if not pedido:
        flash("Pedido no encontrado.")
        return redirect(url_for("pedidos"))
    return render_template("detalle_pedido.html", pedido=pedido, usuario=session["nombre"])


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8001))
    app.run(host="0.0.0.0", port=port, debug=False)
