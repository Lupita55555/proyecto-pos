# modelos/ventas.py - Consultas SQL de Ticket, Detalle_Ticket y Pagos_Ticket
from db.conexion import consultar, consultar_uno


# ── Escritura (reciben una conexión abierta: todo se guarda en una sola transacción) ──
def estado_producto(conn, id_producto):
    fila = conn.execute(
        "SELECT descripcion, activo, utiliza_inventario, existencia_actual "
        "FROM Productos WHERE id_producto = ?", (id_producto,)).fetchone()
    return dict(fila) if fila else None


def descontar_existencia(conn, id_producto, cantidad):
    """Resta stock y devuelve la existencia resultante."""
    conn.execute(
        "UPDATE Productos SET existencia_actual = round(existencia_actual - ?, 2) "
        "WHERE id_producto = ?", (cantidad, id_producto))
    return conn.execute(
        "SELECT existencia_actual FROM Productos WHERE id_producto = ?", (id_producto,)).fetchone()[0]


def insertar_ticket(conn, nombre, id_usuario, id_turno, subtotal, iva, total, pago_con, cambio, notas):
    cur = conn.execute(
        "INSERT INTO Ticket (nombre_ticket, id_usuario, id_turno, subtotal, iva, total, "
        "pago_con, cambio, estado, notas) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PAGADO', ?)",
        (nombre, id_usuario, id_turno, subtotal, iva, total, pago_con, cambio, notas or None))
    return cur.lastrowid


def insertar_detalle(conn, folio, linea):
    conn.execute(
        "INSERT INTO Detalle_Ticket (folio, id_producto, descripcion, precio_unitario, "
        "precio_costo, cantidad, importe, aplica_iva) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (folio, linea["id_producto"], linea["descripcion"], linea["precio_unitario"],
         linea["precio_costo"], linea["cantidad"], linea["importe"], 1 if linea["aplica_iva"] else 0))


def insertar_pago(conn, folio, metodo, monto):
    conn.execute("INSERT INTO Pagos_Ticket (folio, metodo, monto) VALUES (?, ?, ?)",
                 (folio, metodo, monto))


# ── Lectura ───────────────────────────────────────────────────────────────────
def obtener_ticket(folio):
    return consultar_uno(
        "SELECT t.*, u.nombre_real AS cajero FROM Ticket t "
        "JOIN Usuarios u ON u.id_usuario = t.id_usuario WHERE t.folio = ?", (folio,))


def obtener_detalle(folio):
    return consultar("SELECT * FROM Detalle_Ticket WHERE folio = ? ORDER BY id_detalle", (folio,))


def obtener_pagos(folio):
    return consultar("SELECT metodo, monto FROM Pagos_Ticket WHERE folio = ? ORDER BY id_pago", (folio,))