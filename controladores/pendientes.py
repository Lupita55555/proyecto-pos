# controladores/pendientes.py - Ventas pendientes (F6): pausar un ticket y retomarlo después
#
# Un pendiente se guarda en tablas propias (Ticket_Pendiente / Detalle_Pendiente): no gasta
# folios, no toca existencias ni Kardex y no aparece en Historial ni en el Corte. Las
# existencias se descuentan hasta que la venta se COBRA, como siempre.
import re
from controladores import venta as c_venta
from controladores.dinero import formato
from controladores.venta import ErrorVenta
from db.conexion import transaccion
from modelos import pendientes as m_pend
from modelos import productos as m_prod

MAX_PENDIENTES = 20      # ventas pausadas a la vez en la caja
MAX_REFERENCIA = 40


def pausar(carrito, id_usuario, id_turno, referencia=""):
    """Guarda el ticket como pendiente. NO modifica el carrito (la pantalla lo libera después).
    Devuelve el id del pendiente."""
    if carrito.vacio:
        raise ErrorVenta("No hay productos para dejar pendientes.")
    referencia = " ".join((referencia or "").split())[:MAX_REFERENCIA]
    with transaccion() as conn:
        if m_pend.contar(conn) >= MAX_PENDIENTES:
            raise ErrorVenta(f"Ya hay {MAX_PENDIENTES} ventas pendientes. "
                             "Retoma o descarta alguna antes de dejar otra.")
        return m_pend.insertar(conn, id_usuario, id_turno, carrito.nombre, referencia,
                               carrito.notas, carrito.lineas)


def _cargar_linea(carrito, l, avisos):
    """Pone una línea guardada en el carrito con datos FRESCOS del catálogo."""
    nombre = l["descripcion"]
    if l["id_producto"] is None:                       # artículo común (CTRL+P)
        try:
            c_venta.agregar_articulo_comun(carrito, nombre, l["precio_unitario"], l["cantidad"])
        except ErrorVenta as e:
            avisos.append(f"«{nombre}»: se quitó. {e}")
        return
    producto = m_prod.obtener(l["id_producto"])        # solo productos activos
    if producto is None:
        avisos.append(f"«{nombre}»: ya no está disponible, se quitó.")
        return
    try:
        indice = c_venta.agregar_producto(carrito, producto, l["cantidad"])
    except ErrorVenta as e:                            # p. ej. ya no hay existencias suficientes
        avisos.append(f"«{nombre}»: se quitó. {e}")
        return
    linea = carrito.lineas[indice]
    if l["mayoreo"] and linea["precio_mayoreo"]:
        c_venta.alternar_mayoreo(carrito, indice)
    if abs(linea["precio_unitario"] - l["precio_unitario"]) > 0.005:
        avisos.append(f"«{nombre}»: el precio cambió de {formato(l['precio_unitario'])} "
                      f"a {formato(linea['precio_unitario'])}.")


def retomar(id_pendiente, carrito):
    """Carga el pendiente en un carrito VACÍO y lo borra de los pendientes.
    Devuelve {'cargadas': n, 'avisos': [textos]}. Si no se pudo cargar ningún artículo,
    el pendiente se conserva y se lanza ErrorVenta."""
    if not carrito.vacio:
        raise ErrorVenta("Un pendiente solo se retoma en un ticket vacío.")
    p = m_pend.leer(id_pendiente)
    if p is None:
        raise ErrorVenta("Esa venta pendiente ya no existe.")

    avisos = []
    try:
        for l in p["lineas"]:
            _cargar_linea(carrito, l, avisos)
    except Exception:
        carrito.vaciar()
        raise
    if carrito.vacio:
        raise ErrorVenta("No se pudo cargar ningún artículo de esa venta:\n" + "\n".join(avisos))

    with transaccion() as conn:
        borrado = m_pend.eliminar(conn, id_pendiente)
    if not borrado:
        carrito.vaciar()
        raise ErrorVenta("Esa venta pendiente ya no existe.")
    carrito.notas = p["notas"] or ""
    nombre = p["nombre_ticket"] if "nombre_ticket" in p.keys() else None
    if nombre and not re.fullmatch(r"Ticket \d+", nombre):    # conserva el nombre puesto con F5
        carrito.nombre = nombre
    return {"cargadas": len(carrito.lineas), "avisos": avisos}


def descartar(id_pendiente):
    with transaccion() as conn:
        if not m_pend.eliminar(conn, id_pendiente):
            raise ErrorVenta("Esa venta pendiente ya no existe.")


def listar():
    return m_pend.listar()


def lineas(id_pendiente):
    return m_pend.lineas(id_pendiente)


def contar():
    return m_pend.contar_total()


def contar_de_turno(id_turno):
    return m_pend.contar_de_turno(id_turno)
