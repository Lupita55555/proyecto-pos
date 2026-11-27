# modelos/turnos.py - Consultas SQL de Turnos y Cajas
from db.conexion import consultar, consultar_uno, ejecutar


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


def listar_abiertos_de_otros(id_usuario, id_caja):
    """Turnos ABIERTOS en la caja que pertenecen a usuarios distintos de id_usuario."""
    return consultar(
        "SELECT t.*, u.nombre_real, u.user_login "
        "FROM Turnos t JOIN Usuarios u ON u.id_usuario = t.id_usuario "
        "WHERE t.estado = 'ABIERTO' AND t.id_caja = ? AND t.id_usuario <> ? "
        "ORDER BY t.fecha_inicio",
        (id_caja, id_usuario),
    )


# ── Funciones que reciben una conexión abierta (para usarse dentro de transaccion()) ──
def leer_turno(conn, id_turno):
    fila = conn.execute("SELECT * FROM Turnos WHERE id_turno = ?", (id_turno,)).fetchone()
    return dict(fila) if fila else None


def suma_efectivo_ventas(conn, id_turno):
    """Efectivo NETO que dejaron las ventas PAGADAS del turno (Pagos_Ticket, no pago_con)."""
    return conn.execute(
        "SELECT COALESCE(SUM(p.monto), 0) FROM Pagos_Ticket p "
        "JOIN Ticket t ON t.folio = p.folio "
        "WHERE t.id_turno = ? AND t.estado = 'PAGADO' AND p.metodo = 'EFECTIVO'",
        (id_turno,),
    ).fetchone()[0]


def suma_movimientos_efectivo(conn, id_turno, tipo):
    """Suma de entradas (F7) o salidas (F8) de efectivo del turno. tipo: 'ENTRADA' | 'SALIDA'."""
    return conn.execute(
        "SELECT COALESCE(SUM(monto), 0) FROM Movimientos_Efectivo "
        "WHERE id_turno = ? AND tipo = ?",
        (id_turno, tipo),
    ).fetchone()[0]


def suma_devoluciones(conn, turno):
    """Devoluciones hechas por el dueño del turno desde que lo abrió (se asumen en efectivo)."""
    return conn.execute(
        "SELECT COALESCE(SUM(monto), 0) FROM Devoluciones "
        "WHERE id_turno = ? OR (id_turno IS NULL AND id_usuario = ? AND fecha_hora >= ?)",
        (turno["id_turno"], turno["id_usuario"], turno["fecha_inicio"]),
    ).fetchone()[0]


def turno_abierto_conn(conn, id_usuario):
    """Turno abierto del usuario, leído con la conexión de la transacción en curso."""
    fila = conn.execute(
        "SELECT * FROM Turnos WHERE id_usuario = ? AND estado = 'ABIERTO' "
        "ORDER BY id_turno DESC LIMIT 1", (id_usuario,)).fetchone()
    return dict(fila) if fila else None


def marcar_cerrado(conn, id_turno, declarado, esperado, diferencia, cerrado_por):
    """Cierra el turno. Devuelve True si lo cerró (False si ya estaba cerrado)."""
    cur = conn.execute(
        "UPDATE Turnos SET estado = 'CERRADO', fecha_fin = datetime('now','localtime'), "
        "efectivo_declarado = ?, efectivo_esperado = ?, diferencia = ?, cerrado_por = ? "
        "WHERE id_turno = ? AND estado = 'ABIERTO'",
        (declarado, esperado, diferencia, cerrado_por, id_turno),
    )
    return cur.rowcount == 1
