# modelos/catalogos.py - Departamentos y Proveedores (mismas operaciones para ambos)
from db.conexion import consultar, consultar_uno, ejecutar

# Los nombres de tabla/columna salen SOLO de este diccionario (nunca del usuario)
_TABLAS = {
    "departamentos": ("Departamentos", "id_departamento"),
    "proveedores": ("Proveedores", "id_proveedor"),
}


def listar(tipo):
    tabla, col = _TABLAS[tipo]
    return consultar(f"SELECT {col} AS id, nombre FROM {tabla} ORDER BY nombre")


def existe(tipo, nombre, excepto_id=None):
    tabla, col = _TABLAS[tipo]
    fila = consultar_uno(
        f"SELECT {col} AS id FROM {tabla} WHERE lower(nombre) = lower(?) AND {col} <> ?",
        (nombre, excepto_id if excepto_id is not None else -1),
    )
    return fila is not None


def agregar(tipo, nombre):
    tabla, _ = _TABLAS[tipo]
    return ejecutar(f"INSERT INTO {tabla} (nombre) VALUES (?)", (nombre,))


def renombrar(tipo, id_, nombre):
    tabla, col = _TABLAS[tipo]
    ejecutar(f"UPDATE {tabla} SET nombre = ? WHERE {col} = ?", (nombre, id_))


def contar_productos(tipo, id_):
    _, col = _TABLAS[tipo]
    return consultar_uno(f"SELECT COUNT(*) AS n FROM Productos WHERE {col} = ?", (id_,))["n"]


def eliminar(tipo, id_):
    tabla, col = _TABLAS[tipo]
    ejecutar(f"DELETE FROM {tabla} WHERE {col} = ?", (id_,))