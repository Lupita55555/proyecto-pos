# modelos/kardex.py - Consultas de Inventario: mover existencias y reportes (Kardex, movimientos...)
from db.conexion import consultar


def _patron(texto):
    """Texto -> patrón LIKE seguro (escapa % y _)."""
    return "%" + texto.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


# ── Escritura (reciben una conexión abierta: todo en una sola transacción) ────
def leer_producto(conn, id_producto):
    fila = conn.execute(
        "SELECT id_producto, codigo_barras, descripcion, tipo_venta, activo, utiliza_inventario, "
        "existencia_actual FROM Productos WHERE id_producto = ?", (id_producto,)).fetchone()
    return dict(fila) if fila else None


def sumar_existencia(conn, id_producto, delta):
    """Suma (o resta, si delta es negativo) y devuelve la existencia resultante."""
    conn.execute(
        "UPDATE Productos SET existencia_actual = round(existencia_actual + ?, 2) "
        "WHERE id_producto = ?", (delta, id_producto))
    return conn.execute(
        "SELECT existencia_actual FROM Productos WHERE id_producto = ?", (id_producto,)).fetchone()[0]


# ── Reportes ──────────────────────────────────────────────────────────────────
def listar_inventario(texto="", id_departamento=None):
    sql = ("SELECT p.codigo_barras, p.descripcion, d.nombre AS departamento, p.existencia_actual, "
           "       p.precio_costo, p.precio_venta "
           "FROM Productos p LEFT JOIN Departamentos d ON d.id_departamento = p.id_departamento "
           "WHERE p.activo = 1 AND p.utiliza_inventario = 1 "
           "  AND (p.codigo_barras LIKE ? ESCAPE '\\' OR p.descripcion LIKE ? ESCAPE '\\') ")
    params = [_patron(texto), _patron(texto)]
    if id_departamento is not None:
        sql += "AND p.id_departamento = ? "
        params.append(id_departamento)
    sql += "ORDER BY p.descripcion"
    return consultar(sql, tuple(params))


def productos_bajos():
    """Productos con inventario cuya existencia es igual o menor a su mínimo."""
    return consultar(
        "SELECT p.codigo_barras, p.descripcion, d.nombre AS departamento, pr.nombre AS proveedor, "
        "       p.existencia_actual, p.stock_minimo, p.stock_maximo "
        "FROM Productos p "
        "LEFT JOIN Departamentos d ON d.id_departamento = p.id_departamento "
        "LEFT JOIN Proveedores pr ON pr.id_proveedor = p.id_proveedor "
        "WHERE p.activo = 1 AND p.utiliza_inventario = 1 AND p.existencia_actual <= p.stock_minimo "
        "ORDER BY (p.existencia_actual - p.stock_minimo), p.descripcion")


def movimientos(desde_iso, hasta_iso, tipo=None, texto="", limite=1000):
    sql = ("SELECT m.fecha_hora, p.codigo_barras, p.descripcion, m.tipo, m.cantidad, "
           "       m.saldo_despues, m.motivo, u.nombre_real AS usuario, m.folio_ticket "
           "FROM Movimientos_Inventario m "
           "JOIN Productos p ON p.id_producto = m.id_producto "
           "JOIN Usuarios u ON u.id_usuario = m.id_usuario "
           "WHERE date(m.fecha_hora) BETWEEN ? AND ? "
           "  AND (p.codigo_barras LIKE ? ESCAPE '\\' OR p.descripcion LIKE ? ESCAPE '\\') ")
    params = [desde_iso, hasta_iso, _patron(texto), _patron(texto)]
    if tipo:
        sql += "AND m.tipo = ? "
        params.append(tipo)
    sql += "ORDER BY m.fecha_hora DESC, m.id_movimiento DESC LIMIT ?"
    params.append(limite)
    return consultar(sql, tuple(params))


def kardex(id_producto):
    """Historial completo de un producto, del más viejo al más nuevo."""
    return consultar(
        "SELECT m.fecha_hora, m.tipo, m.cantidad, m.saldo_despues, m.motivo, "
        "       u.nombre_real AS usuario, m.folio_ticket "
        "FROM Movimientos_Inventario m JOIN Usuarios u ON u.id_usuario = m.id_usuario "
        "WHERE m.id_producto = ? ORDER BY m.id_movimiento", (id_producto,))