# controladores/auth.py - Lógica de inicio de sesión y apertura de turno
import bcrypt

from modelos import usuarios, turnos
from controladores.sesion import sesion


class ErrorLogin(Exception):
    """Error que se le puede mostrar tal cual al usuario."""


def _contrasena_correcta(password, hash_guardado):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hash_guardado.encode("utf-8"))
    except ValueError:      # hash mal formado
        return False


def verificar_credenciales(login, password):
    """Paso 1: valida usuario y contraseña. Devuelve el usuario (dict) o lanza ErrorLogin."""
    if not login or not password:
        raise ErrorLogin("Escribe tu usuario y tu contraseña.")

    usuario = usuarios.obtener_por_login(login)
    # Mismo mensaje si falla el usuario o la contraseña (no da pistas)
    if usuario is None or not _contrasena_correcta(password, usuario["contrasenia_hash"]):
        raise ErrorLogin("Usuario o contraseña incorrectos.")
    return usuario


def necesita_fondo(usuario):
    """True si hay que abrir un turno nuevo (y por tanto preguntar el fondo de caja).
    False si el usuario dejó un turno abierto y simplemente se retoma."""
    return turnos.obtener_turno_abierto(usuario["id_usuario"]) is None


def iniciar_sesion(usuario, fondo_caja=0.0):
    """Paso 2: abre el turno (con el fondo indicado) o retoma el abierto, y activa la sesión.
    Devuelve True si se abrió un turno nuevo."""
    if fondo_caja < 0:
        raise ValueError("El fondo de caja no puede ser negativo.")

    caja = turnos.obtener_caja_principal()
    turno = turnos.obtener_turno_abierto(usuario["id_usuario"])
    turno_nuevo = turno is None
    if turno_nuevo:
        id_turno = turnos.crear_turno(usuario["id_usuario"], caja["id_caja"], fondo_caja)
        turno = turnos.obtener_turno(id_turno)

    # el hash no se queda en memoria
    usuario_seguro = {k: v for k, v in usuario.items() if k != "contrasenia_hash"}
    sesion.iniciar(usuario_seguro, turno, caja, turno_nuevo)
    return turno_nuevo


def cerrar_sesion():
    sesion.limpiar()