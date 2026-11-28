# controladores/reportes.py - Reportes administrativos: arman columnas, filas y totales
import csv
from datetime import date, datetime

from controladores.venta import IVA_TASA
from modelos import reportes as m

MAX_MAS_VENDIDOS = 100


class ErrorReporte(Exception):
    """Error que se puede mostrar tal cual al usuario."""


def _r(x):
    return round(float(x or 0), 2)


def _fmt(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


def hoy_txt():
    return date.today().strftime("%d/%m/%Y")


def inicio_mes_txt():
    return date.today().replace(day=1).strftime("%d/%m/%Y")


def periodo(desde_txt, hasta_txt):
    """('2026-11-01', '2026-11-27') a partir de textos dd/mm/aaaa."""
    try:
        desde = datetime.strptime(desde_txt.strip(), "%d/%m/%Y")
        hasta = datetime.strptime(hasta_txt.strip(), "%d/%m/%Y")
    except ValueError:
        raise ErrorReporte("Fecha no válida. Usa día/mes/año, por ejemplo 15/11/2026.") from None
    if desde > hasta:
        raise ErrorReporte("La fecha inicial es posterior a la final.")
    return desde.strftime("%Y-%m-%d"), hasta.strftime("%Y-%m-%d")


def _dmy(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[0:4]}"


# Cada reporte devuelve {'columnas': [(titulo, ancho, alineacion)], 'filas': [tuplas de texto],
#                        'totales': tupla o None, 'resumen': texto}
def ventas_por_dia(desde_txt, hasta_txt):
    desde, hasta = periodo(desde_txt, hasta_txt)
    dias = {}

    def dia(f):
        return dias.setdefault(f, {"tickets": 0, "ventas": 0.0, "iva": 0.0, "ganancia": 0.0, "dev": 0.0,
                                   "iva_dev": 0.0})
    for f in m.tickets_por_dia(desde, hasta):
        d = dia(f["fecha"]); d["tickets"], d["ventas"], d["iva"] = f["tickets"], f["ventas"], f["iva"]
    for f in m.ganancia_por_dia(desde, hasta):
        dia(f["fecha"])["ganancia"] = f["ganancia"]
    for f in m.devoluciones_detalle(desde, hasta):
        d = dia(f["fecha"])
        d["dev"] += f["monto"]
        if f["aplica_iva"]:                       # igual que el Corte: IVA incluido en el precio
            d["iva_dev"] += round(f["monto"] * IVA_TASA / (1 + IVA_TASA), 2)
    filas, tot = [], {"tickets": 0, "ventas": 0.0, "dev": 0.0, "neto": 0.0, "iva": 0.0, "ganancia": 0.0}
    for f in sorted(dias):
        d = dias[f]
        neto, iva = _r(d["ventas"] - d["dev"]), _r(d["iva"] - d["iva_dev"])
        filas.append((_dmy(f), d["tickets"], _r(d["ventas"]), _r(d["dev"]), neto, iva, _r(d["ganancia"])))
        tot["tickets"] += d["tickets"]; tot["ventas"] += d["ventas"]; tot["dev"] += d["dev"]
        tot["neto"] += neto; tot["iva"] += iva; tot["ganancia"] += d["ganancia"]
    pagos = {f["metodo"]: f["monto"] for f in m.pagos_por_metodo(desde, hasta)}
    return {
        "columnas": [("Fecha", 100, "center"), ("Tickets", 70, "center"), ("Ventas", 100, "e"),
                     ("Devoluciones", 100, "e"), ("Ventas netas", 110, "e"), ("IVA neto", 90, "e"),
                     ("Ganancia", 100, "e")],
        "filas": filas, "dinero": {2, 3, 4, 5, 6},
        "totales": ("TOTAL", tot["tickets"], _r(tot["ventas"]), _r(tot["dev"]), _r(tot["neto"]),
                    _r(tot["iva"]), _r(tot["ganancia"])) if filas else None,
        "resumen": (f"Cobrado en el periodo → Efectivo ${_r(pagos.get('EFECTIVO')):,.2f}   "
                    f"Tarjeta ${_r(pagos.get('TARJETA')):,.2f}   "
                    f"Transferencia ${_r(pagos.get('TRANSFERENCIA')):,.2f}.   "
                    "Las devoluciones se restan el día en que se hicieron."),
    }


def mas_vendidos(desde_txt, hasta_txt):
    desde, hasta = periodo(desde_txt, hasta_txt)
    datos = m.mas_vendidos(desde, hasta, MAX_MAS_VENDIDOS)
    filas = [(i, f["codigo"], f["descripcion"], _fmt(_r(f["unidades"])), _r(f["importe"]), _r(f["ganancia"]))
             for i, f in enumerate(datos, 1)]
    return {
        "columnas": [("#", 40, "center"), ("Código", 120, "w"), ("Producto", 300, "w"),
                     ("Unidades", 90, "e"), ("Importe", 100, "e"), ("Ganancia", 100, "e")],
        "filas": filas, "dinero": {4, 5}, "totales": None,
        "resumen": f"Top {MAX_MAS_VENDIDOS} por unidades vendidas (ya sin lo devuelto).",
    }


def por_cajero(desde_txt, hasta_txt):
    desde, hasta = periodo(desde_txt, hasta_txt)
    devs = {f["id_usuario"]: f["monto"] for f in m.devoluciones_por_cajero(desde, hasta)}
    datos = m.ventas_por_cajero(desde, hasta)
    filas = [(f["cajero"], f["tickets"], _r(f["ventas"]), _r(devs.get(f["id_usuario"], 0)),
              _r(f["ganancia"])) for f in datos]
    return {
        "columnas": [("Cajero", 200, "w"), ("Tickets", 80, "center"), ("Ventas", 110, "e"),
                     ("Devoluciones que procesó", 160, "e"), ("Ganancia", 110, "e")],
        "filas": filas, "dinero": {2, 3, 4},
        "totales": ("TOTAL", sum(f[1] for f in filas), _r(sum(f[2] for f in filas)),
                    _r(sum(f[3] for f in filas)), _r(sum(f[4] for f in filas))) if filas else None,
        "resumen": "Ventas = tickets cobrados del cajero. Las devoluciones se atribuyen a quien las procesó.",
    }


def compras(desde_txt, hasta_txt):
    desde, hasta = periodo(desde_txt, hasta_txt)
    datos = m.compras_por_proveedor(desde, hasta)
    filas = [(f["proveedor"], f["compras"], _r(f["total"])) for f in datos]
    return {
        "columnas": [("Proveedor", 300, "w"), ("Compras", 90, "center"), ("Total comprado", 130, "e")],
        "filas": filas, "dinero": {2},
        "totales": ("TOTAL", sum(f[1] for f in filas), _r(sum(f[2] for f in filas))) if filas else None,
        "resumen": "Compras registradas en el módulo Compras.",
    }


REPORTES = [("Ventas por día", ventas_por_dia), ("Más vendidos", mas_vendidos),
            ("Por cajero", por_cajero), ("Compras", compras)]


def a_texto(reporte):
    """Filas (y total) como texto listo para mostrar o exportar."""
    def celda(i, v):
        return f"{v:,.2f}" if i in reporte["dinero"] else str(v)
    filas = [tuple(celda(i, v) for i, v in enumerate(f)) for f in reporte["filas"]]
    if reporte["totales"]:
        filas.append(tuple(celda(i, v) for i, v in enumerate(reporte["totales"])))
    return filas


def guardar_csv(ruta, reporte):
    """CSV con utf-8-sig para que Excel abra bien los acentos. Los montos van sin separador de miles."""
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([c[0] for c in reporte["columnas"]])
        for fila in reporte["filas"] + ([reporte["totales"]] if reporte["totales"] else []):
            w.writerow(fila)
