# modelos/usuarios_admin.py - SQL para administrar usuarios (alta, cambios, baja lógica)
from db.conexion import consultar, consultar_uno


def listar_todos():
    return consultar(
        "SELECT u.id_usuario, u.nombre_real, u.user_login, u.rol_sistema, u.activo, "
        "       EXISTS(SELECT 1 FROM Turnos t WHERE t.id_usuario = u.id_usuario AND t.estado = 'ABIERTO') "
        "       AS turno_abierto "
        "FROM Usuarios u ORDER BY u.activo DESC, u.rol_sistema, u.nombre_real")


def contar_usuarios():
    return consultar_uno("SELECT COUNT(*) AS n FROM Usuarios")["n"]


# ── Con conexión abierta (comprobar y escribir en la misma transacción) ───────
def obtener(conn, id_usuario):
    fila = conn.execute("SELECT id_usuario, nombre_real, user_login, rol_sistema, activo "
                        "FROM Usuarios WHERE id_usuario = ?", (id_usuario,)).fetchone()
    return dict(fila) if fila else None


def leer_hash(conn, id_usuario):
    fila = conn.execute("SELECT contrasenia_hash FROM Usuarios WHERE id_usuario = ?", (id_usuario,)).fetchone()
    return fila[0] if fila else None


def existe_login(conn, login):
    return conn.execute("SELECT 1 FROM Usuarios WHERE lower(user_login) = lower(?)", (login,)).fetchone() is not None


def admins_activos(conn):
    return conn.execute("SELECT COUNT(*) FROM Usuarios WHERE rol_sistema = 'ADMIN' AND activo = 1").fetchone()[0]


def total_usuarios(conn):
    return conn.execute("SELECT COUNT(*) FROM Usuarios").fetchone()[0]


def tiene_turno_abierto(conn, id_usuario):
    return conn.execute("SELECT 1 FROM Turnos WHERE id_usuario = ? AND estado = 'ABIERTO'",
                        (id_usuario,)).fetchone() is not None


def insertar(conn, nombre, login, hash_, rol):
    cur = conn.execute("INSERT INTO Usuarios (nombre_real, user_login, contrasenia_hash, rol_sistema) "
                       "VALUES (?, ?, ?, ?)", (nombre, login, hash_, rol))
    return cur.lastrowid


def actualizar_datos(conn, id_usuario, nombre, rol):
    conn.execute("UPDATE Usuarios SET nombre_real = ?, rol_sistema = ? WHERE id_usuario = ?",
                 (nombre, rol, id_usuario))


def actualizar_hash(conn, id_usuario, hash_):
    conn.execute("UPDATE Usuarios SET contrasenia_hash = ? WHERE id_usuario = ?", (hash_, id_usuario))


def poner_activo(conn, id_usuario, activo):
    conn.execute("UPDATE Usuarios SET activo = ? WHERE id_usuario = ?", (1 if activo else 0, id_usuario))