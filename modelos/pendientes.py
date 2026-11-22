# modelos/pendientes.py - Consultas SQL de las ventas pendientes (F6)
from db.conexion import consultar, consultar_uno


# ── Escritura (reciben una conexión abierta: se usan dentro de transaccion()) ─
def insertar(conn, id_usuario, id_turno, nombre, referencia, notas, lineas):
    cur = conn.execute(
        "INSERT INTO Ticket_Pendiente (id_usuario, id_turno, nombre_ticket, referencia, notas) "
        "VALUES (?, ?, ?, ?, ?)", (id_usuario, id_turno, nombre, referencia or None, notas or None))
    id_pendiente = cur.lastrowid
    for l in lineas:
        conn.execute(
            "INSERT INTO Detalle_Pendiente (id_pendiente, id_producto, descripcion, cantidad, "
            "precio_unitario, importe, mayoreo) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (id_pendiente, l["id_producto"], l["descripcion"], l["cantidad"],
             l["precio_unitario"], l["importe"], 1 if l["mayoreo"] else 0))
    return id_pendiente


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM Ticket_Pendiente").fetchone()[0]


def eliminar(conn, id_pendiente):
    """Borra el pendiente y su detalle. Devuelve True si existía."""
    conn.execute("DELETE FROM Detalle_Pendiente WHERE id_pendiente = ?", (id_pendiente,))
    cur = conn.execute("DELETE FROM Ticket_Pendiente WHERE id_pendiente = ?", (id_pendiente,))
    return cur.rowcount == 1


def eliminar_de_turno(conn, id_turno):
    """Borra todos los pendientes de un turno (al cerrarlo). Devuelve cuántos eran."""
    conn.execute("DELETE FROM Detalle_Pendiente WHERE id_pendiente IN "
                 "(SELECT id_pendiente FROM Ticket_Pendiente WHERE id_turno = ?)", (id_turno,))
    cur = conn.execute("DELETE FROM Ticket_Pendiente WHERE id_turno = ?", (id_turno,))
    return cur.rowcount


# ── Lectura ───────────────────────────────────────────────────────────────────
def contar_total():
    return consultar_uno("SELECT COUNT(*) AS n FROM Ticket_Pendiente")["n"]


def contar_de_turno(id_turno):
    return consultar_uno("SELECT COUNT(*) AS n FROM Ticket_Pendiente WHERE id_turno = ?",
                         (id_turno,))["n"]


def listar():
    return consultar(
        "SELECT p.id_pendiente, p.fecha_hora, p.nombre_ticket, p.referencia, "
        "       u.nombre_real AS cajero, "
        "       COALESCE((SELECT SUM(d.cantidad) FROM Detalle_Pendiente d "
        "                 WHERE d.id_pendiente = p.id_pendiente), 0) AS arts, "
        "       COALESCE((SELECT SUM(d.importe) FROM Detalle_Pendiente d "
        "                 WHERE d.id_pendiente = p.id_pendiente), 0) AS total "
        "FROM Ticket_Pendiente p JOIN Usuarios u ON u.id_usuario = p.id_usuario "
        "ORDER BY p.id_pendiente")


def lineas(id_pendiente):
    return consultar("SELECT * FROM Detalle_Pendiente WHERE id_pendiente = ? ORDER BY id_detalle_pend",
                     (id_pendiente,))


def leer(id_pendiente):
    """Encabezado + 'lineas', o None si ya no existe."""
    cab = consultar_uno("SELECT * FROM Ticket_Pendiente WHERE id_pendiente = ?", (id_pendiente,))
    if cab is None:
        return None
    cab["lineas"] = lineas(id_pendiente)
    return cab
