# modelos/efectivo.py - Consultas SQL de Entradas/Salidas de efectivo (F7 / F8)


def insertar_movimiento(conn, id_turno, tipo, monto, concepto, id_usuario):
    """Inserta dentro de una transacción abierta. Devuelve el id del movimiento."""
    cur = conn.execute(
        "INSERT INTO Movimientos_Efectivo (id_turno, tipo, monto, concepto, id_usuario) "
        "VALUES (?, ?, ?, ?, ?)",
        (id_turno, tipo, monto, concepto, id_usuario))
    return cur.lastrowid
