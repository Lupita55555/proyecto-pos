# controladores/turnos.py - Reglas de negocio del cierre de turno
from db.conexion import transaccion
from modelos import pendientes as m_pend
from modelos import turnos as m_turnos


class ErrorTurno(Exception):
    """Error que se le puede mostrar tal cual al usuario."""


def calcular_esperado(conn, turno):
    """Efectivo que debería haber en caja:
    fondo + efectivo neto de ventas + entradas - salidas - devoluciones en efectivo."""
    id_turno = turno["id_turno"]
    fondo = round(turno["fondo_caja"], 2)
    ventas = round(m_turnos.suma_efectivo_ventas(conn, id_turno), 2)
    entradas = round(m_turnos.suma_movimientos_efectivo(conn, id_turno, "ENTRADA"), 2)
    salidas = round(m_turnos.suma_movimientos_efectivo(conn, id_turno, "SALIDA"), 2)
    devoluciones = round(m_turnos.suma_devoluciones(conn, turno), 2)
    esperado = round(fondo + ventas + entradas - salidas - devoluciones, 2)
    return {"fondo": fondo, "ventas_efectivo": ventas, "entradas": entradas,
            "salidas": salidas, "devoluciones": devoluciones, "esperado": esperado}


def puede_cerrar(usuario, turno):
    """Un cajero solo cierra su propio turno; un ADMIN puede cerrar cualquiera."""
    return usuario["rol_sistema"] == "ADMIN" or turno["id_usuario"] == usuario["id_usuario"]


def turnos_ajenos_abiertos(usuario, caja):
    """Turnos abiertos de OTROS usuarios en la caja (para avisar al entrar / al ADMIN)."""
    return m_turnos.listar_abiertos_de_otros(usuario["id_usuario"], caja["id_caja"])


def cerrar_turno(id_turno, declarado, usuario):
    """Cierra un turno con el arqueo declarado.
    usuario = quien presiona 'Cerrar turno' (dict con id_usuario y rol_sistema).
    Devuelve dict con declarado, esperado, diferencia (declarado - esperado) y desglose."""
    try:
        declarado = round(float(declarado), 2)
    except (TypeError, ValueError):
        raise ErrorTurno("Escribe cuánto efectivo hay en caja.")
    if declarado < 0:
        raise ErrorTurno("El efectivo no puede ser negativo.")

    with transaccion() as conn:
        turno = m_turnos.leer_turno(conn, id_turno)
        if turno is None:
            raise ErrorTurno("El turno no existe.")
        if turno["estado"] != "ABIERTO":
            raise ErrorTurno("Este turno ya estaba cerrado.")
        if not puede_cerrar(usuario, turno):
            raise ErrorTurno("Solo un administrador puede cerrar el turno de otro usuario.")

        desglose = calcular_esperado(conn, turno)
        diferencia = round(declarado - desglose["esperado"], 2)
        if not m_turnos.marcar_cerrado(conn, id_turno, declarado, desglose["esperado"],
                                       diferencia, usuario["id_usuario"]):
            raise ErrorTurno("Este turno ya estaba cerrado.")
        # las ventas pausadas (F6) de un turno cerrado no se pueden retomar: se descartan
        descartados = m_pend.eliminar_de_turno(conn, id_turno)

    resultado = dict(desglose)
    resultado.update(declarado=declarado, diferencia=diferencia,
                     administrativo=turno["id_usuario"] != usuario["id_usuario"],
                     pendientes_descartados=descartados)
    return resultado
