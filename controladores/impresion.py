# controladores/impresion.py - Imprime el ticket (texto plano) por una impresora de Windows
#
# Sin comandos ESC/POS: se manda el texto a una impresora instalada en Windows (la térmica con su
# controlador, o "Microsoft Print to PDF" para probar). No abre el cajón ni corta el papel.
# El ticket solo se imprime cuando el cajero lo pide (F1 al cobrar o el botón Imprimir).
# La impresora y el ancho del papel se eligen desde el programa (botón "⚙ Impresora") y se guardan
# en impresora.json dentro de la carpeta de datos de CopyTec.
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime

from config import CARPETA_DATOS

ARCHIVO_CONFIG = os.path.join(CARPETA_DATOS, "impresora.json")
PAPELES = {"58 mm": 32, "80 mm": 42}       # caracteres por línea según el papel
PAPEL_DEFECTO = "58 mm"
SIN_ELEGIR = "(Predeterminada de Windows)"


class ErrorImpresion(Exception):
    """Error que se puede mostrar tal cual al usuario."""


def disponible():
    return sys.platform.startswith("win")


def _sin_ventana():
    return getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ── Configuración ─────────────────────────────────────────────────────────────
def leer_config():
    """{'impresora': '' (= predeterminada) o nombre, 'papel': '58 mm' | '80 mm', 'ancho': int}."""
    cfg = {"impresora": "", "papel": PAPEL_DEFECTO}
    try:
        with open(ARCHIVO_CONFIG, encoding="utf-8") as f:
            datos = json.load(f)
        if isinstance(datos.get("impresora"), str):
            cfg["impresora"] = datos["impresora"].strip()
        if datos.get("papel") in PAPELES:
            cfg["papel"] = datos["papel"]
    except (OSError, ValueError, AttributeError):
        pass
    cfg["ancho"] = PAPELES[cfg["papel"]]
    return cfg


def guardar_config(impresora, papel):
    if papel not in PAPELES:
        raise ErrorImpresion("Papel no válido.")
    impresora = "" if impresora in ("", SIN_ELEGIR) else impresora.strip()
    try:
        os.makedirs(CARPETA_DATOS, exist_ok=True)
        with open(ARCHIVO_CONFIG, "w", encoding="utf-8") as f:
            json.dump({"impresora": impresora, "papel": papel}, f, ensure_ascii=False)
    except OSError as e:
        raise ErrorImpresion(f"No se pudo guardar la configuración: {e}") from None


def listar_impresoras():
    """Nombres de las impresoras instaladas en Windows ([] si no se pueden leer)."""
    if not disponible():
        return []
    comandos = (["powershell", "-NoProfile", "-Command", "Get-Printer | Select-Object -ExpandProperty Name"],
                ["wmic", "printer", "get", "name"])
    for i, cmd in enumerate(comandos):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=15, creationflags=_sin_ventana())
        except (OSError, subprocess.TimeoutExpired):
            continue
        lineas = [l.strip() for l in r.stdout.splitlines() if l.strip()]
        if i == 1 and lineas and lineas[0].lower() == "name":
            lineas = lineas[1:]
        if r.returncode == 0 and lineas:
            return lineas
    return []


# ── Impresión ─────────────────────────────────────────────────────────────────
# Se imprime con el sistema de impresión de Windows (System.Drawing.Printing, vía PowerShell, que
# viene en todo Windows) con fuente monoespaciada Courier New para que las columnas queden alineadas.
# Funciona con cualquier impresora instalada (la térmica con su controlador o "Microsoft Print to PDF").
_SCRIPT_PS = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$global:lineas = @(Get-Content -LiteralPath $env:CT_ARCHIVO -Encoding UTF8)
$global:fuente = New-Object System.Drawing.Font('Courier New', [single]$env:CT_FUENTE)
$global:pos = 0
$doc = New-Object System.Drawing.Printing.PrintDocument
if ($env:CT_IMPRESORA) {
    $doc.PrinterSettings.PrinterName = $env:CT_IMPRESORA
    if (-not $doc.PrinterSettings.IsValid) { throw ('No se encontró la impresora: ' + $env:CT_IMPRESORA) }
}
if ($env:CT_SALIDA) {
    $doc.PrinterSettings.PrintToFile = $true
    $doc.PrinterSettings.PrintFileName = $env:CT_SALIDA
}
$doc.DefaultPageSettings.Margins = New-Object System.Drawing.Printing.Margins(4, 4, 4, 4)
$doc.DocumentName = 'Ticket CopyTec'
$doc.add_PrintPage({
    param($remitente, $e)
    $y = $e.MarginBounds.Top
    $alto = $global:fuente.GetHeight($e.Graphics)
    while ($global:pos -lt $global:lineas.Count -and ($y + $alto) -le $e.MarginBounds.Bottom) {
        $e.Graphics.DrawString($global:lineas[$global:pos], $global:fuente, [System.Drawing.Brushes]::Black, $e.MarginBounds.Left, $y)
        $y += $alto
        $global:pos++
    }
    $e.HasMorePages = ($global:pos -lt $global:lineas.Count)
})
$doc.Print()
"""


def imprimir_texto(texto, impresora=None):
    """Manda el texto a la impresora (la de la configuración si no se indica). Lanza ErrorImpresion.
    Con impresoras "PDF" (p. ej. Microsoft Print to PDF) guarda el archivo directo, sin ventana de
    "guardar como", y devuelve su ruta; con una impresora real devuelve None."""
    if not disponible():
        raise ErrorImpresion("La impresión solo funciona en Windows.")
    if not (texto or "").strip():
        raise ErrorImpresion("No hay nada que imprimir.")
    cfg = leer_config()
    impresora = cfg["impresora"] if impresora is None else impresora
    salida = ""
    if "pdf" in (impresora or "").lower():
        carpeta = os.path.join(CARPETA_DATOS, "tickets_pdf")
        try:
            os.makedirs(carpeta, exist_ok=True)
        except OSError as e:
            raise ErrorImpresion(f"No se pudo crear la carpeta de PDF: {e}") from None
        salida = os.path.join(carpeta, f"ticket_{datetime.now():%Y%m%d_%H%M%S}.pdf")
    fuente = 7 if cfg["ancho"] <= 32 else 8           # 58 mm: 32 columnas; 80 mm: 42 columnas
    fd, ruta = tempfile.mkstemp(prefix="ticket_", suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8-sig", newline="\r\n") as f:
            f.write(texto if texto.endswith("\n") else texto + "\n")
        entorno = dict(os.environ, CT_ARCHIVO=ruta, CT_IMPRESORA=impresora or "", CT_FUENTE=str(fuente), CT_SALIDA=salida)
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                                "-Command", _SCRIPT_PS],
                               env=entorno, capture_output=True, text=True, timeout=90,
                               creationflags=_sin_ventana())
        except subprocess.TimeoutExpired:
            raise ErrorImpresion("La impresora tardó demasiado en responder. Revisa que esté encendida y sin "
                                 "trabajos atorados, y vuelve a intentar.") from None
        except OSError as e:
            raise ErrorImpresion(f"No se pudo usar PowerShell para imprimir: {e}") from None
        if r.returncode != 0:
            detalle = " ".join((r.stderr or r.stdout or "").split())[:200]
            raise ErrorImpresion("Windows no pudo imprimir. Revisa que la impresora esté instalada y encendida, "
                                 "y elígela en «⚙ Impresora»." + (f"\n\nDetalle: {detalle}" if detalle else ""))
    finally:
        try:
            os.remove(ruta)
        except OSError:
            pass
    return salida or None


def imprimir_ticket(folio, copia=False):
    from controladores.ticket import texto_ticket          # import tardío: evita ciclos
    return imprimir_texto(texto_ticket(folio, ancho=leer_config()["ancho"], copia=copia))


def texto_prueba():
    ancho = leer_config()["ancho"]
    return "\n".join(["CopyTec".center(ancho), "PRUEBA DE IMPRESION".center(ancho), "-" * ancho,
                      "Acentos: áéíóú ñ ¡¿", "Si lees esto completo,", "la impresora está lista.",
                      "-" * ancho])
