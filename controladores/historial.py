# controladores/historial.py - Reglas del Historial de ventas: consulta, devolución parcial y cancelación
from datetime import datetime

from controladores.dinero import parsear_cantidad
from controladores.turnos import calcular_esperado
from db.conexion import transaccion
from modelos import historial as m, inventario as m_inv, kardex as m_kar, ventas as m_ventas
from modelos import turnos as m_turnos

CANCELAR_REQUIERE_ADMIN = True      # un cajero necesita la autorización de un administrador
DEVOLVER_REQUIERE_ADMIN = False
MOTIVOS_DEVOLUCION = ["Producto equivocado", "Producto defectuoso", "El cliente se arrepintió", "Otro"]
MOTIVOS_CANCELACION = ["Error al capturar", "El cliente ya no quiso", "Cobro duplicado", "Otro"]
MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
         "Octubre", "Noviembre", "Diciembre"]


class ErrorHistorial(Exception):
    """Error que se puede mostrar tal cual al usuario."""


def fmt(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


# ── Formatos de fecha ─────────────────────────────────────────────────────────
def _dt(texto):
    return datetime.strptime(texto, "%Y-%m-%d %H:%M:%S")


def hora_12(texto):
    """'2026-11-15 22:15:00' -> '10:15 pm'"""
    try:
        d = _dt(texto)
    except ValueError:
        return texto
    return f"{d.hour % 12 or 12}:{d.minute:02d} {'am' if d.hour < 12 else 'pm'}"


def fecha_larga(texto):
    """'2026-05-18 22:15:00' -> '18 de Mayo 2026   10:15 pm'"""
    try:
        d = _dt(texto)
    except ValueError:
        return texto
    return f"{d.day} de {MESES[d.month - 1]} {d.year}   {hora_12(texto)}"


def parsear_fecha(texto):
    try:
        return datetime.strptime(texto.strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError:
        raise ErrorHistorial("Fecha no válida. Usa día/mes/año, por ejemplo 15/11/2026.") from None


# ── Consulta ──────────────────────────────────────────────────────────────────
def usuarios_filtro():
    return m.listar_usuarios()


def listar_tickets(fecha_txt, texto="", id_usuario=None):
    """Devuelve (filas, resumen). Las ventas canceladas no se suman al total."""
    filas = m.listar_tickets(parsear_fecha(fecha_txt), texto, id_usuario)
    vigentes = [f for f in filas if f["estado"] == "PAGADO"]
    resumen = {"tickets": len(vigentes), "canceladas": len(filas) - len(vigentes),
               "total": round(sum(f["total"] for f in vigentes), 2)}
    return filas, resumen


def detalle_ticket(folio):
    """Ticket + artículos + pagos, y si se puede cancelar (con el motivo si no)."""
    ticket = m_ventas.obtener_ticket(folio)
    if ticket is None:
        raise ErrorHistorial("No se encontró el ticket.")
    info = m.estado_para_cancelar(folio)
    motivo_no = None
    if ticket["estado"] != "PAGADO":
        motivo_no = "Esta venta ya está cancelada."
    elif info["estado_turno"] != "ABIERTO":
        motivo_no = "Solo se pueden cancelar ventas de un turno abierto. Para ventas anteriores usa «Devolver artículo»."
    elif info["devuelto"] > 0:
        motivo_no = "Esta venta ya tiene devoluciones y no se puede cancelar completa."
    return {"ticket": ticket, "detalles": m_ventas.obtener_detalle(folio), "pagos": m_ventas.obtener_pagos(folio),
            "motivo_no_cancelar": motivo_no}


def guardar_notas(folio, texto):
    texto = " ".join(texto.split())
    if len(texto) > 255:
        raise ErrorHistorial("La nota es demasiado larga (máximo 255 caracteres).")
    m.actualizar_notas(folio, texto)


# ── Devolución parcial ────────────────────────────────────────────────────────
def _limpiar_motivo(motivo):
    motivo = " ".join(motivo.split())
    if len(motivo) < 3:
        raise ErrorHistorial("Escribe el motivo.")
    if len(motivo) > 80:
        raise ErrorHistorial("El motivo es demasiado largo (máximo 80 caracteres).")
    return motivo


def _calcular_devolucion(d, texto):
    if d is None:
        raise ErrorHistorial("No se encontró el artículo.")
    if d["estado_ticket"] != "PAGADO":
        raise ErrorHistorial("Esta venta está cancelada.")
    disponible = round(d["cantidad"] - d["cantidad_devuelta"], 2)
    if disponible <= 0:
        raise ErrorHistorial("Este artículo ya fue devuelto por completo.")
    try:
        cantidad = parsear_cantidad(texto)
    except ValueError as e:
        raise ErrorHistorial(str(e)) from None
    if cantidad <= 0:
        raise ErrorHistorial("La cantidad debe ser mayor a 0.")
    if d["tipo_venta"] == "UNIDAD_PIEZA" and cantidad != int(cantidad):
        raise ErrorHistorial("Este producto se vende por pieza: usa números enteros.")
    if cantidad > disponible:
        raise ErrorHistorial(f"Solo se pueden devolver {fmt(disponible)} de este artículo.")
    return cantidad, round(d["precio_unitario"] * cantidad, 2), disponible


def previsualizar_devolucion(id_detalle, texto_cantidad):
    """Valida SIN guardar. Devuelve (cantidad, monto_a_devolver, disponible)."""
    with transaccion() as conn:
        d = m.leer_detalle(conn, id_detalle)
    return _calcular_devolucion(d, texto_cantidad)


def devolver_articulo(id_detalle, texto_cantidad, motivo, reintegrar, id_usuario, autorizado_por=None):
    """Registra la devolución (el dinero sale de la caja del turno de quien la procesa)."""
    motivo = _limpiar_motivo(motivo)
    with transaccion() as conn:
        d = m.leer_detalle(conn, id_detalle)                 # datos frescos
        cantidad, monto, _disp = _calcular_devolucion(d, texto_cantidad)
        # La devolución sale del efectivo del turno abierto de quien la procesa.
        turno = m_turnos.turno_abierto_conn(conn, id_usuario)
        if turno is None:
            raise ErrorHistorial("Para devolver dinero necesitas un turno abierto.")
        en_caja = calcular_esperado(conn, turno)["esperado"]
        if monto > en_caja:
            raise ErrorHistorial(
                f"No hay suficiente efectivo en caja para devolver ${monto:,.2f} "
                f"(hay ${max(en_caja, 0):,.2f}). Registra una entrada de efectivo (F7) y vuelve a intentarlo.")
        m.sumar_devuelto(conn, id_detalle, cantidad)
        m.insertar_devolucion(conn, id_detalle, cantidad, monto, id_usuario)
        conn.execute("UPDATE Devoluciones SET id_turno = ? WHERE rowid = last_insert_rowid()",
                     (turno["id_turno"],))
        if reintegrar and d["id_producto"] is not None and d["utiliza_inventario"]:
            nueva = m_kar.sumar_existencia(conn, d["id_producto"], cantidad)
            texto = f"Devolución ticket {d['folio']}: {motivo}"
            if autorizado_por:
                texto += f" [autorizó: {autorizado_por['user_login']}]"
            m_inv.registrar_movimiento(conn, d["id_producto"], "DEVOLUCION", cantidad, nueva, texto,
                                       id_usuario, d["folio"])
    return {"descripcion": d["descripcion"], "cantidad": cantidad, "monto": monto,
            "reintegrado": bool(reintegrar and d["id_producto"] is not None and d["utiliza_inventario"])}


# ── Cancelación de venta ──────────────────────────────────────────────────────
def cancelar_venta(folio, motivo, id_usuario, autorizado_por=None):
    """Anula el ticket completo y regresa las existencias al inventario."""
    motivo = _limpiar_motivo(motivo)
    with transaccion() as conn:
        t = m.leer_estado_cancelacion(conn, folio)
        if t is None:
            raise ErrorHistorial("No se encontró el ticket.")
        if t["estado"] != "PAGADO":
            raise ErrorHistorial("Esta venta ya está cancelada.")
        if t["estado_turno"] != "ABIERTO":
            raise ErrorHistorial("Solo se pueden cancelar ventas de un turno abierto. "
                                 "Para ventas anteriores usa «Devolver artículo».")
        if t["devuelto"] > 0:
            raise ErrorHistorial("Esta venta ya tiene devoluciones y no se puede cancelar completa.")
        autor = f" [autorizó: {autorizado_por['user_login']}]" if autorizado_por else ""
        if not m.marcar_cancelado(conn, folio, f"CANCELADA: {motivo}{autor}"):
            raise ErrorHistorial("Esta venta ya está cancelada.")
        for linea in m.leer_lineas(conn, folio):
            if linea["id_producto"] is not None and linea["utiliza_inventario"]:
                nueva = m_kar.sumar_existencia(conn, linea["id_producto"], linea["cantidad"])
                m_inv.registrar_movimiento(conn, linea["id_producto"], "CANCELACION", linea["cantidad"], nueva,
                                           f"Cancelación ticket {folio}: {motivo}{autor}", id_usuario, folio)
    return {"folio": folio}