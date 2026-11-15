# controladores/dinero.py - Utilidades para montos y cantidades (se usan en todo el POS)
import math


def _parsear(texto, escribe, sujeto, valido, negativo, ejemplo):
    limpio = texto.strip().replace("$", "").replace(",", "").replace(" ", "")
    if limpio == "":
        raise ValueError(f"Escribe {escribe} (pon 0 si no hay).")
    try:
        valor = float(limpio)
    except ValueError:
        raise ValueError(f"{sujeto} no es {valido}. Usa solo números, por ejemplo {ejemplo}.") from None
    if not math.isfinite(valor):
        raise ValueError(f"{sujeto} no es {valido}. Usa solo números, por ejemplo {ejemplo}.")
    if valor < 0:
        raise ValueError(f"{sujeto} no puede ser {negativo}.")
    return round(valor, 2)


def parsear_monto(texto):
    """"$1,250.50" / "200" / " 0 " -> número con 2 decimales. Lanza ValueError con mensaje listo para mostrar."""
    return _parsear(texto, "un monto", "El monto", "válido", "negativo", "200 o 200.50")


def parsear_cantidad(texto):
    """Igual que parsear_monto pero para cantidades (existencias, mínimos...)."""
    return _parsear(texto, "una cantidad", "La cantidad", "válida", "negativa", "10 o 2.5")


def formato(monto):
    """1234.5 -> '$1,234.50'"""
    return f"${monto:,.2f}"