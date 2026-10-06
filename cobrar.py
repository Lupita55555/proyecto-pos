import tkinter as tk
from tkinter import ttk

# ── Paleta ────────────────────────────────────────────────────────────────────
BG_MAIN    = "#dce8f5"
BG_HEADER  = "#1a4f8a"
BG_WHITE   = "#ffffff"
BG_RIGHT   = "#f0f4f8"
FG_WHITE   = "#ffffff"
FG_DARK    = "#1a1a1a"
FG_BLUE    = "#1565c0"
FG_PRICE   = "#1a6abf"
BTN_GRAY   = "#e0e0e0"
BTN_YELLOW = "#f9a825"
BTN_SEL    = "#1a6abf"   # ícono activo (Efectivo)

FONT_TITLE  = ("Segoe UI", 11, "bold")
FONT_LABEL  = ("Segoe UI", 9)
FONT_BOLD   = ("Segoe UI", 10, "bold")
FONT_SMALL  = ("Segoe UI", 8)
FONT_AMOUNT = ("Segoe UI", 38, "bold")
FONT_PAGO   = ("Segoe UI", 14, "bold")
FONT_CAMBIO = ("Segoe UI", 14, "bold")
FONT_COUNT  = ("Segoe UI", 22, "bold")

# ── Ventana ───────────────────────────────────────────────────────────────────
root = tk.Tk()
root.title("Venta de Productos: Cobrar")
root.geometry("720x480")
root.configure(bg=BG_MAIN)
root.resizable(False, False)

# ════════════════════════════════════════════════════════════════════════════════
# LAYOUT: panel izquierdo | panel derecho
# ════════════════════════════════════════════════════════════════════════════════
left  = tk.Frame(root, bg=BG_MAIN)
left.pack(side="left", fill="both", expand=True)

right = tk.Frame(root, bg=BG_RIGHT, width=210, bd=1, relief="solid")
right.pack(side="right", fill="y")
right.pack_propagate(False)

# ════════════════════════════════════════════════════════════════════════════════
# PANEL IZQUIERDO
# ════════════════════════════════════════════════════════════════════════════════

# Banner COBRAR
banner = tk.Frame(left, bg=BG_HEADER, height=32)
banner.pack(fill="x")
banner.pack_propagate(False)
tk.Label(banner, text="  COBRAR", bg=BG_HEADER, fg=FG_WHITE,
         font=FONT_TITLE).pack(side="left", pady=4)

# Monto total
tk.Label(left, text="$11.28", bg=BG_MAIN,
         fg=FG_PRICE, font=FONT_AMOUNT).pack(pady=(20, 10))

# ── Métodos de pago ───────────────────────────────────────────────────────────
methods_frame = tk.Frame(left, bg=BG_MAIN)
methods_frame.pack(pady=(0, 20), padx=20, anchor="w")

methods = [
    ("💰", "Efectivo",     True),
    ("💳", "Tarjeta",      False),
    ("🪙", "Mixto",        False),
    ("💵", "Transferencia",False),
]

for icon, label, active in methods:
    col = tk.Frame(methods_frame, bg=BG_MAIN)
    col.pack(side="left", padx=12)

    # Contenedor del ícono
    icon_bg = BTN_SEL if active else BTN_GRAY
    icon_frame = tk.Frame(col, bg=icon_bg, width=64, height=64,
                          bd=2, relief="solid" if active else "flat")
    icon_frame.pack()
    icon_frame.pack_propagate(False)
    tk.Label(icon_frame, text=icon, bg=icon_bg,
             font=("Segoe UI", 22)).place(relx=0.5, rely=0.5, anchor="center")

    tk.Label(col, text=label, bg=BG_MAIN,
             font=FONT_LABEL, fg=FG_DARK).pack(pady=(4, 0))

# ── Pagó Con / Su Cambio ──────────────────────────────────────────────────────
totals = tk.Frame(left, bg=BG_MAIN)
totals.pack(anchor="w", padx=40, pady=(10, 0))

# Pagó Con
pago_row = tk.Frame(totals, bg=BG_MAIN)
pago_row.pack(anchor="w", pady=6)
tk.Label(pago_row, text="Pagó Con:", bg=BG_MAIN,
         font=FONT_PAGO, fg=FG_DARK).pack(side="left", padx=(0, 10))
pago_entry = tk.Entry(pago_row, font=("Segoe UI", 14), width=12,
                       relief="solid", bd=1, fg=FG_BLUE)
pago_entry.insert(0, "$11.28")
pago_entry.pack(side="left", ipady=4)

# Su Cambio
cambio_row = tk.Frame(totals, bg=BG_MAIN)
cambio_row.pack(anchor="w", pady=2)
tk.Label(cambio_row, text="Su Cambio:", bg=BG_MAIN,
         font=FONT_CAMBIO, fg=FG_DARK).pack(side="left", padx=(0, 10))
tk.Label(cambio_row, text="$0.00", bg=BG_MAIN,
         font=FONT_CAMBIO, fg=FG_BLUE).pack(side="left")

# ════════════════════════════════════════════════════════════════════════════════
# PANEL DERECHO
# ════════════════════════════════════════════════════════════════════════════════
pad = dict(fill="x", padx=10)

tk.Button(right, text="🖨  F1 – Cobrar e Imprimir",
          bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
          relief="flat", bd=1, padx=8, pady=10,
          cursor="hand2").pack(**pad, pady=(16, 6))

tk.Button(right, text="🪙  F2 – Cobrar sin imprimir",
          bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
          relief="flat", bd=1, padx=8, pady=10,
          cursor="hand2").pack(**pad, pady=6)

tk.Button(right, text="⌨  ESC – Cancelar",
          bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
          relief="flat", bd=1, padx=8, pady=10,
          cursor="hand2").pack(**pad, pady=6)

ttk.Separator(right, orient="horizontal").pack(fill="x", padx=10, pady=8)

tk.Button(right, text="📝  F4 – Ingresar notas",
          bg=BTN_YELLOW, fg=FG_DARK, font=FONT_LABEL,
          relief="flat", padx=8, pady=6,
          cursor="hand2").pack(**pad)

ttk.Separator(right, orient="horizontal").pack(fill="x", padx=10, pady=8)

tk.Label(right, text="Total de Artículos:", bg=BG_RIGHT,
         font=FONT_BOLD, fg=FG_BLUE).pack()
tk.Label(right, text="1", bg=BG_RIGHT,
         font=FONT_COUNT, fg=FG_BLUE).pack()

# ════════════════════════════════════════════════════════════════════════════════
root.mainloop()