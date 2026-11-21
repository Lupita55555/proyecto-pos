# modelos/historial.py - Consultas del Historial de ventas (tickets, devoluciones, cancelaciones)
from db.conexion import consultar, consultar_uno, ejecutar


def listar_tickets(fecha_iso, texto="", id_usuario=None):
    """Tickets cobrados (o cancelados) de un día. `texto`: folio exacto o parte del nombre del ticket."""
    sql = ("SELECT t.folio, t.nombre_ticket, t.fecha_hora, t.total, t.estado, u.nombre_real AS cajero, "
           "       COALESCE((SELECT SUM(d.cantidad) FROM Detalle_Ticket d WHERE d.folio = t.folio), 0) AS arts "
           "FROM Ticket t JOIN Usuarios u ON u.id_usuario = t.id_usuario "
           "WHERE date(t.fecha_hora) = ? AND t.estado IN ('PAGADO', 'CANCELADO') ")
    params = [fecha_iso]
    if id_usuario is not None:
        sql += "AND t.id_usuario = ? "
        params.append(id_usuario)
    texto = texto.strip()
    if texto:
        patron = "%" + texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        if texto.isdigit():
            sql += "AND (t.folio = ? OR t.nombre_ticket LIKE ? ESCAPE '\\') "
            params += [int(texto), patron]
        else:
            sql += "AND t.nombre_ticket LIKE ? ESCAPE '\\' "
            params.append(patron)
    sql += "ORDER BY t.folio DESC"
    return consultar(sql, tuple(params))


def listar_usuarios():
    return consultar("SELECT id_usuario, nombre_real FROM Usuarios ORDER BY nombre_real")


def devuelto_por_detalle(folio):
    """{id_detalle: cantidad_devuelta} de un ticket (ya viene en Detalle_Ticket; se deja por claridad)."""
    return {f["id_detalle"]: f["cantidad_devuelta"]
            for f in consultar("SELECT id_detalle, cantidad_devuelta FROM Detalle_Ticket WHERE folio = ?", (folio,))}


def estado_para_cancelar(folio):
    return consultar_uno(
        "SELECT t.folio, t.estado, tu.estado AS estado_turno, "
        "       COALESCE((SELECT SUM(d.cantidad_devuelta) FROM Detalle_Ticket d WHERE d.folio = t.folio), 0) AS devuelto "
        "FROM Ticket t JOIN Turnos tu ON tu.id_turno = t.id_turno WHERE t.folio = ?", (folio,))


def actualizar_notas(folio, notas):
    ejecutar("UPDATE Ticket SET notas = ? WHERE folio = ?", (notas or None, folio))


# ── Escritura (con conexión abierta: todo en una sola transacción) ────────────
def leer_estado_cancelacion(conn, folio):
    fila = conn.execute(
        "SELECT t.folio, t.estado, tu.estado AS estado_turno, "
        "       COALESCE((SELECT SUM(d.cantidad_devuelta) FROM Detalle_Ticket d WHERE d.folio = t.folio), 0) AS devuelto "
        "FROM Ticket t JOIN Turnos tu ON tu.id_turno = t.id_turno WHERE t.folio = ?", (folio,)).fetchone()
    return dict(fila) if fila else None


def marcar_cancelado(conn, folio, nota):
    """Devuelve True si la cancelación se aplicó (solo cancela tickets PAGADO)."""
    cur = conn.execute(
        "UPDATE Ticket SET estado = 'CANCELADO', "
        "       notas = CASE WHEN notas IS NULL OR notas = '' THEN ? ELSE notas || ' | ' || ? END "
        "WHERE folio = ? AND estado = 'PAGADO'", (nota, nota, folio))
    return cur.rowcount == 1


def leer_lineas(conn, folio):
    filas = conn.execute(
        "SELECT d.id_producto, d.cantidad, COALESCE(p.utiliza_inventario, 0) AS utiliza_inventario "
        "FROM Detalle_Ticket d LEFT JOIN Productos p ON p.id_producto = d.id_producto "
        "WHERE d.folio = ?", (folio,)).fetchall()
    return [dict(f) for f in filas]


def leer_detalle(conn, id_detalle):
    fila = conn.execute(
        "SELECT d.id_detalle, d.folio, d.id_producto, d.descripcion, d.precio_unitario, d.cantidad, "
        "       d.cantidad_devuelta, t.estado AS estado_ticket, p.tipo_venta, "
        "       COALESCE(p.utiliza_inventario, 0) AS utiliza_inventario "
        "FROM Detalle_Ticket d JOIN Ticket t ON t.folio = d.folio "
        "LEFT JOIN Productos p ON p.id_producto = d.id_producto WHERE d.id_detalle = ?",
        (id_detalle,)).fetchone()
    return dict(fila) if fila else None


def sumar_devuelto(conn, id_detalle, cantidad):
    conn.execute("UPDATE Detalle_Ticket SET cantidad_devuelta = round(cantidad_devuelta + ?, 2) "
                 "WHERE id_detalle = ?", (cantidad, id_detalle))


def insertar_devolucion(conn, id_detalle, cantidad, monto, id_usuario):
    conn.execute("INSERT INTO Devoluciones (id_detalle, cantidad, monto, id_usuario) VALUES (?, ?, ?, ?)",
                 (id_detalle, cantidad, monto, id_usuario))