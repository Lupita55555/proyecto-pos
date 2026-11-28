# modelos/compras.py - Consultas SQL de Compras (entrada de mercancía)
from db.conexion import consultar, consultar_uno, ejecutar


def listar_proveedores():
    return consultar("SELECT id_proveedor, nombre, telefono FROM Proveedores ORDER BY nombre")


def crear_proveedor(nombre, telefono):
    return ejecutar("INSERT INTO Proveedores (nombre, telefono) VALUES (?, ?)", (nombre, telefono or None))


def proveedor_por_nombre(nombre):
    return consultar_uno("SELECT * FROM Proveedores WHERE lower(nombre) = lower(?)", (nombre,))


def buscar_productos(texto, limite=30):
    """Productos activos que mueven inventario, por código exacto o parte de la descripción."""
    like = f"%{texto}%"
    return consultar(
        "SELECT id_producto, codigo_barras, descripcion, tipo_venta, precio_costo, precio_venta, "
        "existencia_actual FROM Productos "
        "WHERE activo = 1 AND utiliza_inventario = 1 AND tipo_venta <> 'PAQUETE_KIT' "
        "AND (codigo_barras = ? OR descripcion LIKE ? OR codigo_barras LIKE ?) "
        "ORDER BY (codigo_barras = ?) DESC, descripcion LIMIT ?",
        (texto, like, like, texto, limite))


# ── Con la conexión de una transacción ────────────────────────────────────────
def leer_producto(conn, id_producto):
    f = conn.execute("SELECT * FROM Productos WHERE id_producto = ?", (id_producto,)).fetchone()
    return dict(f) if f else None


def leer_proveedor(conn, id_proveedor):
    f = conn.execute("SELECT * FROM Proveedores WHERE id_proveedor = ?", (id_proveedor,)).fetchone()
    return dict(f) if f else None


def insertar_compra(conn, id_usuario, id_proveedor, referencia, notas):
    cur = conn.execute("INSERT INTO Compras (id_usuario, id_proveedor, referencia, notas) VALUES (?, ?, ?, ?)",
                       (id_usuario, id_proveedor, referencia or None, notas or None))
    return cur.lastrowid


def insertar_detalle(conn, id_compra, id_producto, cantidad, costo, importe, costo_anterior):
    conn.execute("INSERT INTO Detalle_Compra (id_compra, id_producto, cantidad, costo_unitario, importe, "
                 "costo_anterior) VALUES (?, ?, ?, ?, ?, ?)",
                 (id_compra, id_producto, cantidad, costo, importe, costo_anterior))


def poner_total(conn, id_compra, total):
    conn.execute("UPDATE Compras SET total = ? WHERE id_compra = ?", (total, id_compra))


def actualizar_producto(conn, id_producto, existencia, costo=None, precio_venta=None):
    conn.execute("UPDATE Productos SET existencia_actual = ? WHERE id_producto = ?", (existencia, id_producto))
    if costo is not None:
        conn.execute("UPDATE Productos SET precio_costo = ? WHERE id_producto = ?", (costo, id_producto))
    if precio_venta is not None:
        conn.execute("UPDATE Productos SET precio_venta = ? WHERE id_producto = ?", (precio_venta, id_producto))


def registrar_entrada(conn, id_producto, cantidad, saldo, motivo, id_usuario):
    conn.execute("INSERT INTO Movimientos_Inventario (id_producto, tipo, cantidad, saldo_despues, motivo, "
                 "id_usuario) VALUES (?, 'ENTRADA', ?, ?, ?, ?)",
                 (id_producto, cantidad, saldo, motivo, id_usuario))


# ── Historial ─────────────────────────────────────────────────────────────────
def listar_compras(desde, hasta):
    return consultar(
        "SELECT c.id_compra, c.fecha_hora, c.referencia, c.total, COALESCE(p.nombre, '(sin proveedor)') AS proveedor, "
        "u.nombre_real AS usuario, (SELECT COUNT(*) FROM Detalle_Compra d WHERE d.id_compra = c.id_compra) AS lineas "
        "FROM Compras c LEFT JOIN Proveedores p ON p.id_proveedor = c.id_proveedor "
        "JOIN Usuarios u ON u.id_usuario = c.id_usuario "
        "WHERE date(c.fecha_hora) BETWEEN ? AND ? ORDER BY c.fecha_hora DESC, c.id_compra DESC",
        (desde, hasta))


def detalle_compra(id_compra):
    return consultar(
        "SELECT pr.codigo_barras, pr.descripcion, d.cantidad, d.costo_unitario, d.importe, d.costo_anterior "
        "FROM Detalle_Compra d JOIN Productos pr ON pr.id_producto = d.id_producto "
        "WHERE d.id_compra = ? ORDER BY d.id_detalle_compra", (id_compra,))
