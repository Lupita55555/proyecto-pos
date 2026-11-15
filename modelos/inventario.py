# modelos/inventario.py - Movimientos de inventario (Kardex)


def registrar_movimiento(conn, id_producto, tipo, cantidad, saldo_despues, motivo,
                         id_usuario, folio_ticket=None):
    """Toda entrada o salida de stock deja rastro aquí. Recibe una conexión abierta
    para poder guardarse junto con el cambio de existencia (misma transacción)."""
    conn.execute(
        "INSERT INTO Movimientos_Inventario "
        "(id_producto, tipo, cantidad, saldo_despues, motivo, id_usuario, folio_ticket) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (id_producto, tipo, cantidad, saldo_despues, motivo, id_usuario, folio_ticket),
    )