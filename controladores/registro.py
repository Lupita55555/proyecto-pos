# controladores/registro.py - Registro de errores inesperados.
# En la PC del cliente no hay terminal: si algo falla, el error se guarda en
#   C:\Users\<usuario>\AppData\Roaming\CopyTec\errores.log
# y se le avisa al usuario sin cerrar el programa. Sirve para dar soporte a distancia.
import logging
import os
import sys
import traceback
from logging.handlers import RotatingFileHandler

from config import CARPETA_DATOS

RUTA_LOG = os.path.join(CARPETA_DATOS, "errores.log")
_logger = None
_mostrando_aviso = False


def _obtener_logger():
    global _logger
    if _logger is None:
        os.makedirs(CARPETA_DATOS, exist_ok=True)
        _logger = logging.getLogger("copytec")
        _logger.setLevel(logging.ERROR)
        manejador = RotatingFileHandler(RUTA_LOG, maxBytes=512 * 1024, backupCount=3, encoding="utf-8")
        manejador.setFormatter(logging.Formatter("%(asctime)s\n%(message)s\n" + "-" * 70))
        _logger.addHandler(manejador)
    return _logger


def registrar(tipo, error, tb):
    """Guarda el error completo en el archivo de registro. Nunca lanza excepciones."""
    try:
        _obtener_logger().error("".join(traceback.format_exception(tipo, error, tb)))
    except Exception:
        pass


def _avisar(error):
    """Avisa al usuario (una sola ventana a la vez, para no apilar avisos si el error se repite)."""
    global _mostrando_aviso
    if _mostrando_aviso:
        return
    _mostrando_aviso = True
    try:
        from tkinter import messagebox
        messagebox.showerror(
            "Ocurrió un error inesperado",
            "Algo no salió como se esperaba. El programa sigue abierto.\n\n"
            f"Detalle: {error}\n\n"
            "Si se repite, avisa a quien instaló el sistema y mándale este archivo:\n"
            f"{RUTA_LOG}")
    except Exception:
        pass
    finally:
        _mostrando_aviso = False


def instalar(root):
    """Llamar una vez, justo después de crear la ventana raíz:  registro.instalar(root)"""
    def en_tk(tipo, error, tb):          # errores dentro de botones, teclas, after(), etc.
        registrar(tipo, error, tb)
        _avisar(error)

    def global_(tipo, error, tb):        # cualquier otro error no capturado
        registrar(tipo, error, tb)
        sys.__excepthook__(tipo, error, tb)

    root.report_callback_exception = en_tk
    sys.excepthook = global_