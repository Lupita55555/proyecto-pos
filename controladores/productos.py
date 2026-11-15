# controladores/productos.py - Reglas de negocio del catálogo de productos
import sqlite3

from controladores.dinero import parsear_monto, parsear_cantidad
from db.conexion import transaccion
from modelos import productos as m_prod, inventario as m_inv

UNIDAD, GRANEL, KIT = "UNIDAD_PIEZA", "A_GRANEL", "PAQUETE_KIT"
_OBLIGATORIO = object()


class ErrorProducto(Exception):
    """Error que se puede mostrar tal cual al usuario."""


class CodigoDesactivado(Exception):
    """El código ya existe en un producto que fue eliminado (desactivado)."""
    def __init__(self, producto):
        super().__init__("Código de un producto desactivado")
        self.producto = producto


# ── Cálculos de precio ────────────────────────────────────────────────────────
def calcular_precio_venta(costo, ganancia):
    """precioVenta = precioCosto * (1 + porcentajeGanancia / 100)"""
    return round(costo * (1 + ganancia / 100), 2)


def calcular_ganancia(costo, venta):
    """Porcentaje de ganancia que implican costo y venta (None si el costo es 0)."""
    if costo <= 0:
        return None
    return round((venta / costo - 1) * 100, 2)


# ── Validación ────────────────────────────────────────────────────────────────
def _leer(texto, campo, parser, por_defecto=_OBLIGATORIO):
    texto = "" if texto is None else str(texto)
    if texto.strip() == "" and por_defecto is not _OBLIGATORIO:
        return por_defecto
    try:
        return parser(texto)
    except ValueError as e:
        raise ErrorProducto(f"{campo}: {e}") from None


def validar(datos, editando=False):
    """Recibe los textos del formulario y devuelve un dict limpio, o lanza ErrorProducto."""
    codigo = datos["codigo_barras"].strip()
    if not codigo:
        raise ErrorProducto("El código de barras es obligatorio.")
    if len(codigo) > 50:
        raise ErrorProducto("El código de barras es demasiado largo (máximo 50 caracteres).")

    descripcion = " ".join(datos["descripcion"].split())
    if not descripcion:
        raise ErrorProducto("La descripción es obligatoria.")
    if len(descripcion) > 100:
        raise ErrorProducto("La descripción es demasiado larga (máximo 100 caracteres).")

    tipo = datos["tipo_venta"]
    if tipo == KIT:
        raise ErrorProducto("Los paquetes (kit) todavía no están disponibles.")
    if tipo not in (UNIDAD, GRANEL):
        raise ErrorProducto("Elige cómo se vende el producto.")

    costo = _leer(datos["precio_costo"], "Precio costo", parsear_monto)
    venta = _leer(datos["precio_venta"], "Precio venta", parsear_monto)
    if venta <= 0:
        raise ErrorProducto("El precio de venta debe ser mayor a 0.")
    mayoreo = _leer(datos["precio_mayoreo"], "Precio mayoreo", parsear_monto, None)
    if mayoreo is not None and mayoreo > venta:
        raise ErrorProducto("El precio de mayoreo no puede ser mayor al precio de venta.")

    if costo > 0:       # con costo, la ganancia siempre es consistente con el precio de venta
        ganancia = calcular_ganancia(costo, venta)
    else:
        ganancia = _leer(datos["porcentaje_ganancia"], "Ganancia", parsear_monto, 0.0)

    utiliza = bool(datos["utiliza_inventario"])
    existencia = minimo = maximo = 0.0
    if utiliza:
        minimo = _leer(datos["stock_minimo"], "Mínimo", parsear_cantidad, 0.0)
        maximo = _leer(datos["stock_maximo"], "Máximo", parsear_cantidad, 0.0)
        if not editando:
            existencia = _leer(datos["existencia_actual"], "Existencia", parsear_cantidad, 0.0)
        if tipo == UNIDAD:
            revisar = {"Mínimo": minimo, "Máximo": maximo}
            if not editando:
                revisar["Existencia"] = existencia
            for nombre, valor in revisar.items():
                if valor != int(valor):
                    raise ErrorProducto(f"{nombre}: el producto se vende por pieza, usa números enteros.")
        if maximo > 0 and maximo < minimo:
            raise ErrorProducto("El máximo no puede ser menor que el mínimo.")

    limpio = {
        "codigo_barras": codigo,
        "descripcion": descripcion,
        "id_departamento": datos["id_departamento"],
        "id_proveedor": datos["id_proveedor"],
        "tipo_venta": tipo,
        "precio_costo": costo,
        "porcentaje_ganancia": ganancia,
        "precio_venta": venta,
        "precio_mayoreo": mayoreo,
        "aplica_iva": 1 if datos["aplica_iva"] else 0,
        "utiliza_inventario": 1 if utiliza else 0,
        "stock_minimo": minimo,
        "stock_maximo": maximo,
    }
    if not editando:
        limpio["existencia_actual"] = existencia
    return limpio


# ── Operaciones ───────────────────────────────────────────────────────────────
def crear(datos, id_usuario):
    d = validar(datos)
    existente = m_prod.obtener_por_codigo(d["codigo_barras"])
    if existente:
        if existente["activo"]:
            raise ErrorProducto(f"Ya existe un producto con ese código: {existente['descripcion']}.")
        raise CodigoDesactivado(existente)
    try:
        with transaccion() as conn:
            id_producto = m_prod.insertar(conn, d)
            if d["utiliza_inventario"] and d["existencia_actual"] > 0:
                m_inv.registrar_movimiento(conn, id_producto, "ENTRADA", d["existencia_actual"],
                                           d["existencia_actual"], "Inventario inicial", id_usuario)
    except sqlite3.IntegrityError:
        raise ErrorProducto("Ya existe un producto con ese código.") from None
    return id_producto


def actualizar(id_producto, datos):
    d = validar(datos, editando=True)
    otro = m_prod.obtener_por_codigo(d["codigo_barras"])
    if otro and otro["id_producto"] != id_producto:
        if otro["activo"]:
            raise ErrorProducto(f"Ya existe otro producto con ese código: {otro['descripcion']}.")
        raise ErrorProducto("Ese código pertenece a un producto eliminado anteriormente.")
    m_prod.actualizar(id_producto, d)


def reactivar(id_producto, datos):
    """Reactiva un producto eliminado con los datos del formulario (conserva su existencia)."""
    d = validar(datos, editando=True)
    m_prod.actualizar(id_producto, d, reactivar=True)


def eliminar(id_producto):
    """'Eliminar' = desactivar: deja de aparecer, pero las ventas pasadas se conservan."""
    m_prod.desactivar(id_producto)