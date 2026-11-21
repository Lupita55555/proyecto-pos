# controladores/usuarios.py - Administración de usuarios: alta, edición, contraseñas y baja lógica
import re
import sqlite3

import bcrypt

from db.conexion import transaccion
from modelos import usuarios_admin as m

ROLES = ("ADMIN", "CAJERO")
NOMBRE_ROL = {"ADMIN": "Administrador", "CAJERO": "Cajero"}
MIN_PASSWORD = 6          # caracteres mínimos
MAX_PASSWORD_BYTES = 72   # límite de bcrypt
_PATRON_LOGIN = re.compile(r"^[a-z0-9._-]{3,30}$")


class ErrorUsuario(Exception):
    """Error que se puede mostrar tal cual al usuario."""


# ── Validaciones (no tocan la base de datos) ──────────────────────────────────
def limpiar_nombre(nombre):
    nombre = " ".join(nombre.split())
    if len(nombre) < 2:
        raise ErrorUsuario("Escribe el nombre de la persona.")
    if len(nombre) > 100:
        raise ErrorUsuario("El nombre es demasiado largo (máximo 100 caracteres).")
    return nombre


def limpiar_login(login):
    login = login.strip().lower()
    if not _PATRON_LOGIN.match(login):
        raise ErrorUsuario("El usuario debe tener de 3 a 30 caracteres: letras, números, punto, guion o "
                           "guion bajo (sin espacios ni acentos).")
    return login


def validar_password(password, confirmar):
    if password != confirmar:
        raise ErrorUsuario("Las contraseñas no coinciden.")
    if len(password) < MIN_PASSWORD:
        raise ErrorUsuario(f"La contraseña debe tener al menos {MIN_PASSWORD} caracteres.")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ErrorUsuario("La contraseña es demasiado larga (máximo 72 caracteres).")
    return password


def _validar_rol(rol):
    if rol not in ROLES:
        raise ErrorUsuario("Elige el rol del usuario.")
    return rol


def _hash(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


# ── Consulta ──────────────────────────────────────────────────────────────────
def listar():
    return m.listar_todos()


def hay_usuarios():
    return m.contar_usuarios() > 0


# ── Altas ─────────────────────────────────────────────────────────────────────
def _crear(conn, nombre, login, rol, password, confirmar):
    nombre, login = limpiar_nombre(nombre), limpiar_login(login)
    rol = _validar_rol(rol)
    validar_password(password, confirmar)
    if m.existe_login(conn, login):
        raise ErrorUsuario(f"Ya existe un usuario llamado «{login}».")
    return m.insertar(conn, nombre, login, _hash(password), rol)


def crear(nombre, login, rol, password, confirmar):
    try:
        with transaccion() as conn:
            return _crear(conn, nombre, login, rol, password, confirmar)
    except sqlite3.IntegrityError:
        raise ErrorUsuario("Ya existe un usuario con ese nombre de usuario.") from None


def crear_primer_admin(nombre, login, password, confirmar):
    """Primera ejecución en la PC del cliente: solo funciona si todavía NO hay usuarios."""
    with transaccion() as conn:
        if m.total_usuarios(conn) > 0:
            raise ErrorUsuario("Ya existen usuarios en el sistema.")
        _crear(conn, nombre, login, "ADMIN", password, confirmar)
    return limpiar_login(login)


# ── Cambios ───────────────────────────────────────────────────────────────────
def actualizar(id_usuario, nombre, rol, id_actor):
    """Cambia nombre y rol (el usuario de acceso no se cambia, para conservar el historial)."""
    nombre, rol = limpiar_nombre(nombre), _validar_rol(rol)
    with transaccion() as conn:
        u = m.obtener(conn, id_usuario)
        if u is None:
            raise ErrorUsuario("No se encontró el usuario.")
        if u["rol_sistema"] == "ADMIN" and rol != "ADMIN":
            if id_usuario == id_actor:
                raise ErrorUsuario("No puedes quitarte a ti mismo el rol de administrador.")
            if u["activo"] and m.admins_activos(conn) <= 1:
                raise ErrorUsuario("Debe quedar al menos un administrador activo.")
        m.actualizar_datos(conn, id_usuario, nombre, rol)


def restablecer_password(id_usuario, password, confirmar):
    """El administrador pone una contraseña nueva a otro usuario (no pide la anterior)."""
    validar_password(password, confirmar)
    with transaccion() as conn:
        if m.obtener(conn, id_usuario) is None:
            raise ErrorUsuario("No se encontró el usuario.")
        m.actualizar_hash(conn, id_usuario, _hash(password))


def cambiar_mi_password(id_usuario, actual, nueva, confirmar):
    """Cada usuario cambia la suya: sí pide la contraseña actual."""
    validar_password(nueva, confirmar)
    with transaccion() as conn:
        hash_actual = m.leer_hash(conn, id_usuario)
        try:
            correcta = bool(hash_actual) and bcrypt.checkpw(actual.encode("utf-8"), hash_actual.encode("utf-8"))
        except ValueError:
            correcta = False
        if not correcta:
            raise ErrorUsuario("La contraseña actual no es correcta.")
        if actual == nueva:
            raise ErrorUsuario("La contraseña nueva debe ser distinta de la actual.")
        m.actualizar_hash(conn, id_usuario, _hash(nueva))


# ── Baja lógica ───────────────────────────────────────────────────────────────
def desactivar(id_usuario, id_actor):
    """Los usuarios NO se borran (sus ventas y movimientos quedan intactos): se desactivan."""
    with transaccion() as conn:
        u = m.obtener(conn, id_usuario)
        if u is None:
            raise ErrorUsuario("No se encontró el usuario.")
        if not u["activo"]:
            return
        if id_usuario == id_actor:
            raise ErrorUsuario("No puedes desactivar tu propio usuario.")
        if u["rol_sistema"] == "ADMIN" and m.admins_activos(conn) <= 1:
            raise ErrorUsuario("Debe quedar al menos un administrador activo.")
        if m.tiene_turno_abierto(conn, id_usuario):
            raise ErrorUsuario(f"{u['nombre_real']} tiene un turno abierto. Primero ciérralo desde "
                               f"«Turnos abiertos» en la barra superior.")
        m.poner_activo(conn, id_usuario, False)


def reactivar(id_usuario):
    with transaccion() as conn:
        if m.obtener(conn, id_usuario) is None:
            raise ErrorUsuario("No se encontró el usuario.")
        m.poner_activo(conn, id_usuario, True)