import tkinter as tk
from tkinter import ttk

# ── Paleta ────────────────────────────────────────────────────────────────────
BG_MAIN      = "#f0f4f8"
BG_HEADER    = "#1a4f8a"
BG_TOOLBAR   = "#dce8f5"
BG_TITLE     = "#4a3f9f"   # morado/azul del banner INVENTARIO
BG_WHITE     = "#ffffff"
FG_WHITE     = "#ffffff"
FG_DARK      = "#1a1a1a"
FG_BLUE      = "#1565c0"
FG_PURPLE    = "#4a148c"
ACCENT_BTN   = "#4a90d9"
BTN_GRAY     = "#e0e0e0"

FONT_TITLE   = ("Segoe UI", 11, "bold")
FONT_LABEL   = ("Segoe UI", 9)
FONT_BOLD    = ("Segoe UI", 9, "bold")
FONT_SMALL   = ("Segoe UI", 8)
FONT_SECTION = ("Segoe UI", 12, "bold")

# ── Ventana ───────────────────────────────────────────────────────────────────
root = tk.Tk()
root.title("CopyTec® Punto de Venta – Inventario")
root.geometry("1100x500")
root.configure(bg=BG_MAIN)
root.resizable(True, True)

# ════════════════════════════════════════════════════════════════════════════════
# 1. BARRA SUPERIOR  (logo + módulos + usuario)
# ════════════════════════════════════════════════════════════════════════════════
top_frame = tk.Frame(root, bg=BG_HEADER, height=48)
top_frame.pack(fill="x", side="top")
top_frame.pack_propagate(False)

tk.Label(top_frame, text="CopyTec®  PUNTO DE VENTA",
         bg=BG_HEADER, fg=FG_WHITE, font=("Segoe UI", 13, "bold"),
         padx=12).pack(side="left", pady=8)

# Módulos
modules = [
    "F1 Ventas", "F2 Créditos", "Clientes", "F3 Productos",
    "F4 Inventario", "Compras", "Configuración", "Corte", "Reportes",
]
mod_frame = tk.Frame(top_frame, bg=BG_TOOLBAR)
mod_frame.pack(side="left", fill="y", padx=4)
for name in modules:
    active = name == "F4 Inventario"
    bg = "#b0c8e8" if active else BG_TOOLBAR
    tk.Button(mod_frame, text=name, bg=bg, fg=FG_DARK,
              font=FONT_SMALL, relief="flat", padx=6, pady=2,
              activebackground="#c5d9f0", cursor="hand2").pack(side="left", padx=1, pady=4)

# Usuario
user_frame = tk.Frame(top_frame, bg=BG_HEADER)
user_frame.pack(side="right", padx=8)

user_inner = tk.Frame(user_frame, bg=BG_HEADER)
user_inner.pack(expand=True)

text_frame = tk.Frame(user_inner, bg=BG_HEADER)
text_frame.pack(side="left", padx=(0, 8))
tk.Label(text_frame, text="Le atiende:", bg=BG_HEADER, fg="#aad4ff",
         font=FONT_SMALL).pack(anchor="e")
tk.Label(text_frame, text="Brandon", bg=BG_HEADER, fg=FG_WHITE,
         font=FONT_BOLD).pack(anchor="e")

tk.Button(user_inner, text="Salir", bg="#c62828", fg=FG_WHITE,
          font=FONT_SMALL, relief="flat", padx=6,
          cursor="hand2").pack(side="left")

# ════════════════════════════════════════════════════════════════════════════════
# 2. BANNER "INVENTARIO"
# ════════════════════════════════════════════════════════════════════════════════
banner = tk.Frame(root, bg=BG_TITLE, height=28)
banner.pack(fill="x")
banner.pack_propagate(False)
tk.Label(banner, text="  INVENTARIO", bg=BG_TITLE, fg=FG_WHITE,
         font=FONT_TITLE).pack(side="left", pady=4)

# ════════════════════════════════════════════════════════════════════════════════
# 3. BARRA DE ACCIONES DE INVENTARIO
# ════════════════════════════════════════════════════════════════════════════════
actions = tk.Frame(root, bg=BG_MAIN, pady=6)
actions.pack(fill="x", padx=8)

inv_buttons = [
    ("➕ Agregar",                  ACCENT_BTN, FG_WHITE),
    ("✏ Ajustes",                   BTN_GRAY,   FG_DARK),
    ("🔴 Productos bajos en Inventario", BTN_GRAY, FG_DARK),
    ("📋 Reporte de Inventario",    BTN_GRAY,   FG_DARK),
    ("📖 Reporte de Movimientos",   BTN_GRAY,   FG_DARK),
    ("📑 Kardex de inventario",     BTN_GRAY,   FG_DARK),
]
for text, bg, fg in inv_buttons:
    tk.Button(actions, text=text, bg=bg, fg=fg,
              font=FONT_SMALL, relief="flat", bd=1,
              padx=8, pady=4, cursor="hand2").pack(side="left", padx=2)

# ════════════════════════════════════════════════════════════════════════════════
# 4. SECCIÓN "AGREGAR INVENTARIO"
# ════════════════════════════════════════════════════════════════════════════════
content = tk.Frame(root, bg=BG_WHITE)
content.pack(fill="both", expand=True, padx=8, pady=4)

tk.Label(content, text="AGREGAR INVENTARIO", bg=BG_WHITE,
         fg=FG_PURPLE, font=FONT_SECTION).pack(anchor="w", padx=12, pady=(10, 8))

# Fila búsqueda
search_row = tk.Frame(content, bg=BG_WHITE)
search_row.pack(anchor="w", padx=12)

tk.Label(search_row, text="Código del Producto", bg=BG_WHITE,
         font=FONT_LABEL, fg=FG_DARK).pack(side="left", padx=(0, 8))

barcode_frame = tk.Frame(search_row, bg=BTN_GRAY, bd=1, relief="solid")
barcode_frame.pack(side="left")
tk.Label(barcode_frame, text="▦", bg=BTN_GRAY,
         font=("Segoe UI", 10)).pack(side="left", padx=4)
barcode_entry = tk.Entry(barcode_frame, font=FONT_LABEL, width=28,
                          relief="flat", fg="#aaaaaa")
barcode_entry.insert(0, "Ingresa o busca un Código de Barras")
barcode_entry.pack(side="left", ipady=4)

# ════════════════════════════════════════════════════════════════════════════════
root.mainloop()