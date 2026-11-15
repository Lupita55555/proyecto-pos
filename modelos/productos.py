# modelos/productos.py - Consultas SQL de la tabla Productos
from db.conexion import consultar, consultar_uno, ejecutar

# Campos que se pueden editar. La existencia NO está aquí a propósito:
# solo cambia con ventas, compras o Inventario > Ajustes, para que quede en el Kardex.
CAMPOS_EDITABLES = (
    "codigo_barras", "descripcion", "id_departamento", "id_proveedor", "tipo_venta",
    "precio_costo", "porcentaje_ganancia", "precio_venta", "precio_mayoreo",
    "aplica_iva", "utiliza_inventario", "stock_minimo", "stock_maximo",
)


def buscar(texto=""):
    """Productos activos cuyo código o descripción contengan el texto."""
    patron = "%" + texto.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    return consultar(
        "SELECT p.id_producto, p.codigo_barras, p.descripcion, d.nombre AS departamento, "
        "       p.tipo_venta, p.precio_venta, p.existencia_actual, p.stock_minimo, "
        "       p.utiliza_inventario "
        "FROM Productos p LEFT JOIN Departamentos d ON d.id_departamento = p.id_departamento "
        "WHERE p.activo = 1 "
        "  AND (p.codigo_barras LIKE ? ESCAPE '\\' OR p.descripcion LIKE ? ESCAPE '\\') "
        "ORDER BY p.descripcion LIMIT 500",
        (patron, patron),
    )


def obtener(id_producto):
    return consultar_uno("SELECT * FROM Productos WHERE id_producto = ? AND activo = 1", (id_producto,))


def obtener_por_codigo(codigo):
    """Busca por código INCLUYENDO desactivados (el código es único en toda la tabla)."""
    return consultar_uno("SELECT * FROM Productos WHERE codigo_barras = ?", (codigo,))


def insertar(conn, d):
    cur = conn.execute(
        "INSERT INTO Productos (codigo_barras, descripcion, id_departamento, id_proveedor, "
        "tipo_venta, precio_costo, porcentaje_ganancia, precio_venta, precio_mayoreo, "
        "aplica_iva, utiliza_inventario, existencia_actual, stock_minimo, stock_maximo) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (d["codigo_barras"], d["descripcion"], d["id_departamento"], d["id_proveedor"],
         d["tipo_venta"], d["precio_costo"], d["porcentaje_ganancia"], d["precio_venta"],
         d["precio_mayoreo"], d["aplica_iva"], d["utiliza_inventario"],
         d["existencia_actual"], d["stock_minimo"], d["stock_maximo"]),
    )
    return cur.lastrowid


def actualizar(id_producto, d, reactivar=False):
    sets = ", ".join(f"{c} = ?" for c in CAMPOS_EDITABLES)
    if reactivar:
        sets += ", activo = 1"
    ejecutar(
        f"UPDATE Productos SET {sets} WHERE id_producto = ?",
        tuple(d[c] for c in CAMPOS_EDITABLES) + (id_producto,),
    )


def desactivar(id_producto):
    ejecutar("UPDATE Productos SET activo = 0 WHERE id_producto = ?", (id_producto,))