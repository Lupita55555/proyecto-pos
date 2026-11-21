# controladores/ticket.py - Texto del ticket de venta (ancho de ticketera de 58 mm = 32 caracteres)
import textwrap
from datetime import datetime

from controladores.dinero import formato
from modelos import ventas as m_ventas

NOMBRE_NEGOCIO = "CopyTec"
METODOS = {"EFECTIVO": "Efectivo", "TARJETA": "Tarjeta", "TRANSFERENCIA": "Transferencia"}


def _cant(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


def _dos_columnas(izq, der, ancho):
    return izq + " " * max(1, ancho - len(izq) - len(der)) + der


def _fecha(texto):
    try:
        return datetime.strptime(texto, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return texto


def texto_ticket(folio, ancho=32, copia=False):
    t = m_ventas.obtener_ticket(folio)
    if t is None:
        raise ValueError(f"No existe el ticket {folio}.")
    linea = "-" * ancho
    out = [NOMBRE_NEGOCIO.center(ancho), "Punto de venta".center(ancho)]
    if copia:
        out.append("*** COPIA ***".center(ancho))
    if t["estado"] == "CANCELADO":
        out.append("*** VENTA CANCELADA ***".center(ancho))
    out += [linea,
           f"Folio: {t['folio']}", f"Fecha: {_fecha(t['fecha_hora'])}", f"Atendió: {t['cajero']}", linea]
    for d in m_ventas.obtener_detalle(folio):
        out.extend(textwrap.wrap(d["descripcion"], ancho) or [""])
        out.append(_dos_columnas(f"{_cant(d['cantidad'])} x {formato(d['precio_unitario'])}",
                                 formato(d["importe"]), ancho))
    out.append(linea)
    out.append(_dos_columnas("TOTAL", formato(t["total"]), ancho))
    if t["iva"] > 0:
        out.append(_dos_columnas("IVA incluido (16%)", formato(t["iva"]), ancho))
    out.append(linea)
    for p in m_ventas.obtener_pagos(folio):
        out.append(_dos_columnas(f"Pago {METODOS.get(p['metodo'], p['metodo'])}", formato(p["monto"]), ancho))
    out.append(_dos_columnas("Pagó con", formato(t["pago_con"]), ancho))
    out.append(_dos_columnas("Cambio", formato(t["cambio"]), ancho))
    if t["notas"]:
        out += [linea] + textwrap.wrap(f"Notas: {t['notas']}", ancho)
    out += [linea, "¡Gracias por su compra!".center(ancho)]
    return "\n".join(out)