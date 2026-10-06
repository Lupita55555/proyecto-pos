import tkinter as tk
from tkinter import ttk
 
# ── Paleta ────────────────────────────────────────────────────────────────────
BG_MAIN      = "#f0f4f8"
BG_HEADER    = "#1a4f8a"
BG_TABLE     = "#ffffff"
BG_TABLE_ALT = "#e8f5e9"
BG_ROW_SEL   = "#1a4f8a"
FG_WHITE     = "#ffffff"
FG_DARK      = "#1a1a1a"
FG_BLUE      = "#1565c0"
ACCENT_BTN   = "#4a90d9"
BTN_RED      = "#e53935"
BTN_GRAY     = "#9e9e9e"
 
FONT_TITLE   = ("Segoe UI", 13, "bold")
FONT_LABEL   = ("Segoe UI", 9)
FONT_BOLD    = ("Segoe UI", 9, "bold")
FONT_SMALL   = ("Segoe UI", 8)
FONT_TICKET  = ("Segoe UI", 11, "bold")
FONT_TOTAL   = ("Segoe UI", 11, "bold")
 
# ── Ventana ───────────────────────────────────────────────────────────────────
root = tk.Tk()
root.title("Historial de Tickets")
root.geometry("860x560")
root.configure(bg=BG_MAIN)
root.resizable(True, True)
 
# ════════════════════════════════════════════════════════════════════════════════
# LAYOUT PRINCIPAL: izquierda | derecha
# ════════════════════════════════════════════════════════════════════════════════
main_frame = tk.Frame(root, bg=BG_MAIN)
main_frame.pack(fill="both", expand=True, padx=0, pady=0)
 
left_panel  = tk.Frame(main_frame, bg=BG_MAIN, width=340)
left_panel.pack(side="left", fill="both", padx=(8, 4), pady=8)
left_panel.pack_propagate(False)
 
right_panel = tk.Frame(main_frame, bg=BG_MAIN)
right_panel.pack(side="left", fill="both", expand=True, padx=(4, 8), pady=8)
 
# ════════════════════════════════════════════════════════════════════════════════
# PANEL IZQUIERDO
# ════════════════════════════════════════════════════════════════════════════════
 
# Título
tk.Label(left_panel, text="HISTORIAL DE VENTAS", bg=BG_MAIN,
         fg=FG_BLUE, font=FONT_TITLE).pack(anchor="w", pady=(0, 4))
 
# Subtítulo
tk.Label(left_panel, text="Puedes buscar por folio o nombre del ticket:",
         bg=BG_MAIN, font=FONT_LABEL, fg=FG_DARK).pack(anchor="w")
 
# Buscador
search_frame = tk.Frame(left_panel, bg=BG_MAIN, bd=1, relief="solid")
search_frame.pack(fill="x", pady=(4, 8))
tk.Label(search_frame, text="🔍", bg=BG_TABLE, font=FONT_LABEL).pack(side="left", padx=4)
tk.Entry(search_frame, font=FONT_LABEL, relief="flat", bg=BG_TABLE).pack(
    side="left", fill="x", expand=True, ipady=5)
 
# Tabla de tickets
style = ttk.Style()
style.theme_use("clam")
style.configure("Left.Treeview",
                background=BG_TABLE, fieldbackground=BG_TABLE,
                foreground=FG_DARK, rowheight=24, font=FONT_LABEL)
style.configure("Left.Treeview.Heading",
                background=BG_HEADER, foreground=FG_WHITE,
                font=FONT_BOLD, relief="flat")
style.map("Left.Treeview",
          background=[("selected", BG_ROW_SEL)],
          foreground=[("selected", FG_WHITE)])
 
left_tree_frame = tk.Frame(left_panel, bd=1, relief="solid")
left_tree_frame.pack(fill="both", expand=True)
 
left_vsb = ttk.Scrollbar(left_tree_frame, orient="vertical")
left_vsb.pack(side="right", fill="y")
 
left_cols = ("folio", "arts", "hora", "total")
left_tree = ttk.Treeview(left_tree_frame, columns=left_cols, show="headings",
                          style="Left.Treeview", yscrollcommand=left_vsb.set)
left_vsb.config(command=left_tree.yview)
 
col_cfg = [("folio", "Folio", 60, "center"),
           ("arts",  "Arts",  50, "center"),
           ("hora",  "Hora",  90, "center"),
           ("total", "Total", 90, "e")]
 
for col, label, width, anchor in col_cfg:
    left_tree.heading(col, text=label)
    left_tree.column(col, width=width, anchor=anchor, stretch=(col == "total"))
 
# Fila de ejemplo (seleccionada)
left_tree.insert("", "end", values=("5", "1", "10:15 pm", "$11.28"),
                 tags=("selected_row",))
left_tree.tag_configure("selected_row", background=BG_ROW_SEL, foreground=FG_WHITE)
 
left_tree.pack(fill="both", expand=True)
 
# Fila verde vacía debajo (columna "Importe" verde en el original)
green_spacer = tk.Frame(left_panel, bg=BG_TABLE_ALT, height=180, bd=1, relief="solid")
green_spacer.pack(fill="x")
 
# Filtros inferiores
filter_frame = tk.Frame(left_panel, bg=BG_MAIN, pady=6)
filter_frame.pack(fill="x")
 
# Del día
row1 = tk.Frame(filter_frame, bg=BG_MAIN)
row1.pack(fill="x", pady=2)
tk.Label(row1, text="Del día:", bg=BG_MAIN, font=FONT_LABEL,
         width=8, anchor="w").pack(side="left")
date_entry = tk.Entry(row1, font=FONT_LABEL, width=22, relief="solid", bd=1)
date_entry.insert(0, "lunes , 18 de   mayo   de 2026")
date_entry.pack(side="left", ipady=3)
tk.Button(row1, text="📅", bg=BG_MAIN, relief="flat", font=FONT_LABEL,
          cursor="hand2").pack(side="left")
tk.Button(row1, text="🗓 Hoy", bg=BTN_GRAY, fg=FG_WHITE, font=FONT_SMALL,
          relief="flat", padx=6, pady=2, cursor="hand2").pack(side="left", padx=4)
 
# Cajero
row2 = tk.Frame(filter_frame, bg=BG_MAIN)
row2.pack(fill="x", pady=2)
tk.Label(row2, text="Cajero:", bg=BG_MAIN, font=FONT_LABEL,
         width=8, anchor="w").pack(side="left")
cajero_var = tk.StringVar(value="Brandon")
cajero_cb = ttk.Combobox(row2, textvariable=cajero_var, font=FONT_LABEL,
                          values=["Brandon"], width=20)
cajero_cb.pack(side="left", ipady=2)
 
# Botón "a Crédito"
tk.Button(filter_frame, text="a Crédito", bg=ACCENT_BTN, fg=FG_WHITE,
          font=FONT_SMALL, relief="flat", padx=8, pady=3,
          cursor="hand2").pack(anchor="w", pady=(4, 0))
 
# ════════════════════════════════════════════════════════════════════════════════
# PANEL DERECHO
# ════════════════════════════════════════════════════════════════════════════════
 
# Título ticket
tk.Label(right_panel, text="Ticket 1", bg=BG_MAIN,
         fg=FG_BLUE, font=FONT_TICKET).pack(pady=(0, 6))
 
# Info del ticket
info_frame = tk.Frame(right_panel, bg=BG_MAIN)
info_frame.pack(fill="x", padx=4)
 
def info_row(parent, label, value):
    row = tk.Frame(parent, bg=BG_MAIN)
    row.pack(anchor="w")
    tk.Label(row, text=label, bg=BG_MAIN, font=FONT_BOLD,
             fg=FG_DARK).pack(side="left")
    tk.Label(row, text=value, bg=BG_MAIN, font=FONT_LABEL,
             fg=FG_DARK).pack(side="left")
 
info_row(info_frame, "Folio:   ", "5")
info_row(info_frame, "Cajero: ", "Brandon")
info_row(info_frame, "Cliente: ", "Público en general")
 
# Ícono billete (esquina superior derecha del panel)
# (representado con emoji)
tk.Label(right_panel, text="🎫", bg=BG_MAIN, font=("Segoe UI", 16)).place(
    relx=1.0, rely=0.0, anchor="ne", x=-8, y=8)
 
# Fecha
tk.Label(right_panel, text="18 de Mayo 2026   10:15 pm",
         bg=BG_MAIN, font=FONT_LABEL, fg=FG_DARK).pack(pady=(4, 6))
 
# Tabla de artículos del ticket
style.configure("Right.Treeview",
                background=BG_TABLE, fieldbackground=BG_TABLE,
                foreground=FG_DARK, rowheight=24, font=FONT_LABEL)
style.configure("Right.Treeview.Heading",
                background="#d0d8e8", foreground=FG_DARK,
                font=FONT_BOLD, relief="flat")
style.map("Right.Treeview",
          background=[("selected", BG_ROW_SEL)],
          foreground=[("selected", FG_WHITE)])
 
right_tree_frame = tk.Frame(right_panel, bd=1, relief="solid")
right_tree_frame.pack(fill="both", expand=True, padx=4)
 
right_vsb = ttk.Scrollbar(right_tree_frame, orient="vertical")
right_vsb.pack(side="right", fill="y")
 
right_cols = ("cant", "descripcion", "importe")
right_tree = ttk.Treeview(right_tree_frame, columns=right_cols, show="headings",
                           style="Right.Treeview", yscrollcommand=right_vsb.set)
right_vsb.config(command=right_tree.yview)
 
right_tree.heading("cant",       text="Cant.")
right_tree.heading("descripcion",text="Descripción")
right_tree.heading("importe",    text="Importe")
right_tree.column("cant",        width=50,  anchor="center", stretch=False)
right_tree.column("descripcion", width=260, anchor="w",      stretch=True)
right_tree.column("importe",     width=80,  anchor="e",      stretch=False)
 
right_tree.insert("", "end",
                  values=("1", "Nature Valley Barras De Cereal S&...", "$11.28"),
                  tags=("sel",))
right_tree.tag_configure("sel", background=BG_ROW_SEL, foreground=FG_WHITE)
 
right_tree.pack(fill="both", expand=True)
 
# Botón devolver
tk.Button(right_panel, text="🔄  Devolver artículo seleccionado",
          bg=BG_TABLE, fg=FG_DARK, font=FONT_LABEL,
          relief="solid", bd=1, padx=10, pady=5,
          cursor="hand2").pack(fill="x", padx=4, pady=(6, 4))
 
# Totales
totals_frame = tk.Frame(right_panel, bg=BG_MAIN)
totals_frame.pack(fill="x", padx=4, pady=2)
 
def total_row(parent, label, value, bold=False):
    row = tk.Frame(parent, bg=BG_MAIN)
    row.pack(fill="x")
    font = FONT_TOTAL if bold else FONT_LABEL
    tk.Label(row, text=label, bg=BG_MAIN, font=font,
             fg=FG_DARK, anchor="w").pack(side="left", fill="x", expand=True)
    tk.Label(row, text=value, bg=BG_MAIN, font=font,
             fg=FG_DARK, anchor="e").pack(side="right")
 
total_row(totals_frame, "Pago con:", "$11.28", bold=True)
total_row(totals_frame, "Total:",    "$11.28", bold=True)
 
# Botones inferiores
bottom_btns = tk.Frame(right_panel, bg=BG_MAIN)
bottom_btns.pack(fill="x", padx=4, pady=(6, 4))
 
tk.Button(bottom_btns, text="📝  Notas", bg="#e0e0e0", fg=FG_DARK,
          font=FONT_SMALL, relief="flat", padx=8, pady=4,
          cursor="hand2").pack(side="left")
 
tk.Button(bottom_btns, text="⛔  Cancelar Venta", bg=BTN_RED, fg=FG_WHITE,
          font=FONT_SMALL, relief="flat", padx=8, pady=4,
          cursor="hand2").pack(side="left", padx=(8, 0))
 
tk.Button(bottom_btns, text="🖨  Imprimir copia", bg="#e0e0e0", fg=FG_DARK,
          font=FONT_SMALL, relief="flat", padx=8, pady=4,
          cursor="hand2").pack(side="right")
 
# ════════════════════════════════════════════════════════════════════════════════
root.mainloop()