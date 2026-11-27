# modelos/corte.py - Consultas SQL del Corte de caja
from db.conexion import consultar, consultar_uno, ejecutar


def _marcas(ids):
    return ",".join("?" * len(ids))


def obtener_turno_con_usuario(id_turno):
    return consultar_uno(
        "SELECT t.*, u.nombre_real FROM Turnos t JOIN Usuarios u ON u.id_usuario = t.id_usuario "
        "WHERE t.id_turno = ?", (id_turno,))


def turnos_del_dia(id_caja):
    """Todos los turnos (abiertos y cerrados) que iniciaron HOY en la caja."""
    return consultar(
        "SELECT t.*, u.nombre_real FROM Turnos t JOIN Usuarios u ON u.id_usuario = t.id_usuario "
        "WHERE t.id_caja = ? AND date(t.fecha_inicio) = date('now','localtime') "
        "ORDER BY t.fecha_inicio", (id_caja,))


def ventas_por_metodo(ids):
    """{'EFECTIVO': x, 'TARJETA': y, 'TRANSFERENCIA': z} de tickets PAGADOS (efectivo ya neto)."""
    if not ids:
        return {}
    filas = consultar(
        "SELECT p.metodo, COALESCE(SUM(p.monto), 0) AS monto FROM Pagos_Ticket p "
        "JOIN Ticket t ON t.folio = p.folio "
        f"WHERE t.id_turno IN ({_marcas(ids)}) AND t.estado = 'PAGADO' GROUP BY p.metodo", ids)
    return {f["metodo"]: f["monto"] for f in filas}


def totales_ticket(ids):
    if not ids:
        return {"ventas": 0, "iva": 0, "tickets": 0}
    return consultar_uno(
        "SELECT COALESCE(SUM(total), 0) AS ventas, COALESCE(SUM(iva), 0) AS iva, "
        "COUNT(*) AS tickets FROM Ticket "
        f"WHERE id_turno IN ({_marcas(ids)}) AND estado = 'PAGADO'", ids)


def ganancia_y_gravadas(ids):
    """Ganancia real = (precio - costo guardado) x cantidad no devuelta; ventas gravadas = líneas con IVA."""
    if not ids:
        return {"ganancia": 0, "gravadas": 0}
    return consultar_uno(
        "SELECT COALESCE(SUM((d.precio_unitario - d.precio_costo) * (d.cantidad - d.cantidad_devuelta)), 0) "
        "AS ganancia, COALESCE(SUM(CASE WHEN d.aplica_iva = 1 THEN d.importe ELSE 0 END), 0) AS gravadas "
        "FROM Detalle_Ticket d JOIN Ticket t ON t.folio = d.folio "
        f"WHERE t.id_turno IN ({_marcas(ids)}) AND t.estado = 'PAGADO'", ids)


def movimientos_efectivo(ids):
    if not ids:
        return []
    return consultar(
        "SELECT m.*, u.nombre_real FROM Movimientos_Efectivo m "
        "JOIN Usuarios u ON u.id_usuario = m.id_usuario "
        f"WHERE m.id_turno IN ({_marcas(ids)}) ORDER BY m.fecha_hora", ids)


def suma_devoluciones(turno):
    """Devoluciones del dueño del turno dentro del horario del turno (se asumen en efectivo)."""
    fin = turno.get("fecha_fin")
    return consultar_uno(
        "SELECT COALESCE(SUM(monto), 0) AS monto FROM Devoluciones "
        "WHERE id_turno = ? OR (id_turno IS NULL AND id_usuario = ? AND fecha_hora >= ? "
        "AND (? IS NULL OR fecha_hora <= ?))",
        (turno["id_turno"], turno["id_usuario"], turno["fecha_inicio"], fin, fin))["monto"]


def detalle_devoluciones(turno):
    """Cada devolución del turno (mismo criterio que suma_devoluciones) con su monto y si el
    artículo devuelto cobraba IVA. Sirve para descontar el IVA devuelto del Corte."""
    fin = turno.get("fecha_fin")
    return consultar(
        "SELECT d.monto, COALESCE(dt.aplica_iva, 1) AS aplica_iva "
        "FROM Devoluciones d JOIN Detalle_Ticket dt ON dt.id_detalle = d.id_detalle "
        "WHERE d.id_turno = ? OR (d.id_turno IS NULL AND d.id_usuario = ? AND d.fecha_hora >= ? "
        "AND (? IS NULL OR d.fecha_hora <= ?))",
        (turno["id_turno"], turno["id_usuario"], turno["fecha_inicio"], fin, fin))


def insertar_corte(tipo, fecha, hora_inicio, hora_fin, id_usuario, id_caja, id_turno,
                   total_ventas, total_ganancia, iva_cobrado):
    return ejecutar(
        "INSERT INTO Corte_De_Caja (tipo, fecha, hora_inicio, hora_fin, id_usuario, id_caja, id_turno, "
        "total_ventas, total_ganancia, iva_cobrado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (tipo, fecha, hora_inicio, hora_fin, id_usuario, id_caja, id_turno,
         total_ventas, total_ganancia, iva_cobrado))
