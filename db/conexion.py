# db/conexion.py - Acceso a SQLite para todo el proyecto
import os
import sqlite3
from contextlib import contextmanager

from config import CARPETA_DATOS, DB_PATH

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


def get_connection():
    """Abre una conexión nueva (con llaves foráneas activadas)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _migrar(conn):
    """Cambios al esquema para bases de datos ya creadas (seguro correrlo siempre)."""
    # Turnos.cerrado_por: quién cerró el turno. Si es distinto de id_usuario,
    # fue un cierre administrativo (un ADMIN cerró el turno de otro usuario).
    columnas = [fila["name"] for fila in conn.execute("PRAGMA table_info(Turnos)")]
    if "cerrado_por" not in columnas:
        conn.execute("ALTER TABLE Turnos ADD COLUMN cerrado_por INTEGER "
                     "REFERENCES Usuarios(id_usuario)")

    # Devoluciones.id_turno: turno (abierto) de quien procesó la devolución; de ahí sale el efectivo.
    # Las devoluciones viejas quedan en NULL y se siguen contando por usuario y horario.
    columnas = [fila["name"] for fila in conn.execute("PRAGMA table_info(Devoluciones)")]
    if columnas and "id_turno" not in columnas:
        conn.execute("ALTER TABLE Devoluciones ADD COLUMN id_turno INTEGER "
                     "REFERENCES Turnos(id_turno)")

    # Compras (entrada de mercancía con proveedor y costo).
    conn.execute(
        "CREATE TABLE IF NOT EXISTS Compras ("
        " id_compra    INTEGER PRIMARY KEY AUTOINCREMENT,"
        " fecha_hora   TEXT NOT NULL DEFAULT (datetime('now','localtime')),"
        " id_usuario   INTEGER NOT NULL REFERENCES Usuarios(id_usuario),"
        " id_proveedor INTEGER REFERENCES Proveedores(id_proveedor),"
        " referencia   TEXT,"
        " total        REAL NOT NULL DEFAULT 0,"
        " notas        TEXT)")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS Detalle_Compra ("
        " id_detalle_compra INTEGER PRIMARY KEY AUTOINCREMENT,"
        " id_compra      INTEGER NOT NULL REFERENCES Compras(id_compra),"
        " id_producto    INTEGER NOT NULL REFERENCES Productos(id_producto),"
        " cantidad       REAL NOT NULL,"
        " costo_unitario REAL NOT NULL,"
        " importe        REAL NOT NULL,"
        " costo_anterior REAL NOT NULL DEFAULT 0)")

    # Ventas pendientes (F6). Tablas propias para no gastar folios de Ticket ni mezclarse con
    # el Historial, el Corte o los reportes. Un pendiente se borra al retomarlo o descartarlo.
    conn.execute(
        "CREATE TABLE IF NOT EXISTS Ticket_Pendiente ("
        " id_pendiente INTEGER PRIMARY KEY AUTOINCREMENT,"
        " fecha_hora   TEXT NOT NULL DEFAULT (datetime('now','localtime')),"
        " id_usuario   INTEGER NOT NULL REFERENCES Usuarios(id_usuario),"
        " id_turno     INTEGER NOT NULL REFERENCES Turnos(id_turno),"
        " nombre_ticket TEXT,"
        " referencia   TEXT,"
        " notas        TEXT)")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS Detalle_Pendiente ("
        " id_detalle_pend INTEGER PRIMARY KEY AUTOINCREMENT,"
        " id_pendiente   INTEGER NOT NULL REFERENCES Ticket_Pendiente(id_pendiente),"
        " id_producto    INTEGER REFERENCES Productos(id_producto),"
        " descripcion    TEXT NOT NULL,"
        " cantidad       REAL NOT NULL,"
        " precio_unitario REAL NOT NULL,"
        " importe        REAL NOT NULL,"
        " mayoreo        INTEGER NOT NULL DEFAULT 0)")


def inicializar_db():
    """Crea la carpeta y las tablas si todavía no existen (seguro correrlo siempre)."""
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        script = f.read()
    conn = get_connection()
    try:
        conn.executescript(script)
        _migrar(conn)
        conn.commit()
    finally:
        conn.close()


def consultar(sql, params=()):
    """SELECT: devuelve una lista de diccionarios (una por fila)."""
    conn = get_connection()
    try:
        return [dict(fila) for fila in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def consultar_uno(sql, params=()):
    """SELECT: devuelve solo la primera fila (o None si no hay)."""
    filas = consultar(sql, params)
    return filas[0] if filas else None


def ejecutar(sql, params=()):
    """INSERT / UPDATE / DELETE: devuelve el id generado (si aplica)."""
    conn = get_connection()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@contextmanager
def transaccion():
    """Para operaciones de varios pasos que deben guardarse completas o ninguna
    (por ejemplo, cobrar un ticket). Uso:
        with transaccion() as conn:
            conn.execute(...)
            conn.execute(...)
    """
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
