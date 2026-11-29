# ============================================================

@app.route("/chatbox")
def chatbox():
    return render_template("chatmenu.html")


@app.route("/api/chat", methods=["POST"])
@limiter.limit("20 per minute")
def api_chat():
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return jsonify({
            "error": "La petición JSON no es válida."
        }), 400

    mensaje = datos.get("mensaje", "")

    if not isinstance(mensaje, str):
        return jsonify({
            "error": "El mensaje debe ser texto."
        }), 400

    mensaje = mensaje.strip()

    if not mensaje:
        return jsonify({"error": "El mensaje está vacío."}), 400

    if len(mensaje) > 4000:
        return jsonify({
            "error": "El mensaje supera el límite de 4000 caracteres."
        }), 400

    try:
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            instructions="""
Eres el asistente de ventas de una tienda llamada Linneo.
Linneo vende mariposas decorativas, insectos, minerales, fósiles,
esqueletos y productos relacionados con ciencias naturales.
Eslogan: "La gema oculta de la ciencia".

Ayuda a encontrar productos, resolver dudas, conocer el catálogo y facilitar
la compra. Sé amable, breve y natural.

No inventes precios, productos, disponibilidad ni características.
Si te preguntan por datos concretos del inventario y no se te han facilitado,
indica que deben consultar el catálogo o contactar con la tienda.
No afirmes haber realizado compras ni cambios en pedidos.
""",
            input=mensaje,
        )

        respuesta = (response.output_text or "").strip()

        if not respuesta:
            respuesta = (
                "No pude generar una respuesta. Inténtalo de nuevo."
            )

        return jsonify({"respuesta": respuesta})

    except Exception:
        app.logger.exception("Error del chatbot")
        return jsonify({
            "error": (
                "Ocurrió un error al procesar el mensaje. "
                "Inténtalo de nuevo."
            )
        }), 502


# ============================================================
# HERRAMIENTAS IA
# ============================================================

def herramienta_ia_buscarproductos(texto):
    return buscar_productos(str(texto or "").strip()[:200])


# ============================================================
# EJECUCIÓN
# ============================================================
def migrar_columnas_pedidos():
    conexion = sqlite3.connect(BASE_DATOS, timeout=20)

    try:
        columnas = {
            fila[1]
            for fila in conexion.execute(
                "PRAGMA table_info(pedidos)"
            ).fetchall()
        }

        if "descuento" not in columnas:
            conexion.execute("""
                ALTER TABLE pedidos
                ADD COLUMN descuento NUMERIC(10, 2) NOT NULL DEFAULT 0
            """)

        if "total" not in columnas:
            conexion.execute("""
                ALTER TABLE pedidos
                ADD COLUMN total NUMERIC(10, 2) NOT NULL DEFAULT 0
            """)

        conexion.commit()

    finally:
        conexion.close()
inicializar_base_datos()
migrar_columnas_pedidos()
migrar_usuarios_password()
migrar_descuento_pedidos()
crear_tabla_productos()
migrar_costos_historicos()
with app.app_context():
    migrar_metodo_pago_pedidos()

if __name__ == "__main__":
    modo_debug = os.getenv("FLASK_DEBUG", "false").lower() in {
        "1", "true", "yes", "on"
    }
    inicializar_base_datos()
    crear_tabla_productos()

    app.run(
