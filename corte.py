import tkinter as tk
from tkinter import ttk

# ── Paleta ────────────────────────────────────────────────────────────────────
BG_MAIN     = "#f5f5f5"
BG_HEADER   = "#2c6e2c"   # verde oscuro del banner
BG_WHITE    = "#ffffff"
BG_EMPTY    = "#e8e8e8"   # fondo de filas vacías
BG_SEL_RED  = "#fdecea"   # fila resaltada en rojo
BORDER_RED  = "#e53935"

FG_WHITE    = "#ffffff"
FG_DARK     = "#1a1a1a"
FG_BLUE     = "#1565c0"
FG_GREEN    = "#2e7d32"
FG_RED      = "#c62828"
FG_GRAY     = "#757575"

FONT_TITLE  = ("Segoe UI", 13, "bold")
FONT_LABEL  = ("Segoe UI", 9)
FONT_BOLD   = ("Segoe UI", 9, "bold")
FONT_SMALL  = ("Segoe UI", 8)
FONT_SEC    = ("Segoe UI", 11, "bold")
FONT_TOTAL  = ("Segoe UI", 10, "bold")
FONT_INTRO  = ("Segoe UI", 9)

BTN_GRAY    = "#9e9e9e"

# ── Ventana ───────────────────────────────────────────────────────────────────
root = tk.Tk()
root.title("Corte")
root.geometry("780x720")
root.configure(bg=BG_MAIN)
root.resizable(True, True)

# ════════════════════════════════════════════════════════════════════════════════
# 1. ENCABEZADO
# ════════════════════════════════════════════════════════════════════════════════
header = tk.Frame(root, bg=BG_HEADER, height=34)
header.pack(fill="x")
header.pack_propagate(False)
tk.Label(header, text="  CORTE", bg=BG_HEADER, fg=FG_WHITE,
         font=FONT_TITLE).pack(side="left", pady=4)

# ════════════════════════════════════════════════════════════════════════════════
# 2. BARRA DE BOTONES
# ════════════════════════════════════════════════════════════════════════════════
btn_bar = tk.Frame(root, bg=BG_MAIN, pady=6)
btn_bar.pack(fill="x", padx=8)
for text in ("✂ Hacer corte de cajero", "📋 Hacer corte del día"):
    tk.Button(btn_bar, text=text, bg=BTN_GRAY, fg=FG_WHITE,
              font=FONT_SMALL, relief="flat", padx=10, pady=4,
              cursor="hand2").pack(side="left", padx=(0, 4))

# ════════════════════════════════════════════════════════════════════════════════
# 3. LÍNEA DE INTRODUCCIÓN
# ════════════════════════════════════════════════════════════════════════════════
intro = tk.Frame(root, bg=BG_MAIN)
intro.pack(fill="x", padx=12, pady=(0, 2))

intro_line1 = tk.Frame(intro, bg=BG_MAIN)
intro_line1.pack(anchor="w")
tk.Label(intro_line1, text="Corte de ", bg=BG_MAIN,
         font=FONT_INTRO, fg=FG_DARK).pack(side="left")
tk.Label(intro_line1, text="Administrador De La Tienda", bg=BG_MAIN,
         font=FONT_INTRO, fg=FG_BLUE, cursor="hand2").pack(side="left")
tk.Label(intro_line1, text=" iniciado el ", bg=BG_MAIN,
         font=FONT_INTRO, fg=FG_DARK).pack(side="left")
tk.Label(intro_line1, text="13/Ene/2026", bg=BG_MAIN,
         font=FONT_INTRO, fg=FG_BLUE, cursor="hand2").pack(side="left")
tk.Label(intro_line1, text=" de la ", bg=BG_MAIN,
         font=FONT_INTRO, fg=FG_DARK).pack(side="left")
tk.Label(intro_line1, text="Caja Principal", bg=BG_MAIN,
         font=FONT_INTRO, fg=FG_BLUE, cursor="hand2").pack(side="left")

tk.Label(intro, text="De 4:00 pm a 4:03 pm – (Turno Actual)",
         bg=BG_MAIN, font=FONT_SMALL, fg=FG_GRAY).pack(anchor="w")

ttk.Separator(root, orient="horizontal").pack(fill="x", padx=8, pady=4)

# ════════════════════════════════════════════════════════════════════════════════
# 4. CUERPO – dos columnas
# ════════════════════════════════════════════════════════════════════════════════
body = tk.Frame(root, bg=BG_MAIN)
body.pack(fill="both", expand=True, padx=12)

left_col  = tk.Frame(body, bg=BG_MAIN)
left_col.pack(side="left", fill="both", expand=True, padx=(0, 10))

right_col = tk.Frame(body, bg=BG_MAIN)
right_col.pack(side="left", fill="both", expand=True)

# ── Helpers ───────────────────────────────────────────────────────────────────
def section_title(parent, icon, title, value=None, value_color=FG_GREEN):
    """Encabezado de sección con icono, título y valor opcional."""
    row = tk.Frame(parent, bg=BG_MAIN)
    row.pack(fill="x", pady=(8, 2))
    tk.Label(row, text=icon, bg=BG_MAIN, font=("Segoe UI", 11)).pack(side="left")
    tk.Label(row, text=f"  {title}", bg=BG_MAIN,
             font=FONT_SEC, fg=FG_DARK).pack(side="left")
    if value:
        tk.Label(row, text=value, bg=BG_MAIN,
                 font=FONT_SEC, fg=value_color).pack(side="right")

def detail_row(parent, label, value, value_color=FG_DARK,
               highlight=False, indent=True):
    """Fila de detalle con label y valor."""
    bg = BG_SEL_RED if highlight else BG_MAIN
    row = tk.Frame(parent, bg=bg,
                   highlightbackground=BORDER_RED if highlight else bg,
                   highlightthickness=1 if highlight else 0)
    row.pack(fill="x", pady=1)
    pad = 20 if indent else 4
    tk.Label(row, text=label, bg=bg, font=FONT_LABEL,
             fg=FG_DARK, padx=pad).pack(side="left")
    tk.Label(row, text=value, bg=bg, font=FONT_LABEL,
             fg=value_color).pack(side="right", padx=4)

def subtotal_row(parent, value):
    row = tk.Frame(parent, bg=BG_MAIN)
    row.pack(fill="x", pady=(2, 6))
    tk.Label(row, text=value, bg=BG_MAIN,
             font=FONT_TOTAL, fg=FG_DARK).pack(side="right", padx=4)

def empty_row(parent, text="- No hubo Entradas en Efectivo -"):
    f = tk.Frame(parent, bg=BG_EMPTY, pady=6)
    f.pack(fill="x", pady=4)
    tk.Label(f, text=text, bg=BG_EMPTY, font=FONT_SMALL,
             fg=FG_GRAY).pack()

# ════════════════════════════════════════════════════════════════════════════════
# COLUMNA IZQUIERDA
# ════════════════════════════════════════════════════════════════════════════════

# Ventas Totales
section_title(left_col, "$", "Ventas Totales", "$9,334.33", FG_BLUE)

# Dinero en Caja
section_title(left_col, "🖩", "Dinero en Caja")
detail_row(left_col, "Fondo de caja",             "$0.00")
detail_row(left_col, "Ventas en Efectivo",        "+ $2,778.32",  FG_GREEN)
detail_row(left_col, "Entradas",                   "+ $0.00",     FG_GREEN)
detail_row(left_col, "Salidas",                    "- $0.00",     FG_RED)
detail_row(left_col, "Devoluciones en efectivo",   "- $0.00",     FG_RED)
subtotal_row(left_col, "$2,778.32")

# Entradas de efectivo
section_title(left_col, "🪙", "Entradas de efectivo")
empty_row(left_col, "- No hubo Entradas en Efectivo -")

# Impuestos
section_title(left_col, "🧾", "Impuestos")
detail_row(left_col, "IVA (16%) – Cobrado",        "$1,287.49", FG_GRAY)
detail_row(left_col, "IVA (16%) – Ventas Gravadas", "$9,334.33", FG_GRAY)

# ════════════════════════════════════════════════════════════════════════════════
# COLUMNA DERECHA
# ════════════════════════════════════════════════════════════════════════════════

# Ganancia
section_title(right_col, "📈", "Ganancia", "$4,843.57", FG_BLUE)

# Ventas
section_title(right_col, "🛒", "Ventas")
detail_row(right_col, "En Efectivo",           "+ $1,389.16", FG_GREEN)
detail_row(right_col, "Con Transferencia",     "+ $3,816.98", FG_GREEN)
detail_row(right_col, "Devoluciones de Ventas","- $0.00",     FG_RED)
subtotal_row(right_col, "$9,334.33")

# Ingresos de contado
section_title(right_col, "💰", "Ingresos de contado")
detail_row(right_col, "Ventas en Efectivo",    "+ $1,389.16", FG_GREEN)
detail_row(right_col, "Ventas con Transferencia","+ $3,816.98", FG_GREEN)
subtotal_row(right_col, "$6,595.30")

# Salidas de Efectivo
section_title(right_col, "💸", "Salidas de Efectivo")
empty_row(right_col, "- No hubo Salidas en Efectivo -")

# ════════════════════════════════════════════════════════════════════════════════
root.mainloop()