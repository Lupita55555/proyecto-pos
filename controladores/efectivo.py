# controladores/efectivo.py - Reglas de las entradas (F7) y salidas (F8) de efectivo
from db.conexion import transaccion
from modelos import efectivo as m_efectivo
from modelos import turnos as m_turnos
from controladores.turnos import calcular_esperado

ENTRADA = "ENTRADA"
SALIDA = "SALIDA"
MAX_CONCEPTO = 80


class ErrorEfectivo(Exception):
    """Error que se le puede mostrar tal cual al usuario."""


def registrar(tipo, monto, concepto, usuario, turno):
    """Registra una entrada o salida de efectivo ligada al turno y al usuario.
    Devuelve el id del movimiento."""
    if tipo not in (ENTRADA, SALIDA):
        raise ErrorEfectivo("Tipo de movimiento no válido.")
    try:
        monto = round(float(monto), 2)
    except (TypeError, ValueError):
        raise ErrorEfectivo("Escribe un monto válido.")
    if monto <= 0:
        raise ErrorEfectivo("El monto debe ser mayor a cero.")
    concepto = (concepto or "").strip()
    if not concepto:
        raise ErrorEfectivo("Escribe el concepto (para qué es el dinero).")
    if len(concepto) > MAX_CONCEPTO:
        raise ErrorEfectivo(f"El concepto es muy largo (máximo {MAX_CONCEPTO} caracteres).")

    with transaccion() as conn:
        actual = m_turnos.leer_turno(conn, turno["id_turno"])
        if actual is None or actual["estado"] != "ABIERTO":
            raise ErrorEfectivo("El turno ya está cerrado.")
        if tipo == SALIDA and monto > calcular_esperado(conn, actual)["esperado"]:
            # no se dice cuánto hay en caja (arqueo a ciegas)
            raise ErrorEfectivo("No hay suficiente efectivo en caja para esa salida.")
        return m_efectivo.insertar_movimiento(conn, actual["id_turno"], tipo, monto, concepto,
                                              usuario["id_usuario"])
