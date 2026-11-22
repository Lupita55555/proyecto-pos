# modelos/importar.py - Consultas SQL para la importación de productos desde Excel
# Las funciones que reciben `conn` se usan DENTRO de transaccion() (una sola conexión).
from db.conexion import consultar

# Los nombres de tabla/columna salen SOLO de este diccionario (nunca del usuario)
_TABLAS = {
    "departamentos": ("Departamentos", "id_departamento"),
    "proveedores": ("Proveedores", "id_proveedor"),
}


def codigos_existentes():
    """{codigo_barras: activo} de TODOS los productos (incluye los eliminados/desactivados)."""
    return {f["codigo_barras"]: f["activo"]
            for f in consultar("SELECT codigo_barras, activo FROM Productos")}


def codigo_existe(conn, codigo):
    return conn.execute("SELECT 1 FROM Productos WHERE codigo_barras = ?", (codigo,)).fetchone() is not None


def catalogo(conn, tipo):
    """{nombre en minúsculas (casefold): id} de departamentos o proveedores."""
    tabla, col = _TABLAS[tipo]
    return {fila["nombre"].casefold(): fila[col]
            for fila in conn.execute(f"SELECT {col}, nombre FROM {tabla}")}


def crear_catalogo(conn, tipo, nombre):
    tabla, _ = _TABLAS[tipo]
    return conn.execute(f"INSERT INTO {tabla} (nombre) VALUES (?)", (nombre,)).lastrowid
