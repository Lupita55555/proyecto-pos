# modelos/turnos.py - Consultas SQL de Turnos y Cajas
from db.conexion import consultar_uno, ejecutar


def obtener_caja_principal():
    return consultar_uno("SELECT * FROM Cajas ORDER BY id_caja LIMIT 1")


def obtener_turno(id_turno):
    return consultar_uno("SELECT * FROM Turnos WHERE id_turno = ?", (id_turno,))


def obtener_turno_abierto(id_usuario):
    """Turno que el usuario dejó abierto (por si cerró el programa sin cerrar turno)."""
    return consultar_uno(
        "SELECT * FROM Turnos WHERE id_usuario = ? AND estado = 'ABIERTO' "
        "ORDER BY id_turno DESC LIMIT 1",
        (id_usuario,),
    )


def crear_turno(id_usuario, id_caja, fondo_caja=0.0):
    return ejecutar(
        "INSERT INTO Turnos (id_usuario, id_caja, fondo_caja) VALUES (?, ?, ?)",
        (id_usuario, id_caja, fondo_caja),
    )