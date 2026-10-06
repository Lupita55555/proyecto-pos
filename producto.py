import tkinter as tk
from tkinter import ttk
 
# ── Paleta ────────────────────────────────────────────────────────────────────
BG_MAIN      = "#f5f5f5"
BG_HEADER    = "#c8860a"   # dorado/naranja del encabezado
BG_WHITE     = "#ffffff"
BG_TAB_ACT   = "#ffffff"
BG_TAB_INA   = "#e0e0e0"
BG_INVENTARIO= "#f0f0f0"
FG_WHITE     = "#ffffff"
FG_DARK      = "#1a1a1a"
FG_GOLD      = "#b8730a"
FG_BLUE      = "#1565c0"
BTN_GREEN    = "#4caf50"
BTN_ORANGE   = "#e67e22"
BTN_RED      = "#e53935"
BTN_GRAY     = "#757575"
BTN_BLUE     = "#1976d2"
BTN_YELLOW   = "#f9a825"
SIDE_BAR     = "#f0a500"   # barra lateral "Inventario"
 
FONT_TITLE   = ("Segoe UI", 13, "bold")
FONT_LABEL   = ("Segoe UI", 9)
FONT_BOLD    = ("Segoe UI", 9, "bold")
FONT_SMALL   = ("Segoe UI", 8)
FONT_SECTION = ("Segoe UI", 11, "bold")
 
# ── Ventana ───────────────────────────────────────────────────────────────────
root = tk.Tk()
root.title("Productos – Nuevo Producto")
root.geometry("700x620")
root.configure(bg=BG_MAIN)
root.resizable(True, True)
 
# ════════════════════════════════════════════════════════════════════════════════
# 1. ENCABEZADO "PRODUCTOS"
# ════════════════════════════════════════════════════════════════════════════════
header = tk.Frame(root, bg=BG_HEADER, height=36)
header.pack(fill="x")
header.pack_propagate(False)
tk.Label(header, text="  PRODUCTOS", bg=BG_HEADER, fg=FG_WHITE,
         font=FONT_TITLE).pack(side="left", pady=4)
 
# ════════════════════════════════════════════════════════════════════════════════
# 2. BARRA DE BOTONES
# ════════════════════════════════════════════════════════════════════════════════
btn_bar = tk.Frame(root, bg=BG_MAIN, pady=6)
btn_bar.pack(fill="x", padx=8)
 
toolbar_buttons = [
    ("➕ Nuevo",            BTN_GREEN),
    ("🔧 Modificar",        BTN_ORANGE),
    ("🗑 Eliminar",          BTN_RED),
    ("🏢 Departamentos",     BTN_BLUE),
    ("📅 Ventas por Periodo",BTN_YELLOW),
]
for text, color in toolbar_buttons:
    tk.Button(btn_bar, text=text, bg=color, fg=FG_WHITE if color != BTN_YELLOW else FG_DARK,
              font=FONT_SMALL, relief="flat", padx=8, pady=4,
              cursor="hand2").pack(side="left", padx=2)
 
# ════════════════════════════════════════════════════════════════════════════════
# 3. TÍTULO "NUEVO PRODUCTO"
# ════════════════════════════════════════════════════════════════════════════════
tk.Label(root, text="NUEVO PRODUCTO", bg=BG_MAIN, fg=FG_GOLD,
         font=FONT_SECTION).pack(anchor="w", padx=12, pady=(0, 4))
 
# ════════════════════════════════════════════════════════════════════════════════
# 4. PESTAÑAS: Producto | Impuestos | CFDI
# ════════════════════════════════════════════════════════════════════════════════
tab_frame = tk.Frame(root, bg=BG_MAIN)
tab_frame.pack(fill="x", padx=12)
 
tabs_data = [("📋  Producto", True), ("💰  Impuestos (0)", False), ("CFDI", False)]
 
for text, active in tabs_data:
    bg = BG_TAB_ACT if active else BG_TAB_INA
    fg = FG_DARK
    relief = "solid" if active else "flat"
    tk.Button(tab_frame, text=text, bg=bg, fg=fg, font=FONT_BOLD,
              relief=relief, bd=1, padx=16, pady=5,
              cursor="hand2").pack(side="left", padx=(0, 2))
 
# ════════════════════════════════════════════════════════════════════════════════
# 5. ÁREA DE FORMULARIO
# ════════════════════════════════════════════════════════════════════════════════
form_outer = tk.Frame(root, bg=BG_WHITE, bd=1, relief="solid")
form_outer.pack(fill="both", expand=True, padx=12, pady=4)
 
form = tk.Frame(form_outer, bg=BG_WHITE, padx=16, pady=10)
form.pack(side="left", fill="both", expand=True)
 
# Helper para filas label + widget
def field_row(parent, label, widget_fn, row_num):
    tk.Label(parent, text=label, bg=BG_WHITE, font=FONT_LABEL,
             fg=FG_DARK, anchor="e", width=16).grid(
        row=row_num, column=0, sticky="e", pady=4, padx=(0, 8))
    widget_fn(parent, row_num)
 
def entry(parent, row, width=30, default=""):
    e = tk.Entry(parent, font=FONT_LABEL, width=width, relief="solid", bd=1)
    e.insert(0, default)
    e.grid(row=row, column=1, sticky="w", pady=4)
    return e
 
# Fila 0 – Código de Barras
tk.Label(form, text="Código de Barras", bg=BG_WHITE, font=FONT_LABEL,
         anchor="e", width=16).grid(row=0, column=0, sticky="e", pady=4, padx=(0, 8))
barcode_frame = tk.Frame(form, bg=BG_WHITE)
barcode_frame.grid(row=0, column=1, sticky="w", pady=4)
tk.Label(barcode_frame, text="▦", bg=BG_WHITE, font=("Segoe UI", 11)).pack(side="left")
tk.Entry(barcode_frame, font=FONT_LABEL, width=28, relief="solid", bd=1
         ).pack(side="left")
 
# Fila 1 – Descripción
tk.Label(form, text="Descripción", bg=BG_WHITE, font=FONT_LABEL,
         anchor="e", width=16).grid(row=1, column=0, sticky="e", pady=4, padx=(0, 8))
tk.Entry(form, font=FONT_LABEL, width=40, relief="solid", bd=1
         ).grid(row=1, column=1, sticky="w", pady=4)
 
# Fila 2 – Se vende
tk.Label(form, text="Se vende", bg=BG_WHITE, font=FONT_LABEL,
         anchor="e", width=16).grid(row=2, column=0, sticky="e", pady=4, padx=(0, 8))
vende_frame = tk.Frame(form, bg=BG_WHITE)
vende_frame.grid(row=2, column=1, sticky="w", pady=4)
vende_var = tk.StringVar(value="unidad")
for val, txt in [("unidad", "Por Unidad/Pza"),
                 ("granel", "A Granel (Usa Decimales)"),
                 ("paquete","Como paquete (kit)")]:
    tk.Radiobutton(vende_frame, text=txt, variable=vende_var, value=val,
                   bg=BG_WHITE, font=FONT_LABEL).pack(side="left", padx=(0, 8))
 
# Fila 3 – Precio Costo
tk.Label(form, text="Precio Costo", bg=BG_WHITE, font=FONT_LABEL,
         anchor="e", width=16).grid(row=3, column=0, sticky="e", pady=4, padx=(0, 8))
tk.Entry(form, font=FONT_LABEL, width=14, relief="solid", bd=1
         ).grid(row=3, column=1, sticky="w", pady=4)
 
# Fila 4 – Ganancia
tk.Label(form, text="Ganancia", bg=BG_WHITE, font=FONT_LABEL,
         anchor="e", width=16).grid(row=4, column=0, sticky="e", pady=4, padx=(0, 8))
gan_frame = tk.Frame(form, bg=BG_WHITE)
gan_frame.grid(row=4, column=1, sticky="w", pady=4)
gan_entry = tk.Entry(gan_frame, font=FONT_LABEL, width=8, relief="solid", bd=1)
gan_entry.insert(0, "20.00")
gan_entry.pack(side="left")
# Spinner manual (▲▼)
spin_frame = tk.Frame(gan_frame, bg=BG_WHITE)
spin_frame.pack(side="left")
tk.Button(spin_frame, text="▲", font=("Segoe UI", 6), relief="solid",
          bd=1, padx=2, pady=0).pack()
tk.Button(spin_frame, text="▼", font=("Segoe UI", 6), relief="solid",
          bd=1, padx=2, pady=0).pack()
tk.Label(gan_frame, text="%", bg=BG_WHITE, font=FONT_LABEL).pack(side="left", padx=4)
 
# Fila 5 – Precio Venta
tk.Label(form, text="Precio Venta", bg=BG_WHITE, font=FONT_LABEL,
         anchor="e", width=16).grid(row=5, column=0, sticky="e", pady=4, padx=(0, 8))
tk.Entry(form, font=FONT_LABEL, width=14, relief="solid", bd=1
         ).grid(row=5, column=1, sticky="w", pady=4)
 
# Fila 6 – Precio Mayoreo
tk.Label(form, text="Precio Mayoreo", bg=BG_WHITE, font=FONT_LABEL,
         anchor="e", width=16).grid(row=6, column=0, sticky="e", pady=4, padx=(0, 8))
tk.Entry(form, font=FONT_LABEL, width=14, relief="solid", bd=1
         ).grid(row=6, column=1, sticky="w", pady=4)
 
# Fila 7 – Departamento
tk.Label(form, text="Departamento", bg=BG_WHITE, font=FONT_LABEL,
         anchor="e", width=16).grid(row=7, column=0, sticky="e", pady=4, padx=(0, 8))
dept_cb = ttk.Combobox(form, font=FONT_LABEL, width=28,
                        values=["- Sin Departamento -"])
dept_cb.set("- Sin Departamento -")
dept_cb.grid(row=7, column=1, sticky="w", pady=4)
 
# Fila 8 – Proveedor
tk.Label(form, text="Proveedor", bg=BG_WHITE, font=FONT_LABEL,
         anchor="e", width=16).grid(row=8, column=0, sticky="e", pady=4, padx=(0, 8))
prov_cb = ttk.Combobox(form, font=FONT_LABEL, width=28,
                        values=["- Sin Proveedor -"])
prov_cb.set("- Sin Proveedor -")
prov_cb.grid(row=8, column=1, sticky="w", pady=4)
 
# ── Sección Inventario (con barra lateral amarilla) ───────────────────────────
inv_outer = tk.Frame(form_outer, bg=BG_WHITE)
inv_outer.pack(fill="x", padx=16, pady=(8, 4))
 
# Barra lateral amarilla
side_bar = tk.Frame(inv_outer, bg=SIDE_BAR, width=18)
side_bar.pack(side="left", fill="y")
tk.Label(side_bar, text="I\nn\nv\ne\nn\nt\na\nr\ni\no",
         bg=SIDE_BAR, fg=FG_WHITE, font=("Segoe UI", 7, "bold"),
         justify="center").pack(expand=True)
 
inv_form = tk.Frame(inv_outer, bg=BG_INVENTARIO, padx=12, pady=8)
inv_form.pack(side="left", fill="both", expand=True)
 
# Checkbox inventario
inv_check_var = tk.BooleanVar(value=True)
tk.Checkbutton(inv_form, text="Este producto SI utiliza inventario.",
               variable=inv_check_var, bg=BG_INVENTARIO,
               font=FONT_LABEL).grid(row=0, column=0, columnspan=3,
                                      sticky="w", pady=2)
 
# Hay X en este momento
tk.Label(inv_form, text="Hay", bg=BG_INVENTARIO,
         font=FONT_LABEL).grid(row=1, column=0, sticky="e", padx=(0, 4), pady=4)
tk.Entry(inv_form, font=FONT_LABEL, width=10, relief="solid", bd=1
         ).grid(row=1, column=1, sticky="w", pady=4)
tk.Label(inv_form, text="en este momento.", bg=BG_INVENTARIO,
         font=FONT_LABEL).grid(row=1, column=2, sticky="w", padx=6)
 
# Mínimo
tk.Label(inv_form, text="Mínimo", bg=BG_INVENTARIO,
         font=FONT_LABEL).grid(row=2, column=0, sticky="e", padx=(0, 4), pady=4)
tk.Entry(inv_form, font=FONT_LABEL, width=10, relief="solid", bd=1
         ).grid(row=2, column=1, sticky="w", pady=4)
 
# Máximo
tk.Label(inv_form, text="Máximo", bg=BG_INVENTARIO,
         font=FONT_LABEL).grid(row=3, column=0, sticky="e", padx=(0, 4), pady=4)
tk.Entry(inv_form, font=FONT_LABEL, width=10, relief="solid", bd=1
         ).grid(row=3, column=1, sticky="w", pady=4)
 
# ════════════════════════════════════════════════════════════════════════════════
# 6. BOTÓN INFERIOR
# ════════════════════════════════════════════════════════════════════════════════
tk.Button(root, text="Crear artículo", bg=BG_MAIN, fg=FG_BLUE,
          font=FONT_LABEL, relief="flat", cursor="hand2",
          underline=0).pack(anchor="w", padx=14, pady=6)
 
# ════════════════════════════════════════════════════════════════════════════════
root.mainloop()