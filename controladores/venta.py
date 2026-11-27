# controladores/venta.py - Reglas de la venta: carrito (ticket abierto), cálculo de pago y cobro
from controladores.dinero import parsear_cantidad, parsear_monto, formato
from db.conexion import transaccion
from modelos import productos as m_prod, ventas as m_ventas, inventario as m_inv

UNIDAD, GRANEL = "UNIDAD_PIEZA", "A_GRANEL"

IVA_TASA = 0.16                    # los precios de venta INCLUYEN IVA (supuesto a confirmar con el cliente)
PERMITIR_VENTA_SIN_STOCK = False   # False = no deja vender más de lo que hay en inventario
MAX_NOMBRE_TICKET = 30             # largo máximo del nombre que se le da a un ticket (F5)
MAX_TICKETS = 8                    # tickets abiertos a la vez (el Ticket 1 siempre existe)


class ErrorVenta(Exception):
    """Error que se puede mostrar tal cual al usuario."""


def _fmt(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


class Carrito:
    """Un ticket abierto (todavía sin cobrar). Vive en memoria."""
    def __init__(self, nombre, numero=1):
        self.nombre = nombre
        self.numero = numero
        self.lineas = []
        self.notas = ""

    @property
    def total(self):
        return round(sum(l["importe"] for l in self.lineas), 2)

    @property
    def cantidad_total(self):
        return round(sum(l["cantidad"] for l in self.lineas), 2)

    @property
    def vacio(self):
        return not self.lineas

    def vaciar(self):
        self.lineas.clear()
        self.notas = ""


# ── Tickets abiertos (pestañas) ───────────────────────────────────────────────
def nuevo_ticket(carritos):
    """Abre un ticket más con el siguiente número (queda al final, en orden). Devuelve el carrito."""
    if len(carritos) >= MAX_TICKETS:
        raise ErrorVenta(f"Máximo {MAX_TICKETS} tickets abiertos a la vez.")
    numero = max((c.numero for c in carritos), default=1) + 1
    carrito = Carrito(f"Ticket {numero}", numero)
    carritos.append(carrito)
    return carrito


def cerrar_ticket(carritos, indice):
    """Cierra un ticket sin cobrar. El Ticket 1 (el primero) nunca se cierra."""
    if indice == 0:
        raise ErrorVenta("El Ticket 1 no se puede cerrar.")
    carritos.pop(indice)


def renombrar_ticket(carrito, nombre):
    """F5 Cambiar: le pone nombre al ticket (p. ej. el cliente). Vacío = vuelve a 'Ticket N'."""
    nombre = " ".join((nombre or "").split())
    if len(nombre) > MAX_NOMBRE_TICKET:
        raise ErrorVenta(f"El nombre no puede pasar de {MAX_NOMBRE_TICKET} caracteres.")
    carrito.nombre = nombre or f"Ticket {carrito.numero}"
    return carrito.nombre


# ── Líneas del carrito ────────────────────────────────────────────────────────
def _recalcular(linea):
    usa_mayoreo = linea["mayoreo"] and linea["precio_mayoreo"]
    linea["precio_unitario"] = linea["precio_mayoreo"] if usa_mayoreo else linea["precio_venta"]
    linea["importe"] = round(linea["precio_unitario"] * linea["cantidad"], 2)


def _validar_cantidad(cantidad, tipo_venta):
    if cantidad <= 0:
        raise ErrorVenta("La cantidad debe ser mayor a 0.")
    if tipo_venta == UNIDAD and cantidad != int(cantidad):
        raise ErrorVenta("Este producto se vende por pieza: usa cantidades enteras.")


def _revisar_stock(linea, cantidad_final):
    if (linea["utiliza_inventario"] and not PERMITIR_VENTA_SIN_STOCK
            and cantidad_final > linea["existencia"]):
        raise ErrorVenta(f"Sin existencias suficientes de «{linea['descripcion']}»: "
                         f"hay {_fmt(linea['existencia'])}.")


def parsear_entrada(texto):
    """'7501' -> (None, '7501');  '3*7501' -> (3.0, '7501')."""
    texto = texto.strip()
    if "*" not in texto:
        return None, texto
    parte, _, codigo = texto.partition("*")
    codigo = codigo.strip()
    try:
        cantidad = parsear_cantidad(parte)
    except ValueError:
        raise ErrorVenta("Cantidad no válida antes del *. Ejemplo: 3*7501234567890") from None
    if not codigo:
        raise ErrorVenta("Falta el código después del *. Ejemplo: 3*7501234567890")
    return cantidad, codigo


def buscar_producto(codigo):
    producto = m_prod.obtener_por_codigo(codigo)
    if producto is None or not producto["activo"]:
        raise ErrorVenta(f"Producto no registrado: {codigo}")
    return producto


def agregar_producto(carrito, producto, cantidad=1.0):
    """Agrega (o suma a la línea existente). Devuelve el índice de la línea."""
    _validar_cantidad(cantidad, producto["tipo_venta"])
    existente = next((l for l in carrito.lineas if l["id_producto"] == producto["id_producto"]), None)
    if existente:
        existente["existencia"] = producto["existencia_actual"]       # dato fresco
        nueva = round(existente["cantidad"] + cantidad, 2)
        _revisar_stock(existente, nueva)
        existente["cantidad"] = nueva
        _recalcular(existente)
        return carrito.lineas.index(existente)

    linea = {
        "id_producto": producto["id_producto"],
        "codigo_barras": producto["codigo_barras"],
        "descripcion": producto["descripcion"],
        "tipo_venta": producto["tipo_venta"],
        "precio_venta": producto["precio_venta"],
        "precio_mayoreo": producto["precio_mayoreo"],
        "precio_costo": producto["precio_costo"],
        "aplica_iva": bool(producto["aplica_iva"]),
        "utiliza_inventario": bool(producto["utiliza_inventario"]),
        "existencia": producto["existencia_actual"],
        "cantidad": cantidad,
        "mayoreo": False,
        "precio_unitario": producto["precio_venta"],
        "importe": 0.0,
    }
    _revisar_stock(linea, cantidad)
    _recalcular(linea)
    carrito.lineas.append(linea)
    return len(carrito.lineas) - 1


def agregar_articulo_comun(carrito, descripcion, precio, cantidad=1.0):
    """CTRL+P: vender algo que no está registrado (sin inventario, costo 0)."""
    descripcion = " ".join(descripcion.split())
    if not descripcion:
        raise ErrorVenta("Escribe la descripción del artículo.")
    if len(descripcion) > 100:
        raise ErrorVenta("La descripción es demasiado larga (máximo 100 caracteres).")
    if precio <= 0:
        raise ErrorVenta("El precio debe ser mayor a 0.")
    if cantidad <= 0:
        raise ErrorVenta("La cantidad debe ser mayor a 0.")
    linea = {
        "id_producto": None, "codigo_barras": "", "descripcion": descripcion, "tipo_venta": GRANEL,
        "precio_venta": precio, "precio_mayoreo": None, "precio_costo": 0.0, "aplica_iva": True,
        "utiliza_inventario": False, "existencia": 0.0, "cantidad": cantidad, "mayoreo": False,
        "precio_unitario": precio, "importe": 0.0,
    }
    _recalcular(linea)
    carrito.lineas.append(linea)
    return len(carrito.lineas) - 1


def cambiar_cantidad(carrito, indice, cantidad):
    linea = carrito.lineas[indice]
    _validar_cantidad(cantidad, linea["tipo_venta"])
    if linea["id_producto"] is not None:
        fresco = m_prod.obtener(linea["id_producto"])
        if fresco:
            linea["existencia"] = fresco["existencia_actual"]
    _revisar_stock(linea, cantidad)
    linea["cantidad"] = cantidad
    _recalcular(linea)


def quitar(carrito, indice):
    carrito.lineas.pop(indice)


def alternar_mayoreo(carrito, indice):
    linea = carrito.lineas[indice]
    if not linea["precio_mayoreo"]:
        raise ErrorVenta("Este producto no tiene precio de mayoreo.")
    linea["mayoreo"] = not linea["mayoreo"]
    _recalcular(linea)
    return linea["mayoreo"]


# ── Pago ──────────────────────────────────────────────────────────────────────
def calcular_cobro(total, efectivo, tarjeta, transferencia):
    """Calcula recibido, cambio y lo que falta. Reglas:
       - tarjeta y transferencia no pueden pasarse del total (no se da cambio de eso);
       - el cambio siempre sale del efectivo."""
    efectivo, tarjeta, transferencia = (round(x, 2) for x in (efectivo, tarjeta, transferencia))
    if min(efectivo, tarjeta, transferencia) < 0:
        raise ErrorVenta("Los montos no pueden ser negativos.")
    if round(tarjeta + transferencia, 2) > total:
        raise ErrorVenta("Tarjeta y transferencia no pueden ser mayores al total.")
    recibido = round(efectivo + tarjeta + transferencia, 2)
    falta = round(max(0.0, total - recibido), 2)
    cambio = round(max(0.0, recibido - total), 2)
    return {"recibido": recibido, "falta": falta, "cambio": cambio,
            "efectivo_neto": round(efectivo - cambio, 2),
            "tarjeta": tarjeta, "transferencia": transferencia}


# ── Cobrar ────────────────────────────────────────────────────────────────────
def cobrar(carrito, efectivo, tarjeta, transferencia, id_usuario, id_turno, notas=""):
    """Guarda la venta completa en UNA transacción: ticket, detalle, pagos, descuento
    de existencias y Kardex. Si algo falla, no se guarda nada."""
    if carrito.vacio:
        raise ErrorVenta("No hay productos en la venta.")
    total = carrito.total
    if total <= 0:
        raise ErrorVenta("El total de la venta debe ser mayor a 0.")
    pago = calcular_cobro(total, efectivo, tarjeta, transferencia)
    if pago["falta"] > 0:
        raise ErrorVenta(f"Faltan {formato(pago['falta'])} para completar el pago.")

    gravado = round(sum(l["importe"] for l in carrito.lineas if l["aplica_iva"]), 2)
    iva = round(gravado * IVA_TASA / (1 + IVA_TASA), 2)
    subtotal = round(total - iva, 2)

    with transaccion() as conn:
        # 1) Revisar con datos FRESCOS de la base (puede haber cambiado desde que se agregó)
        estados = {}
        for l in carrito.lineas:
            if l["id_producto"] is None:
                continue
            est = m_ventas.estado_producto(conn, l["id_producto"])
            if est is None or not est["activo"]:
                raise ErrorVenta(f"«{l['descripcion']}» ya no está disponible.")
            if (est["utiliza_inventario"] and not PERMITIR_VENTA_SIN_STOCK
                    and l["cantidad"] > est["existencia_actual"]):
                raise ErrorVenta(f"Sin existencias suficientes de «{l['descripcion']}»: "
                                 f"hay {_fmt(est['existencia_actual'])}.")
            estados[l["id_producto"]] = est

        # 2) Guardar
        folio = m_ventas.insertar_ticket(conn, carrito.nombre, id_usuario, id_turno, subtotal,
                                         iva, total, pago["recibido"], pago["cambio"],
                                         notas or carrito.notas)
        for l in carrito.lineas:
            m_ventas.insertar_detalle(conn, folio, l)
            if l["id_producto"] is not None and estados[l["id_producto"]]["utiliza_inventario"]:
                saldo = m_ventas.descontar_existencia(conn, l["id_producto"], l["cantidad"])
                m_inv.registrar_movimiento(conn, l["id_producto"], "VENTA", l["cantidad"], saldo,
                                           f"Venta ticket {folio}", id_usuario, folio)
        # Los pagos guardan lo que QUEDA en caja (el efectivo ya sin el cambio)
        if pago["efectivo_neto"] > 0:
            m_ventas.insertar_pago(conn, folio, "EFECTIVO", pago["efectivo_neto"])
        if pago["tarjeta"] > 0:
            m_ventas.insertar_pago(conn, folio, "TARJETA", pago["tarjeta"])
        if pago["transferencia"] > 0:
            m_ventas.insertar_pago(conn, folio, "TRANSFERENCIA", pago["transferencia"])

    return {"folio": folio, "nombre": carrito.nombre, "total": total,
            "pago_con": pago["recibido"], "cambio": pago["cambio"], "iva": iva}