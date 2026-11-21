# controladores/inventario.py - Reglas de Inventario: entradas, ajustes y reportes
from datetime import date, datetime

from controladores import auth
from controladores.dinero import parsear_cantidad
from db.conexion import transaccion
from modelos import inventario as m_inv, kardex as m_kar, productos as m_prod, usuarios as m_usr
from modelos import catalogos as m_cat

UNIDAD = "UNIDAD_PIEZA"
MODO_SALIDA, MODO_ENTRADA, MODO_CONTEO = "SALIDA", "ENTRADA", "CONTEO"

ENTRADAS = {"ENTRADA", "AJUSTE_ENTRADA", "DEVOLUCION", "CANCELACION"}   # los demás son salidas
NOMBRE_TIPO = {
    "ENTRADA": "Entrada", "AJUSTE_ENTRADA": "Ajuste (entrada)", "AJUSTE_SALIDA": "Ajuste (salida)",
    "VENTA": "Venta", "DEVOLUCION": "Devolución", "CANCELACION": "Cancelación de venta",
}
MOTIVOS_AJUSTE = ["Merma", "Robo o faltante", "Producto dañado", "Producto caducado",
                  "Error de conteo", "Otro"]


class ErrorInventario(Exception):
    """Error que se puede mostrar tal cual al usuario."""


def fmt(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


# ── Productos ─────────────────────────────────────────────────────────────────
def validar_para_inventario(producto):
    if producto is None or not producto["activo"]:
        raise ErrorInventario("Producto no registrado.")
    if not producto["utiliza_inventario"]:
        raise ErrorInventario(f"«{producto['descripcion']}» no usa inventario (es un servicio): "
                              f"no se le puede mover la existencia.")
    return producto


def buscar_producto(codigo, exigir_inventario=True):
    codigo = codigo.strip()
    if not codigo:
        raise ErrorInventario("Escribe o escanea un código.")
    p = m_prod.obtener_por_codigo(codigo)
    if p is None or not p["activo"]:
        raise ErrorInventario(f"Producto no registrado: {codigo}")
    return validar_para_inventario(p) if exigir_inventario else p


def _cantidad(texto, tipo_venta, permitir_cero=False):
    try:
        cantidad = parsear_cantidad(texto)
    except ValueError as e:
        raise ErrorInventario(str(e)) from None
    if cantidad == 0 and not permitir_cero:
        raise ErrorInventario("La cantidad debe ser mayor a 0.")
    if tipo_venta == UNIDAD and cantidad != int(cantidad):
        raise ErrorInventario("Este producto se vende por pieza: usa números enteros.")
    return cantidad


def _producto_vigente(conn, id_producto):
    est = m_kar.leer_producto(conn, id_producto)
    validar_para_inventario(est)
    return est


# ── Entradas de mercancía ─────────────────────────────────────────────────────
def agregar_entrada(id_producto, texto_cantidad, nota, id_usuario):
    nota = " ".join(nota.split())
    if len(nota) > 100:
        raise ErrorInventario("La nota es demasiado larga (máximo 100 caracteres).")
    with transaccion() as conn:
        est = _producto_vigente(conn, id_producto)
        cantidad = _cantidad(texto_cantidad, est["tipo_venta"])
        nueva = m_kar.sumar_existencia(conn, id_producto, cantidad)
        m_inv.registrar_movimiento(conn, id_producto, "ENTRADA", cantidad, nueva,
                                   nota or "Entrada de mercancía", id_usuario)
    return {"descripcion": est["descripcion"], "cantidad": cantidad,
            "anterior": est["existencia_actual"], "nueva": nueva}


# ── Ajustes ───────────────────────────────────────────────────────────────────
def _calcular_ajuste(est, modo, texto_cantidad):
    """Devuelve (tipo_movimiento, delta) validando la cantidad contra la existencia."""
    anterior = est["existencia_actual"]
    cantidad = _cantidad(texto_cantidad, est["tipo_venta"], permitir_cero=(modo == MODO_CONTEO))
    if modo == MODO_SALIDA:
        if cantidad > anterior:
            raise ErrorInventario(f"No puedes sacar {fmt(cantidad)}: solo hay {fmt(anterior)}.")
        return "AJUSTE_SALIDA", -cantidad
    if modo == MODO_ENTRADA:
        return "AJUSTE_ENTRADA", cantidad
    delta = round(cantidad - anterior, 2)          # conteo físico: la diferencia contra el sistema
    if delta == 0:
        raise ErrorInventario("La existencia ya es esa: no hay nada que ajustar.")
    return ("AJUSTE_ENTRADA" if delta > 0 else "AJUSTE_SALIDA"), delta


def _limpiar_motivo(motivo):
    motivo = " ".join(motivo.split())
    if len(motivo) < 3:
        raise ErrorInventario("Escribe el motivo del ajuste.")
    if len(motivo) > 100:
        raise ErrorInventario("El motivo es demasiado largo (máximo 100 caracteres).")
    return motivo


def previsualizar_ajuste(id_producto, modo, texto_cantidad, motivo):
    """Valida todo SIN guardar. Devuelve {'anterior', 'nueva', 'delta'}."""
    _limpiar_motivo(motivo)
    with transaccion() as conn:
        est = _producto_vigente(conn, id_producto)
    _tipo, delta = _calcular_ajuste(est, modo, texto_cantidad)
    return {"descripcion": est["descripcion"], "anterior": est["existencia_actual"],
            "delta": delta, "nueva": round(est["existencia_actual"] + delta, 2)}


def aplicar_ajuste(id_producto, modo, texto_cantidad, motivo, id_usuario, autorizado_por=None):
    motivo = _limpiar_motivo(motivo)
    with transaccion() as conn:
        est = _producto_vigente(conn, id_producto)            # datos frescos de la base
        tipo, delta = _calcular_ajuste(est, modo, texto_cantidad)
        nueva = m_kar.sumar_existencia(conn, id_producto, delta)
        texto = motivo + (" (conteo físico)" if modo == MODO_CONTEO else "")
        if autorizado_por:
            texto += f" [autorizó: {autorizado_por['user_login']}]"
        m_inv.registrar_movimiento(conn, id_producto, tipo, abs(delta), nueva, texto, id_usuario)
    return {"descripcion": est["descripcion"], "anterior": est["existencia_actual"],
            "delta": delta, "nueva": nueva}


def listar_admins():
    return [u for u in m_usr.listar_activos() if u["rol_sistema"] == "ADMIN"]


def autorizar_admin(login, password):
    """Valida credenciales de un ADMIN (para ajustes hechos por un cajero)."""
    try:
        usuario = auth.verificar_credenciales(login, password)
    except auth.ErrorLogin as e:
        raise ErrorInventario(str(e)) from None
    if usuario["rol_sistema"] != "ADMIN":
        raise ErrorInventario("Ese usuario no es administrador.")
    return {k: v for k, v in usuario.items() if k != "contrasenia_hash"}


# ── Reportes ──────────────────────────────────────────────────────────────────
def departamentos():
    return m_cat.listar("departamentos")


def productos_bajos():
    filas = m_kar.productos_bajos()
    for f in filas:
        maximo = f["stock_maximo"]
        f["sugerido"] = round(maximo - f["existencia_actual"], 2) if maximo > 0 else None
    return filas


def reporte_inventario(texto="", id_departamento=None):
    filas = m_kar.listar_inventario(texto, id_departamento)
    for f in filas:
        f["valor_costo"] = round(f["existencia_actual"] * f["precio_costo"], 2)
        f["valor_venta"] = round(f["existencia_actual"] * f["precio_venta"], 2)
    totales = {"productos": len(filas),
               "unidades": round(sum(f["existencia_actual"] for f in filas), 2),
               "valor_costo": round(sum(f["valor_costo"] for f in filas), 2),
               "valor_venta": round(sum(f["valor_venta"] for f in filas), 2)}
    return filas, totales


def parsear_fecha(texto):
    """'15/11/2026' -> '2026-11-15'. Lanza ErrorInventario si no es válida."""
    try:
        return datetime.strptime(texto.strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError:
        raise ErrorInventario("Fecha no válida. Usa día/mes/año, por ejemplo 15/11/2026.") from None


def reporte_movimientos(desde_txt, hasta_txt, tipo=None, texto="", limite=1000):
    """Devuelve (filas, truncado). `truncado` = hubo más filas que el límite."""
    desde, hasta = parsear_fecha(desde_txt), parsear_fecha(hasta_txt)
    if desde > hasta:
        raise ErrorInventario("La fecha «Desde» no puede ser posterior a «Hasta».")
    filas = m_kar.movimientos(desde, hasta, tipo, texto, limite + 1)
    truncado = len(filas) > limite
    return filas[:limite], truncado


def kardex(id_producto):
    filas = m_kar.kardex(id_producto)
    for f in filas:
        es_entrada = f["tipo"] in ENTRADAS
        f["entrada"] = f["cantidad"] if es_entrada else None
        f["salida"] = None if es_entrada else f["cantidad"]
    return filas


def fecha_corta(texto):
    """'2026-11-15 14:02:11' -> '15/11/2026 14:02'"""
    try:
        return datetime.strptime(texto, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return texto


def hoy_txt():
    return date.today().strftime("%d/%m/%Y")