# controladores/catalogos.py - Reglas de Departamentos y Proveedores
from modelos import catalogos as m

_ETIQUETA = {"departamentos": ("departamento", 50), "proveedores": ("proveedor", 100)}


class ErrorCatalogo(Exception):
    """Error que se puede mostrar tal cual al usuario."""


def listar(tipo):
    return m.listar(tipo)


def _limpiar(tipo, nombre, excepto_id=None):
    etiqueta, maximo = _ETIQUETA[tipo]
    nombre = " ".join(nombre.split())
    if not nombre:
        raise ErrorCatalogo(f"Escribe el nombre del {etiqueta}.")
    if len(nombre) > maximo:
        raise ErrorCatalogo(f"El nombre es demasiado largo (máximo {maximo} caracteres).")
    if m.existe(tipo, nombre, excepto_id):
        raise ErrorCatalogo(f"Ya existe un {etiqueta} con ese nombre.")
    return nombre


def agregar(tipo, nombre):
    return m.agregar(tipo, _limpiar(tipo, nombre))


def renombrar(tipo, id_, nombre):
    m.renombrar(tipo, id_, _limpiar(tipo, nombre, excepto_id=id_))


def eliminar(tipo, id_):
    n = m.contar_productos(tipo, id_)
    if n:
        raise ErrorCatalogo(f"No se puede eliminar: hay {n} producto(s) que lo usan.")
    m.eliminar(tipo, id_)