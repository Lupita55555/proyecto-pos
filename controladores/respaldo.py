# controladores/respaldo.py - Respaldos de la base de datos (copia segura, retención y restauración)
import json
import os
import re
import shutil
import sqlite3
from datetime import datetime, timedelta

from config import CARPETA_DATOS, DB_PATH
from db.conexion import inicializar_db

AJUSTES_PATH = os.path.join(CARPETA_DATOS, "ajustes.json")
CARPETA_LOCAL = os.path.join(CARPETA_DATOS, "Respaldos")
MAX_COPIAS_DEFECTO = 30            # copias que se conservan en cada carpeta
MINUTOS_ENTRE_AUTOMATICOS = 30     # evita respaldos repetidos al entrar y salir seguido
_PATRON = re.compile(r"^copytec_(\d{4}-\d{2}-\d{2})_(\d{6})(?:_(.+))?\.db$")
_TABLAS_NECESARIAS = {"Usuarios", "Productos", "Ticket", "Turnos", "Movimientos_Inventario"}
MOTIVOS = {"manual": "Manual", "cierre_turno": "Cierre de turno", "salida": "Al salir",
           "arranque": "Al abrir el programa", "antes_de_restaurar": "Antes de restaurar"}


class ErrorRespaldo(Exception):
    """Error que se puede mostrar tal cual al usuario."""


# ── Ajustes (archivo JSON en la carpeta de datos, no en la base) ──────────────
def leer_ajustes():
    ajustes = {"carpeta_extra": None, "automatico": True, "max_copias": MAX_COPIAS_DEFECTO}
    try:
        with open(AJUSTES_PATH, encoding="utf-8") as f:
            ajustes.update(json.load(f))
    except (OSError, ValueError):
        pass
    return ajustes


def guardar_ajustes(**cambios):
    ajustes = leer_ajustes()
    ajustes.update(cambios)
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    with open(AJUSTES_PATH, "w", encoding="utf-8") as f:
        json.dump(ajustes, f, ensure_ascii=False, indent=2)


def carpeta_local():
    os.makedirs(CARPETA_LOCAL, exist_ok=True)
    return CARPETA_LOCAL


def carpeta_extra():
    return leer_ajustes()["carpeta_extra"] or None


def configurar_carpeta_extra(ruta):
    """Elige (o quita, con None) la carpeta adicional: una USB o una carpeta de OneDrive/Google Drive."""
    if ruta:
        try:
            os.makedirs(ruta, exist_ok=True)
            prueba = os.path.join(ruta, ".prueba_copytec")
            with open(prueba, "w") as f:
                f.write("ok")
            os.remove(prueba)
        except OSError as e:
            raise ErrorRespaldo(f"No se puede guardar en esa carpeta:\n{e}") from None
        if os.path.abspath(ruta) == os.path.abspath(carpeta_local()):
            raise ErrorRespaldo("Elige una carpeta distinta a la de este equipo (una USB o la nube).")
    guardar_ajustes(carpeta_extra=ruta or None)


def tamano_legible(n):
    for unidad in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unidad == "GB":
            return f"{n:.0f} {unidad}" if unidad == "bytes" else f"{n:.1f} {unidad}"
        n /= 1024


# ── Piezas internas ───────────────────────────────────────────────────────────
def _copiar_sqlite(origen, destino):
    """Copia SEGURA de una base SQLite (aunque esté en uso): usa la API de respaldo de SQLite."""
    src = sqlite3.connect(origen)
    dst = sqlite3.connect(destino)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


def _verificar(ruta):
    """La copia debe abrirse y pasar la revisión de integridad; devuelve las tablas que tiene."""
    try:
        con = sqlite3.connect(ruta)
        try:
            resultado = con.execute("PRAGMA integrity_check").fetchone()[0]
            tablas = {f[0] for f in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        finally:
            con.close()
    except sqlite3.Error:
        raise ErrorRespaldo("El archivo no es una base de datos válida.") from None
    if resultado != "ok":
        raise ErrorRespaldo("El archivo está dañado (no pasó la revisión de integridad).")
    return tablas


def _nombre_nuevo(carpeta, motivo):
    base = f"copytec_{datetime.now().strftime('%Y-%m-%d_%H%M%S')}_{motivo}"
    nombre, n = f"{base}.db", 2
    while os.path.exists(os.path.join(carpeta, nombre)):
        nombre, n = f"{base}-{n}.db", n + 1
    return nombre


def _limpiar(carpeta, maximo):
    """Conserva solo las `maximo` copias más recientes de la carpeta."""
    try:
        nombres = sorted((n for n in os.listdir(carpeta) if _PATRON.match(n)), reverse=True)
    except OSError:
        return
    for viejo in nombres[maximo:]:
        try:
            os.remove(os.path.join(carpeta, viejo))
        except OSError:
            pass


def _listar_carpeta(carpeta):
    filas = []
    try:
        nombres = os.listdir(carpeta)
    except OSError:
        return filas
    for n in nombres:
        m = _PATRON.match(n)
        if not m:
            continue
        ruta = os.path.join(carpeta, n)
        try:
            fecha = datetime.strptime(f"{m.group(1)} {m.group(2)}", "%Y-%m-%d %H%M%S")
            tamano = os.path.getsize(ruta)
        except (ValueError, OSError):
            continue
        motivo = (m.group(3) or "manual").split("-")[0] if m.group(3) else "manual"
        filas.append({"ruta": ruta, "nombre": n, "fecha": fecha, "tamano": tamano,
                      "motivo": MOTIVOS.get(motivo, motivo)})
    return sorted(filas, key=lambda f: f["nombre"], reverse=True)


# ── Respaldo ──────────────────────────────────────────────────────────────────
def hacer_respaldo(motivo="manual"):
    """Crea una copia verificada en la carpeta local y, si está configurada, en la carpeta extra.
    Devuelve {'archivo', 'extra', 'errores'}. Si falla la copia local, lanza ErrorRespaldo."""
    if not os.path.exists(DB_PATH):
        raise ErrorRespaldo("Todavía no hay base de datos que respaldar.")
    local = carpeta_local()
    nombre = _nombre_nuevo(local, motivo)
    final, tmp = os.path.join(local, nombre), os.path.join(local, nombre + ".tmp")
    try:
        _copiar_sqlite(DB_PATH, tmp)
        _verificar(tmp)
        os.replace(tmp, final)
    except (OSError, sqlite3.Error) as e:
        raise ErrorRespaldo(f"No se pudo crear la copia en esta computadora:\n{e}") from None
    except ErrorRespaldo:
        raise
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass

    ajustes = leer_ajustes()
    errores, extra_ok = [], None
    extra = ajustes["carpeta_extra"]
    if extra:
        try:
            os.makedirs(extra, exist_ok=True)
            destino = os.path.join(extra, nombre)
            shutil.copy2(final, destino + ".tmp")
            os.replace(destino + ".tmp", destino)
            extra_ok = destino
            _limpiar(extra, ajustes["max_copias"])
        except OSError:
            errores.append(f"No se pudo copiar a la carpeta adicional:\n{extra}\n"
                           f"¿Está conectada la USB o disponible la carpeta?")
    _limpiar(local, ajustes["max_copias"])
    return {"archivo": final, "extra": extra_ok, "errores": errores}


def ultimo_respaldo():
    copias = _listar_carpeta(carpeta_local())
    return copias[0] if copias else None


def listar():
    return _listar_carpeta(carpeta_local())


def respaldo_automatico(motivo, forzar=False):
    """Para usar al cerrar turno / salir. NUNCA lanza errores (no debe estorbar el cierre).
    Devuelve un texto de aviso si algo falló, o None si todo salió bien (o no tocaba)."""
    try:
        if not leer_ajustes()["automatico"]:
            return None
        if not forzar:
            ultimo = ultimo_respaldo()
            if ultimo and datetime.now() - ultimo["fecha"] < timedelta(minutes=MINUTOS_ENTRE_AUTOMATICOS):
                return None
        res = hacer_respaldo(motivo)
        return "\n\n".join(res["errores"]) or None
    except ErrorRespaldo as e:
        return f"No se pudo hacer el respaldo automático.\n{e}"
    except Exception as e:                    # cualquier imprevisto: avisar, no romper
        return f"No se pudo hacer el respaldo automático.\n{e}"


def respaldo_si_toca(horas=24):
    """Red de seguridad al abrir el programa: respalda si la última copia tiene más de `horas`."""
    try:
        ultimo = ultimo_respaldo()
        if ultimo and datetime.now() - ultimo["fecha"] < timedelta(hours=horas):
            return None
    except Exception:
        pass
    return respaldo_automatico("arranque", forzar=True)


def guardar_copia_en(ruta_destino):
    """Exporta una copia verificada a cualquier lugar (por ejemplo, directo a una USB)."""
    try:
        _copiar_sqlite(DB_PATH, ruta_destino)
        _verificar(ruta_destino)
    except (OSError, sqlite3.Error) as e:
        raise ErrorRespaldo(f"No se pudo guardar la copia:\n{e}") from None


# ── Restauración ──────────────────────────────────────────────────────────────
def validar_archivo(ruta):
    """Comprueba que sea una copia de CopyTec sana. Devuelve su fecha de modificación (datetime)."""
    if not os.path.isfile(ruta):
        raise ErrorRespaldo("No se encontró el archivo.")
    tablas = _verificar(ruta)
    faltan = _TABLAS_NECESARIAS - tablas
    if faltan:
        raise ErrorRespaldo("Ese archivo no parece una copia de CopyTec "
                            f"(le faltan datos: {', '.join(sorted(faltan))}).")
    return datetime.fromtimestamp(os.path.getmtime(ruta))


def restaurar(ruta):
    """REEMPLAZA la base actual por la copia. Antes guarda una copia del estado actual por seguridad."""
    validar_archivo(ruta)
    if os.path.abspath(ruta) == os.path.abspath(DB_PATH):
        raise ErrorRespaldo("Ese archivo es la base de datos actual.")
    if os.path.exists(DB_PATH):
        hacer_respaldo("antes_de_restaurar")           # si esto falla, no se restaura nada
    try:
        _copiar_sqlite(ruta, DB_PATH)                  # copia → base viva, con la API segura de SQLite
    except (OSError, sqlite3.Error) as e:
        raise ErrorRespaldo(f"No se pudo restaurar:\n{e}") from None
    inicializar_db()                                   # actualiza columnas si la copia es de una versión anterior