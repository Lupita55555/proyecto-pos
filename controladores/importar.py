# controladores/importar.py - Importar el inventario inicial desde un Excel (.xlsx)
#
# Flujo: analizar(ruta)  -> NO escribe nada; revisa cada fila y arma un resumen.
#        importar(analisis, id_usuario) -> guarda las filas válidas en UNA transacción.
import csv
import os
import re
import shutil
import sys
import unicodedata
from decimal import Decimal

from controladores import productos as c_prod
from db.conexion import transaccion
from modelos import catalogos as m_cat
from modelos import importar as m_imp
from modelos import inventario as m_inv
from modelos import productos as m_prod

MAX_FILAS = 5000             # tope de filas con datos por archivo
MAX_VACIAS_SEGUIDAS = 1000   # deja de leer si hay tantas filas vacías seguidas (hojas con formato hasta abajo)
MAX_NOMBRE_CATALOGO = 60

OK, ERROR, OMITIDA = "OK", "ERROR", "OMITIDA"

# clave interna -> encabezado de la plantilla (plantilla_inventario_copytec.xlsx)
COLUMNAS = {
    "codigo": "Código de barras", "descripcion": "Descripción", "departamento": "Departamento",
    "proveedor": "Proveedor", "se_vende": "Se vende", "costo": "Precio costo",
    "venta": "Precio venta", "mayoreo": "Precio mayoreo", "iva": "Cobra IVA",
    "inventario": "Usa inventario", "existencia": "Existencia", "minimo": "Mínimo",
    "maximo": "Máximo",
}
OBLIGATORIAS = ("codigo", "descripcion", "se_vende", "costo", "venta")

_SI = {"si", "s", "1", "true", "verdadero", "yes", "y"}
_NO = {"no", "n", "0", "false", "falso"}
_PIEZA = {"pieza", "piezas", "pza", "pzas", "unidad", "unidades"}
_GRANEL = {"granel", "a granel"}
_NOTACION_CIENTIFICA = re.compile(r"^\d+(\.\d+)?[eE][+-]?\d+$")


class ErrorImportacion(Exception):
    """Error que se le puede mostrar tal cual al usuario."""


# ── Lectura del Excel ─────────────────────────────────────────────────────────
def _norm(texto):
    """Minúsculas, sin acentos y sin espacios de más: para comparar encabezados y valores."""
    if texto is None:
        return ""
    s = unicodedata.normalize("NFD", str(texto))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.casefold().split())


_ENCABEZADOS = {_norm(v): k for k, v in COLUMNAS.items()}


def _texto(valor):
    """Valor de una celda -> texto limpio. Devuelve (texto, era_numero)."""
    if valor is None:
        return "", False
    if isinstance(valor, bool):
        return ("Sí" if valor else "No"), False
    if isinstance(valor, int):
        return str(valor), True
    if isinstance(valor, float):
        if valor != valor or valor in (float("inf"), float("-inf")):
            return str(valor), True
        if valor.is_integer():
            return str(int(valor)), True
        return format(Decimal(repr(valor)), "f"), True      # sin notación científica
    return str(valor).strip(), False


def leer_excel(ruta):
    """Devuelve (nombre_hoja, filas) con filas = [(numero_fila, {clave: texto}), ...].
    Salta las filas totalmente vacías. Lanza ErrorImportacion si el archivo no sirve."""
    try:
        import openpyxl
    except ImportError:
        raise ErrorImportacion("Falta instalar openpyxl (pip install openpyxl).") from None

    try:
        wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    except FileNotFoundError:
        raise ErrorImportacion("No se encontró el archivo.") from None
    except PermissionError:
        raise ErrorImportacion("No se pudo abrir el archivo. Si lo tienes abierto en Excel, "
                               "ciérralo e inténtalo de nuevo.") from None
    except Exception:
        raise ErrorImportacion("No se pudo leer el archivo. Debe ser un Excel .xlsx "
                               "(no .xls ni .csv). Usa la plantilla de CopyTec.") from None

    try:
        hoja = next((n for n in wb.sheetnames if _norm(n) == "productos"), wb.sheetnames[0])
        filas_xl = wb[hoja].iter_rows(values_only=True)
        encabezado = next(filas_xl, None)
        if not encabezado:
            raise ErrorImportacion("La hoja está vacía. Usa la plantilla de CopyTec.")

        columna = {}                                   # clave -> posición en la fila
        for pos, nombre in enumerate(encabezado):
            clave = _ENCABEZADOS.get(_norm(nombre))
            if clave and clave not in columna:
                columna[clave] = pos
        faltan = [COLUMNAS[k] for k in OBLIGATORIAS if k not in columna]
        if faltan:
            raise ErrorImportacion("Faltan estas columnas en la hoja «%s»: %s.\n"
                                   "No cambies los encabezados de la plantilla." % (hoja, ", ".join(faltan)))

        filas, vacias = [], 0
        for num, fila in enumerate(filas_xl, start=2):
            datos, hay_datos, numericos = {}, False, set()
            for clave in COLUMNAS:
                pos = columna.get(clave)
                valor = fila[pos] if (pos is not None and pos < len(fila)) else None
                texto, era_numero = _texto(valor)
                datos[clave] = texto
                if texto != "":
                    hay_datos = True
                    if era_numero:
                        numericos.add(clave)
            if not hay_datos:
                vacias += 1
                if vacias >= MAX_VACIAS_SEGUIDAS:
                    break
                continue
            vacias = 0
            datos["_numericos"] = numericos
            filas.append((num, datos))
            if len(filas) > MAX_FILAS:
                raise ErrorImportacion(f"El archivo tiene más de {MAX_FILAS} productos. "
                                       "Divídelo en varios archivos.")
        return hoja, filas
    finally:
        wb.close()


# ── Análisis (no escribe nada) ────────────────────────────────────────────────
def _booleano(texto, campo, por_defecto=True):
    t = _norm(texto)
    if t == "":
        return por_defecto
    if t in _SI:
        return True
    if t in _NO:
        return False
    raise ErrorImportacion(f"{campo}: escribe Sí o No.")


def _catalogo(texto, campo):
    nombre = " ".join(texto.split())
    if len(nombre) > MAX_NOMBRE_CATALOGO:
        raise ErrorImportacion(f"{campo}: el nombre es muy largo (máximo {MAX_NOMBRE_CATALOGO} caracteres).")
    return nombre


def _revisar_fila(c, num, existentes, vistos):
    """Devuelve (estado, mensaje, datos_limpios). `c` = textos de la fila."""
    codigo = c["codigo"].strip()
    if codigo:
        if codigo in vistos:
            return ERROR, f"Código repetido: ya aparece en la fila {vistos[codigo]}.", None
        vistos[codigo] = num
        if codigo in existentes:
            if existentes[codigo]:
                return OMITIDA, "Ya existe en el sistema (se omite).", None
            return OMITIDA, ("Existe un producto eliminado con ese código (se omite). "
                             "Reactívalo desde Productos."), None
        if _NOTACION_CIENTIFICA.match(codigo):
            return ERROR, ("El código parece notación científica de Excel. Formatea la columna como "
                           "Texto y vuelve a escribirlo."), None
    try:
        se_vende = _norm(c["se_vende"])
        if se_vende in _PIEZA:
            tipo = c_prod.UNIDAD
        elif se_vende in _GRANEL:
            tipo = c_prod.GRANEL
        else:
            raise ErrorImportacion("Se vende: escribe Pieza o Granel.")
        if c["costo"] == "":
            raise ErrorImportacion("Precio costo: es obligatorio (si no lo sabes, pon 0).")
        if c["venta"] == "":
            raise ErrorImportacion("Precio venta: es obligatorio.")
        iva = _booleano(c["iva"], "Cobra IVA")
        usa_inv = _booleano(c["inventario"], "Usa inventario")
        departamento = _catalogo(c["departamento"], "Departamento")
        proveedor = _catalogo(c["proveedor"], "Proveedor")

        datos = c_prod.validar({
            "codigo_barras": codigo, "descripcion": c["descripcion"], "tipo_venta": tipo,
            "precio_costo": c["costo"], "porcentaje_ganancia": "", "precio_venta": c["venta"],
            "precio_mayoreo": c["mayoreo"], "id_departamento": None, "id_proveedor": None,
            "aplica_iva": iva, "utiliza_inventario": usa_inv,
            "existencia_actual": c["existencia"], "stock_minimo": c["minimo"],
            "stock_maximo": c["maximo"],
        })
    except (ErrorImportacion, c_prod.ErrorProducto) as e:
        return ERROR, str(e), None
    datos["_departamento"], datos["_proveedor"] = departamento, proveedor
    return OK, "", datos


def analizar(ruta):
    """Lee y revisa el Excel SIN guardar nada. Devuelve el análisis:
      filas: lista de {fila, codigo, descripcion, estado (OK/ERROR/OMITIDA), mensaje, datos,
                       departamento, proveedor}
      validas / errores / omitidas / total, departamentos_nuevos, proveedores_nuevos, avisos."""
    hoja, filas_xl = leer_excel(ruta)
    existentes = m_imp.codigos_existentes()
    deps = {d["nombre"].casefold(): d["nombre"] for d in m_cat.listar("departamentos")}
    provs = {p["nombre"].casefold(): p["nombre"] for p in m_cat.listar("proveedores")}
    nuevos = {"departamentos": {}, "proveedores": {}}
    vistos, filas, codigos_numericos = {}, [], 0

    for num, c in filas_xl:
        estado, mensaje, datos = _revisar_fila(c, num, existentes, vistos)
        item = {"fila": num, "codigo": c["codigo"], "descripcion": c["descripcion"],
                "estado": estado, "mensaje": mensaje, "datos": None,
                "departamento": None, "proveedor": None}
        if estado == OK:
            if "codigo" in c["_numericos"]:
                codigos_numericos += 1
            for tipo, existentes_cat, clave in (("departamentos", deps, "_departamento"),
                                                ("proveedores", provs, "_proveedor")):
                nombre = datos.pop(clave)
                if nombre:
                    k = nombre.casefold()
                    if k in existentes_cat:
                        nombre = existentes_cat[k]               # usa la escritura que ya existe
                    else:
                        nombre = nuevos[tipo].setdefault(k, nombre)   # primera escritura del archivo
                item["departamento" if tipo == "departamentos" else "proveedor"] = nombre or None
            item["datos"] = datos
        filas.append(item)

    avisos = []
    if codigos_numericos:
        avisos.append(f"{codigos_numericos} código(s) venían como número en el Excel. Si alguno debía "
                      "empezar con ceros, formatea la columna como Texto y corrígelo.")
    return {
        "archivo": os.path.basename(ruta), "hoja": hoja, "filas": filas, "total": len(filas),
        "validas": sum(1 for f in filas if f["estado"] == OK),
        "errores": sum(1 for f in filas if f["estado"] == ERROR),
        "omitidas": sum(1 for f in filas if f["estado"] == OMITIDA),
        "departamentos_nuevos": sorted(nuevos["departamentos"].values(), key=str.casefold),
        "proveedores_nuevos": sorted(nuevos["proveedores"].values(), key=str.casefold),
        "avisos": avisos,
    }


# ── Importación (escribe, todo en una transacción) ────────────────────────────
def importar(analisis, id_usuario):
    """Guarda las filas válidas. Si algo falla NO se guarda nada. Devuelve un resumen."""
    validas = [f for f in analisis["filas"] if f["estado"] == OK]
    if not validas:
        raise ErrorImportacion("No hay filas válidas para importar.")
    res = {"importados": 0, "omitidos": 0, "con_existencia": 0,
           "departamentos_creados": 0, "proveedores_creados": 0}
    try:
        with transaccion() as conn:
            ids = {"departamentos": m_imp.catalogo(conn, "departamentos"),
                   "proveedores": m_imp.catalogo(conn, "proveedores")}

            def resolver(tipo, nombre):
                if not nombre:
                    return None
                clave = nombre.casefold()
                if clave not in ids[tipo]:
                    ids[tipo][clave] = m_imp.crear_catalogo(conn, tipo, nombre)
                    res[tipo + "_creados"] += 1
                return ids[tipo][clave]

            for f in validas:
                d = dict(f["datos"])
                if m_imp.codigo_existe(conn, d["codigo_barras"]):   # alguien lo creó mientras tanto
                    res["omitidos"] += 1
                    continue
                d["id_departamento"] = resolver("departamentos", f["departamento"])
                d["id_proveedor"] = resolver("proveedores", f["proveedor"])
                id_producto = m_prod.insertar(conn, d)
                if d["utiliza_inventario"] and d["existencia_actual"] > 0:
                    m_inv.registrar_movimiento(conn, id_producto, "ENTRADA", d["existencia_actual"],
                                               d["existencia_actual"], "Inventario inicial", id_usuario)
                    res["con_existencia"] += 1
                res["importados"] += 1
    except Exception as e:
        raise ErrorImportacion(f"No se pudo importar. No se guardó nada.\n\n{e}") from None
    return res


# ── Utilidades ────────────────────────────────────────────────────────────────
def guardar_problemas_csv(ruta, analisis):
    """CSV (se abre en Excel) con las filas con error u omitidas y su motivo."""
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Fila", "Código de barras", "Descripción", "Estado", "Motivo"])
        for fila in analisis["filas"]:
            if fila["estado"] != OK:
                w.writerow([fila["fila"], fila["codigo"], fila["descripcion"],
                            "Error" if fila["estado"] == ERROR else "Omitida", fila["mensaje"]])


def ruta_plantilla():
    """Ubicación de plantilla_inventario_copytec.xlsx (también dentro del .exe de PyInstaller)."""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "plantilla_inventario_copytec.xlsx")


def copiar_plantilla(destino):
    origen = ruta_plantilla()
    if not os.path.exists(origen):
        raise ErrorImportacion("No se encontró la plantilla (plantilla_inventario_copytec.xlsx) "
                               "junto al programa.")
    shutil.copyfile(origen, destino)
