# controladores/corte.py - Cálculos y reglas del Corte de caja
from datetime import datetime

from controladores.venta import IVA_TASA
from modelos import corte as m_corte

# Decisiones de negocio (cámbialas aquí si el cliente decide otra cosa)
CORTE_DIA_SOLO_ADMIN = True            # True: solo el ADMIN hace el corte del día
CAJERO_VE_DINERO_EN_CAJA = False       # False: el cajero no ve "Dinero en Caja" ni el arqueo


class ErrorCorte(Exception):
    """Error que se le puede mostrar tal cual al usuario."""


def _r(x):
    return round(float(x or 0), 2)


def _iva_devuelto(turnos):
    """(gravado_devuelto, iva_devuelto) de las devoluciones de los turnos.
    Los precios incluyen IVA, así que el IVA de lo devuelto = monto x tasa / (1 + tasa),
    solo para artículos que cobraban IVA (igual que al cobrar: se redondea cada devolución)."""
    gravado = iva = 0.0
    for t in turnos:
        for d in m_corte.detalle_devoluciones(t):
            if d["aplica_iva"]:
                gravado += d["monto"]
                iva += round(d["monto"] * IVA_TASA / (1 + IVA_TASA), 2)
    return _r(gravado), _r(iva)


def calcular(modo, caja, turno_actual):
    """Arma todas las cifras del corte.
    modo 'CAJERO': el turno actual del usuario.  modo 'DIA': todos los turnos de hoy en la caja."""
    if modo == "DIA":
        turnos = m_corte.turnos_del_dia(caja["id_caja"])
    else:
        turnos = [m_corte.obtener_turno_con_usuario(turno_actual["id_turno"])]
    ids = [t["id_turno"] for t in turnos]
    abiertos = [t for t in turnos if t["estado"] == "ABIERTO"]
    cerrados = [t for t in turnos if t["estado"] == "CERRADO"]

    metodos = m_corte.ventas_por_metodo(ids)
    efectivo = _r(metodos.get("EFECTIVO"))
    tarjeta = _r(metodos.get("TARJETA"))
    transferencia = _r(metodos.get("TRANSFERENCIA"))
    tickets = m_corte.totales_ticket(ids)
    extra = m_corte.ganancia_y_gravadas(ids)
    movs = m_corte.movimientos_efectivo(ids)
    entradas = [m for m in movs if m["tipo"] == "ENTRADA"]
    salidas = [m for m in movs if m["tipo"] == "SALIDA"]

    fondo = _r(sum(t["fondo_caja"] for t in turnos))
    devoluciones = _r(sum(m_corte.suma_devoluciones(t) for t in turnos))
    total_entradas = _r(sum(m["monto"] for m in entradas))
    total_salidas = _r(sum(m["monto"] for m in salidas))
    ventas_brutas = _r(tickets["ventas"])
    gravado_devuelto, iva_devuelto = _iva_devuelto(turnos)

    return {
        "modo": modo,
        "caja": caja["nombre"], "id_caja": caja["id_caja"],
        "turnos": turnos, "sin_turnos": not turnos,
        "abiertos": abiertos,
        "nombre": turnos[0]["nombre_real"] if (modo == "CAJERO" and turnos) else "Todos los cajeros",
        "inicio": min((t["fecha_inicio"] for t in turnos), default=None),
        "fin": None if abiertos or not turnos else max(t["fecha_fin"] for t in turnos),
        # ventas
        "ventas_totales": _r(ventas_brutas - devoluciones),
        "ventas_efectivo": efectivo, "ventas_tarjeta": tarjeta, "ventas_transferencia": transferencia,
        "devoluciones": devoluciones,
        "ingresos_contado": _r(efectivo + transferencia),
        "ganancia": _r(extra["ganancia"]),
        # dinero en caja
        "fondo": fondo, "entradas": entradas, "salidas": salidas,
        "total_entradas": total_entradas, "total_salidas": total_salidas,
        "dinero_en_caja": _r(fondo + efectivo + total_entradas - total_salidas - devoluciones),
        # impuestos (NETOS de devoluciones, igual que Ventas Totales)
        "iva_cobrado": _r(_r(tickets["iva"]) - iva_devuelto),
        "ventas_gravadas": _r(_r(extra["gravadas"]) - gravado_devuelto),
        "iva_devuelto": iva_devuelto,
        # arqueo (solo de los turnos ya cerrados)
        "turnos_cerrados": len(cerrados),
        "declarado": _r(sum(t["efectivo_declarado"] for t in cerrados)),
        "esperado": _r(sum(t["efectivo_esperado"] for t in cerrados)),
        "diferencia": _r(sum(t["diferencia"] for t in cerrados)),
    }


def puede_corte_dia(usuario):
    return (not CORTE_DIA_SOLO_ADMIN) or usuario["rol_sistema"] == "ADMIN"


def registrar(corte, usuario):
    """Guarda el corte en Corte_De_Caja y devuelve su id."""
    if corte["sin_turnos"]:
        raise ErrorCorte("No hay turnos que registrar.")
    if corte["modo"] == "DIA" and not puede_corte_dia(usuario):
        raise ErrorCorte("Solo el administrador puede hacer el corte del día.")

    inicio = corte["inicio"]
    hora_fin = corte["fin"][11:19] if corte["fin"] else datetime.now().strftime("%H:%M:%S")
    if corte["modo"] == "CAJERO":
        turno = corte["turnos"][0]
        id_usuario, id_turno, tipo = turno["id_usuario"], turno["id_turno"], "CAJERO"
    else:
        id_usuario, id_turno, tipo = usuario["id_usuario"], None, "DIA"
    return m_corte.insertar_corte(tipo, inicio[:10], inicio[11:19], hora_fin, id_usuario,
                                  corte["id_caja"], id_turno, corte["ventas_totales"],
                                  corte["ganancia"], corte["iva_cobrado"])
