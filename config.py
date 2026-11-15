# config.py - Configuración del programa
import os

# La base de datos vive en una carpeta del usuario de Windows:
#   C:\Users\<usuario>\AppData\Roaming\CopyTec\copytec.db
# Así no se pierde al actualizar el programa y no depende de dónde esté el .exe.
CARPETA_DATOS = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "CopyTec")
DB_PATH = os.path.join(CARPETA_DATOS, "copytec.db")