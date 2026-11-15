# modelos/usuarios.py - Consultas SQL de la tabla Usuarios
from db.conexion import consultar, consultar_uno


def listar_activos():
    """Usuarios que pueden iniciar sesión (para llenar el menú del login)."""
    return consultar(
        "SELECT id_usuario, nombre_real, user_login, rol_sistema "
        "FROM Usuarios WHERE activo = 1 ORDER BY user_login"
    )


def obtener_por_login(login):
    """Devuelve el usuario ACTIVO con ese login (incluye el hash), o None."""
    return consultar_uno(
        "SELECT * FROM Usuarios WHERE user_login = ? AND activo = 1", (login,)
    )