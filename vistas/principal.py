import tkinter as tk
from tkinter import ttk
 
# ── Paleta de colores ──────────────────────────────────────────────────────────
BG_MAIN      = "#f0f4f8"
BG_HEADER    = "#1a4f8a"   # azul oscuro del banner
BG_TOOLBAR   = "#dce8f5"   # barra de módulos
BG_ACTIONS   = "#eef4fb"   # barra de acciones de venta
BG_TABLE     = "#ffffff"
BG_TABLE_ALT = "#e8f5e9"   # columna Importe (verde claro)
BG_FOOTER    = "#f5f5f5"
FG_WHITE     = "#ffffff"
FG_DARK      = "#1a1a1a"
FG_BLUE      = "#1565c0"
FG_GREEN     = "#2e7d32"
FG_PRICE     = "#1565c0"
ACCENT_BTN   = "#4a90d9"
BTN_GREEN    = "#43a047"
BTN_RED      = "#e53935"
BTN_GRAY     = "#757575"
 
FONT_TITLE   = ("Segoe UI", 11, "bold")
FONT_LABEL   = ("Segoe UI", 9)
FONT_BOLD    = ("Segoe UI", 9, "bold")
FONT_SMALL   = ("Segoe UI", 8)
FONT_PRICE   = ("Segoe UI", 22, "bold")
FONT_COUNT   = ("Segoe UI", 13, "bold")
 
# ── Ventana principal ──────────────────────────────────────────────────────────
root = tk.Tk()
root.title("CopyTec® Punto de Venta")
root.geometry("1100x680")
root.configure(bg=BG_MAIN)
root.resizable(True, True)
 
# ════════════════════════════════════════════════════════════════════════════════
# 1. BARRA SUPERIOR  (logo + módulos + usuario)
# ════════════════════════════════════════════════════════════════════════════════
top_frame = tk.Frame(root, bg=BG_HEADER, height=48)
top_frame.pack(fill="x", side="top")
top_frame.pack_propagate(False)
 
logo_lbl = tk.Label(top_frame, text="CopyTec®  PUNTO DE VENTA",
                    bg=BG_HEADER, fg=FG_WHITE, font=("Segoe UI", 13, "bold"),
                    padx=12)
logo_lbl.pack(side="left", pady=8)
 
# Botones de módulos
modules = [
    ("F1 Ventas", None), ("F2 Productos", None), ("F3 Inventario", None), ("Compras", None),
    ("Corte", None), ("Historial de ventas", None),
]
 
mod_frame = tk.Frame(top_frame, bg=BG_TOOLBAR)
mod_frame.pack(side="left", fill="y", padx=4)
 
for name, _ in modules:
    b = tk.Button(mod_frame, text=name, bg=BG_TOOLBAR, fg=FG_DARK,
                  font=FONT_SMALL, relief="flat", padx=6, pady=2,
                  activebackground="#c5d9f0", cursor="hand2")
    b.pack(side="left", padx=1, pady=4)
 
# Usuario
user_frame = tk.Frame(top_frame, bg=BG_HEADER)
user_frame.pack(side="right", padx=8)

# Frame interno para alinear texto y botón en la misma fila
user_inner = tk.Frame(user_frame, bg=BG_HEADER)
user_inner.pack(expand=True)  # lo centra verticalmente

# Bloque de texto (izquierda)
text_frame = tk.Frame(user_inner, bg=BG_HEADER)
text_frame.pack(side="left", padx=(0, 40))
tk.Label(text_frame, text="Le atiende:", bg=BG_HEADER, fg="#aad4ff",
         font=FONT_SMALL).pack(anchor="e")
tk.Label(text_frame, text="Brandon", bg=BG_HEADER, fg=FG_WHITE,
         font=FONT_BOLD).pack(anchor="e")

# Botón (derecha, en la misma fila)
tk.Button(user_inner, text="Salir", bg="#c62828", fg=FG_WHITE,
          font=FONT_SMALL, relief="flat", padx=6, cursor="hand2").pack(side="left")
 
# ════════════════════════════════════════════════════════════════════════════════
# 2. TÍTULO DE SECCIÓN
# ════════════════════════════════════════════════════════════════════════════════
title_bar = tk.Frame(root, bg="#2979c8", height=28)
title_bar.pack(fill="x")
title_bar.pack_propagate(False)
tk.Label(title_bar, text="VENTA – Ticket 1", bg="#2979c8", fg=FG_WHITE,
         font=FONT_TITLE, padx=10).pack(side="left", pady=4)
 
# ════════════════════════════════════════════════════════════════════════════════
# 3. BARRA DE BÚSQUEDA DE PRODUCTO
# ════════════════════════════════════════════════════════════════════════════════
search_frame = tk.Frame(root, bg=BG_MAIN, pady=6)
search_frame.pack(fill="x", padx=8)
 
tk.Label(search_frame, text="Código del Producto:", bg=BG_MAIN,
         font=FONT_LABEL, fg=FG_DARK).pack(side="left")
 
barcode_var = tk.StringVar()
barcode_entry = tk.Entry(search_frame, textvariable=barcode_var, width=42,
                         font=FONT_LABEL, relief="solid", bd=1)
barcode_entry.pack(side="left", padx=(4, 8), ipady=4)
barcode_entry.insert(0, "Ingresa o busca un Código de Barras")
barcode_entry.config(fg="#aaaaaa")
 
tk.Button(search_frame, text="ENTER – Agregar Producto",
          bg=ACCENT_BTN, fg=FG_WHITE, font=FONT_BOLD,
          relief="flat", padx=10, pady=4, cursor="hand2").pack(side="left")
 
# ════════════════════════════════════════════════════════════════════════════════
# 4. BARRA DE ACCIONES DE VENTA
# ════════════════════════════════════════════════════════════════════════════════
actions_frame = tk.Frame(root, bg=BG_ACTIONS, pady=4)
actions_frame.pack(fill="x", padx=8)
 
action_buttons = [
    ("CTRL+P Art. Común",BTN_GRAY),
    ("F10 Buscar",       ACCENT_BTN),
    ("F11 Mayoreo",      "#e67e22"),
    ("F7 Entradas",      BTN_GREEN),
    ("F8 Salidas",       BTN_RED),
]
 
for text, color in action_buttons:
    tk.Button(actions_frame, text=text, bg=color, fg=FG_WHITE,
              font=FONT_SMALL, relief="flat", padx=7, pady=3,
              cursor="hand2", activebackground="#333").pack(side="left", padx=2)
 
# ════════════════════════════════════════════════════════════════════════════════
# 5. ÁREA CENTRAL: PESTAÑA TICKET  +  TABLA
# ════════════════════════════════════════════════════════════════════════════════
center_frame = tk.Frame(root, bg=BG_MAIN)
center_frame.pack(fill="both", expand=True, padx=8, pady=(4, 0))
 
# Pestaña "Ticket 1"
tab_bar = tk.Frame(center_frame, bg="#c5d9f0")
tab_bar.pack(fill="x")
 
# Pestaña activa (blanca) y pestaña inactiva (gris)
ticket_tab1 = tk.Frame(tab_bar, bg=BG_TABLE, padx=12, pady=4)
ticket_tab1.pack(side="left")
tk.Label(ticket_tab1, text="Ticket 1", bg=BG_TABLE,
         font=FONT_BOLD, fg=FG_DARK).pack(side="left")

ticket_tab2 = tk.Frame(tab_bar, bg="#c5d9f0", padx=12, pady=4)  # fondo gris = inactiva
ticket_tab2.pack(side="left")
tk.Label(ticket_tab2, text="Ticket 2", bg="#c5d9f0",
         font=FONT_BOLD, fg="#555555").pack(side="left")  # texto más tenue
 
# Tabla
columns = ("barcode", "description", "price", "qty", "amount", "stock")
col_labels = {
    "barcode":     "Código de Barras",
    "description": "Descripción del Producto",
    "price":       "Precio Venta",
    "qty":         "Cant.",
    "amount":      "Importe",
    "stock":       "Existencia",
}
col_widths = {
    "barcode": 120, "description": 320, "price": 100,
    "qty": 60, "amount": 100, "stock": 90,
}
 
style = ttk.Style()
style.theme_use("clam")
style.configure("Pos.Treeview",
                background=BG_TABLE,
                fieldbackground=BG_TABLE,
                foreground=FG_DARK,
                rowheight=24,
                font=FONT_LABEL)
style.configure("Pos.Treeview.Heading",
                background="#d0e4f7",
                foreground=FG_DARK,
                font=FONT_BOLD,
                relief="flat")
style.map("Pos.Treeview", background=[("selected", "#bbdefb")])
 
tree_frame = tk.Frame(center_frame, bg=BG_TABLE, bd=1, relief="solid")
tree_frame.pack(fill="both", expand=True)
 
vsb = ttk.Scrollbar(tree_frame, orient="vertical")
vsb.pack(side="right", fill="y")
 
tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                    style="Pos.Treeview", yscrollcommand=vsb.set)
vsb.config(command=tree.yview)
 
for col in columns:
    tree.heading(col, text=col_labels[col])
    anchor = "center" if col in ("price", "qty", "amount", "stock") else "w"
    tree.column(col, width=col_widths[col], anchor=anchor, stretch=(col == "description"))
 
# Colorear columna "Importe" — se hace por tag en rows reales; aquí solo se define
tree.tag_configure("amount_col", background=BG_TABLE_ALT)
 
tree.pack(fill="both", expand=True)
 
# ════════════════════════════════════════════════════════════════════════════════
# 6. BARRA DE ESTADO INFERIOR (contador + botones + cobro)
# ════════════════════════════════════════════════════════════════════════════════
footer = tk.Frame(root, bg=BG_FOOTER, pady=6)
footer.pack(fill="x", side="bottom")
 
# Izquierda – conteo y botones de ticket
left_footer = tk.Frame(footer, bg=BG_FOOTER)
left_footer.pack(side="left", padx=8)
 
count_frame = tk.Frame(left_footer, bg=BG_FOOTER)
count_frame.pack(anchor="w")
tk.Label(count_frame, text="0", bg=BG_FOOTER, fg=FG_BLUE,
         font=FONT_COUNT).pack(side="left")
tk.Label(count_frame, text="  Productos en la venta actual.", bg=BG_FOOTER,
         font=FONT_LABEL, fg=FG_DARK).pack(side="left")
 
ticket_btns = tk.Frame(left_footer, bg=BG_FOOTER)
ticket_btns.pack(anchor="w", pady=(4, 0))
 
for text, color in [("F5 – Cambiar", ACCENT_BTN), ("F6 – Pendiente", "#8e24aa"),
                    ("Eliminar", BTN_RED)]:
    tk.Button(ticket_btns, text=text, bg=color, fg=FG_WHITE,
              font=FONT_SMALL, relief="flat", padx=8, pady=3,
              cursor="hand2").pack(side="left", padx=2)
 
# Centro – totales texto
totals_frame = tk.Frame(footer, bg=BG_FOOTER)
totals_frame.pack(side="left", padx=30)
 
for label in ("Total:", "Pagó Con:", "Cambio:"):
    row = tk.Frame(totals_frame, bg=BG_FOOTER)
    row.pack(anchor="w")
    tk.Label(row, text=label, bg=BG_FOOTER, font=FONT_BOLD,
             fg=FG_DARK, width=10, anchor="w").pack(side="left")
    tk.Label(row, text="", bg=BG_FOOTER, font=FONT_LABEL,
             fg=FG_DARK, width=14, anchor="w").pack(side="left")
 
# Derecha – botón cobrar + total grande
right_footer = tk.Frame(footer, bg=BG_FOOTER)
right_footer.pack(side="right", padx=12)
 
tk.Button(right_footer, text="⚙  F12 – Cobrar",
          bg=ACCENT_BTN, fg=FG_WHITE, font=("Segoe UI", 11, "bold"),
          relief="flat", padx=20, pady=8, cursor="hand2").pack(side="left", padx=(0, 16))
 
tk.Label(right_footer, text="$0.00", bg=BG_FOOTER, fg=FG_PRICE,
         font=("Segoe UI", 26, "bold")).pack(side="left")
 
# Botones extra inferiores (Reimprimir / Ventas del día)
extras = tk.Frame(footer, bg=BG_FOOTER)
extras.pack(side="right", padx=4)
for text in ("Reimprimir Último Ticket", ""):
    tk.Button(extras, text=text, bg="#e0e0e0", fg=FG_DARK,
              font=FONT_SMALL, relief="flat", padx=6, pady=3,
              cursor="hand2").pack(side="left", padx=2)
 
# ════════════════════════════════════════════════════════════════════════════════
root.mainloop()