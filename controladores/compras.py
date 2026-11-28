# controladores/compras.py - Reglas de Compras: entrada de mercancía con proveedor y costo
from datetime import date, datetime

from controladores.dinero import parsear_cantidad, parsear_monto
from db.conexion import transaccion
from controladores.turnos import calcular_esperado
from modelos import compras as m, efectivo as m_efectivo, turnos as m_turnos

MAX_LINEAS = 200
MAX_REFERENCIA = 40
MAX_NOTAS = 200
MAX_PROVEEDOR = 60


class ErrorCompra(Exception):
    """Error que se puede mostrar tal cual al usuario."""


def _fmt(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


def parsear_fecha(texto):
    try:
        return datetime.strptime(texto.strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError:
        raise ErrorCompra("Fecha no válida. Usa día/mes/año, por ejemplo 15/11/2026.") from None


def hoy_txt():
    return date.today().strftime("%d/%m/%Y")


def proveedores():
    return m.listar_proveedores()


def crear_proveedor(nombre, telefono=""):
    nombre = " ".join((nombre or "").split())
    if len(nombre) < 2:
        raise ErrorCompra("Escribe el nombre del proveedor.")
    if len(nombre) > MAX_PROVEEDOR:
        raise ErrorCompra(f"El nombre no puede pasar de {MAX_PROVEEDOR} caracteres.")
    if m.proveedor_por_nombre(nombre):
        raise ErrorCompra("Ya existe un proveedor con ese nombre.")
    return m.crear_proveedor(nombre, " ".join((telefono or "").split())[:20])


def buscar_productos(texto):
    texto = (texto or "").strip()
    return m.buscar_productos(texto) if texto else []


def validar_linea(producto, texto_cantidad, texto_costo):
    """Devuelve (cantidad, costo). Lanza ErrorCompra si algo no es válido."""
    try:
        cantidad = parsear_cantidad(texto_cantidad)
    except ValueError as e:
        raise ErrorCompra(f"Cantidad: {e}.") from None
    if cantidad <= 0:
        raise ErrorCompra("La cantidad debe ser mayor a 0.")
    if producto["tipo_venta"] == "UNIDAD_PIEZA" and cantidad != int(cantidad):
        raise ErrorCompra("Este producto se maneja por pieza: usa números enteros.")
    try:
        costo = parsear_monto(texto_costo)
    except ValueError as e:
        raise ErrorCompra(f"Costo: {e}.") from None
    if costo <= 0:
        raise ErrorCompra("El costo unitario debe ser mayor a 0.")
    return cantidad, costo


def registrar_compra(lineas, id_proveedor, referencia, notas, actualizar_costo, recalcular_precio,
                     id_usuario, pagar_de_caja=False):
    """lineas: [{'id_producto', 'cantidad', 'costo'}]. Todo se guarda completo o nada.
    Suma las existencias, deja el movimiento ENTRADA en el Kardex y (opcional) actualiza el costo
    del producto y recalcula su precio de venta con su % de ganancia.
    pagar_de_caja: descuenta el total del efectivo del turno abierto de quien registra (queda como
    SALIDA de efectivo, igual que F8) y rechaza la compra si no hay suficiente en caja."""
    if not lineas:
        raise ErrorCompra("Agrega al menos un producto.")
    if len(lineas) > MAX_LINEAS:
        raise ErrorCompra(f"Máximo {MAX_LINEAS} renglones por compra.")
    referencia = " ".join((referencia or "").split())
    notas = " ".join((notas or "").split())
    if len(referencia) > MAX_REFERENCIA:
        raise ErrorCompra(f"La factura/referencia no puede pasar de {MAX_REFERENCIA} caracteres.")
    if len(notas) > MAX_NOTAS:
        raise ErrorCompra(f"Las notas no pueden pasar de {MAX_NOTAS} caracteres.")

    with transaccion() as conn:
        prov = None
        if id_proveedor is not None:
            prov = m.leer_proveedor(conn, id_proveedor)
            if prov is None:
                raise ErrorCompra("Ese proveedor ya no existe.")
        id_compra = m.insertar_compra(conn, id_usuario, id_proveedor, referencia, notas)
        motivo = f"Compra #{id_compra}"
        if prov:
            motivo += f" - {prov['nombre']}"
        if referencia:
            motivo += f" - Fact. {referencia}"
        total = 0.0
        for l in lineas:
            p = m.leer_producto(conn, l["id_producto"])       # datos frescos
            if p is None or not p["activo"]:
                raise ErrorCompra("Un producto de la compra ya no está disponible.")
            if not p["utiliza_inventario"] or p["tipo_venta"] == "PAQUETE_KIT":
                raise ErrorCompra(f"«{p['descripcion']}» no maneja inventario.")
            cantidad, costo = round(float(l["cantidad"]), 2), round(float(l["costo"]), 2)
            if cantidad <= 0 or costo <= 0:
                raise ErrorCompra(f"Datos no válidos en «{p['descripcion']}».")
            importe = round(cantidad * costo, 2)
            total += importe
            m.insertar_detalle(conn, id_compra, p["id_producto"], cantidad, costo, importe, p["precio_costo"])
            nueva = round(p["existencia_actual"] + cantidad, 2)
            nuevo_costo = costo if actualizar_costo else None
            nuevo_precio = None
            if actualizar_costo and recalcular_precio:
                nuevo_precio = round(costo * (1 + (p["porcentaje_ganancia"] or 0) / 100), 2)
            m.actualizar_producto(conn, p["id_producto"], nueva, nuevo_costo, nuevo_precio)
            m.registrar_entrada(conn, p["id_producto"], cantidad, nueva, motivo, id_usuario)
        total = round(total, 2)
        m.poner_total(conn, id_compra, total)
        if pagar_de_caja:
            turno = m_turnos.turno_abierto_conn(conn, id_usuario)
            if turno is None:
                raise ErrorCompra("Para pagar de la caja necesitas un turno abierto.")
            en_caja = calcular_esperado(conn, turno)["esperado"]
            if total > en_caja:
                raise ErrorCompra(
                    f"No hay suficiente efectivo en caja para pagar ${total:,.2f} (hay ${max(en_caja, 0):,.2f}). "
                    "Desmarca «Pagar con efectivo de la caja» o registra una entrada de efectivo (F7).")
            concepto = f"Compra #{id_compra}" + (f" - {prov['nombre']}" if prov else "")
            m_efectivo.insertar_movimiento(conn, turno["id_turno"], "SALIDA", total, concepto[:80], id_usuario)
    return {"id_compra": id_compra, "total": total, "lineas": len(lineas)}


def historial(desde_txt, hasta_txt):
    desde, hasta = parsear_fecha(desde_txt), parsear_fecha(hasta_txt)
    if desde > hasta:
        raise ErrorCompra("La fecha inicial es posterior a la final.")
    filas = m.listar_compras(desde, hasta)
    return filas, round(sum(f["total"] for f in filas), 2)


def detalle(id_compra):
    return m.detalle_compra(id_compra)
