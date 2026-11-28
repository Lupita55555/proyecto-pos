# modelos/reportes.py - Consultas SQL de los Reportes (ventas por periodo, más vendidos, etc.)
from db.conexion import consultar


def tickets_por_dia(desde, hasta):
    return consultar(
        "SELECT date(fecha_hora) AS fecha, COUNT(*) AS tickets, COALESCE(SUM(total), 0) AS ventas, "
        "COALESCE(SUM(iva), 0) AS iva FROM Ticket WHERE estado = 'PAGADO' "
        "AND date(fecha_hora) BETWEEN ? AND ? GROUP BY date(fecha_hora)", (desde, hasta))


def ganancia_por_dia(desde, hasta):
    return consultar(
        "SELECT date(t.fecha_hora) AS fecha, "
        "COALESCE(SUM((d.precio_unitario - d.precio_costo) * (d.cantidad - d.cantidad_devuelta)), 0) AS ganancia "
        "FROM Detalle_Ticket d JOIN Ticket t ON t.folio = d.folio WHERE t.estado = 'PAGADO' "
        "AND date(t.fecha_hora) BETWEEN ? AND ? GROUP BY date(t.fecha_hora)", (desde, hasta))


def devoluciones_detalle(desde, hasta):
    """Cada devolución del periodo (por la fecha en que se hizo) con si el artículo cobraba IVA."""
    return consultar(
        "SELECT date(v.fecha_hora) AS fecha, v.monto, COALESCE(d.aplica_iva, 1) AS aplica_iva "
        "FROM Devoluciones v JOIN Detalle_Ticket d ON d.id_detalle = v.id_detalle "
        "WHERE date(v.fecha_hora) BETWEEN ? AND ?", (desde, hasta))


def pagos_por_metodo(desde, hasta):
    return consultar(
        "SELECT p.metodo, COALESCE(SUM(p.monto), 0) AS monto FROM Pagos_Ticket p "
        "JOIN Ticket t ON t.folio = p.folio WHERE t.estado = 'PAGADO' "
        "AND date(t.fecha_hora) BETWEEN ? AND ? GROUP BY p.metodo", (desde, hasta))


def mas_vendidos(desde, hasta, limite):
    return consultar(
        "SELECT COALESCE(p.codigo_barras, '') AS codigo, d.descripcion, "
        "SUM(d.cantidad - d.cantidad_devuelta) AS unidades, "
        "SUM(d.precio_unitario * (d.cantidad - d.cantidad_devuelta)) AS importe, "
        "SUM((d.precio_unitario - d.precio_costo) * (d.cantidad - d.cantidad_devuelta)) AS ganancia "
        "FROM Detalle_Ticket d JOIN Ticket t ON t.folio = d.folio "
        "LEFT JOIN Productos p ON p.id_producto = d.id_producto "
        "WHERE t.estado = 'PAGADO' AND date(t.fecha_hora) BETWEEN ? AND ? "
        "GROUP BY COALESCE(d.id_producto, 'c' || d.descripcion), d.descripcion "
        "HAVING unidades > 0 ORDER BY unidades DESC, importe DESC LIMIT ?", (desde, hasta, limite))


def ventas_por_cajero(desde, hasta):
    return consultar(
        "SELECT u.id_usuario, u.nombre_real AS cajero, COUNT(*) AS tickets, "
        "COALESCE(SUM(t.total), 0) AS ventas, "
        "COALESCE((SELECT SUM((d.precio_unitario - d.precio_costo) * (d.cantidad - d.cantidad_devuelta)) "
        "  FROM Detalle_Ticket d JOIN Ticket t2 ON t2.folio = d.folio WHERE t2.id_usuario = u.id_usuario "
        "  AND t2.estado = 'PAGADO' AND date(t2.fecha_hora) BETWEEN ?1 AND ?2), 0) AS ganancia "
        "FROM Ticket t JOIN Usuarios u ON u.id_usuario = t.id_usuario WHERE t.estado = 'PAGADO' "
        "AND date(t.fecha_hora) BETWEEN ?1 AND ?2 GROUP BY u.id_usuario ORDER BY ventas DESC",
        (desde, hasta))


def devoluciones_por_cajero(desde, hasta):
    return consultar(
        "SELECT id_usuario, COALESCE(SUM(monto), 0) AS monto FROM Devoluciones "
        "WHERE date(fecha_hora) BETWEEN ? AND ? GROUP BY id_usuario", (desde, hasta))


def compras_por_proveedor(desde, hasta):
    return consultar(
        "SELECT COALESCE(p.nombre, '(sin proveedor)') AS proveedor, COUNT(*) AS compras, "
        "COALESCE(SUM(c.total), 0) AS total FROM Compras c "
        "LEFT JOIN Proveedores p ON p.id_proveedor = c.id_proveedor "
        "WHERE date(c.fecha_hora) BETWEEN ? AND ? GROUP BY c.id_proveedor ORDER BY total DESC",
        (desde, hasta))
