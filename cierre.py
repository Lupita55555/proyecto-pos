import tkinter as tk
from tkinter import ttk

# ── Paleta ────────────────────────────────────────────────────────────────────
BG_MAIN    = "#f0f0f0"
BG_HEADER  = "#4a3f9f"   # morado
BG_WHITE   = "#ffffff"
BG_ROW     = "#dce8f5"   # fila azul claro de la pregunta
BTN_GRAY   = "#d0d0d0"
FG_WHITE   = "#ffffff"
FG_DARK    = "#1a1a1a"

FONT_TITLE = ("Segoe UI", 12, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD  = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)

# ── Ventana ───────────────────────────────────────────────────────────────────
root = tk.Tk()
root.title("Cierre de turno")
root.geometry("420x220")
root.configure(bg=BG_MAIN)
root.resizable(False, False)

# ════════════════════════════════════════════════════════════════════════════════
# 1. BANNER
# ════════════════════════════════════════════════════════════════════════════════
banner = tk.Frame(root, bg=BG_HEADER, height=34)
banner.pack(fill="x")
banner.pack_propagate(False)
tk.Label(banner, text="  CIERRE DE TURNO", bg=BG_HEADER, fg=FG_WHITE,
         font=FONT_TITLE).pack(side="left", pady=6)

# ════════════════════════════════════════════════════════════════════════════════
# 2. TEXTO DESCRIPTIVO
# ════════════════════════════════════════════════════════════════════════════════
tk.Label(root,
         text="Por favor cuenta el dinero en caja e ingrésalo para proceder con el cierre\nde turno.",
         bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL, justify="left"
         ).pack(anchor="w", padx=12, pady=(10, 8))

ttk.Separator(root, orient="horizontal").pack(fill="x", padx=0)

# ════════════════════════════════════════════════════════════════════════════════
# 3. FILA DE PREGUNTA
# ════════════════════════════════════════════════════════════════════════════════
row = tk.Frame(root, bg=BG_ROW, pady=10)
row.pack(fill="x")

tk.Label(row, text="  ¿Cuánto efectivo hay en Caja?", bg=BG_ROW,
         font=FONT_BOLD, fg=FG_DARK).pack(side="left")

# Campo numérico con botones ▲▼ (Spinbox)
spin = tk.Spinbox(row, from_=0, to=999999, width=10,
                  font=("Segoe UI", 11), relief="solid", bd=1,
                  justify="right")
spin.delete(0, "end")
spin.insert(0, "100")
spin.pack(side="right", padx=12, ipady=4)

ttk.Separator(root, orient="horizontal").pack(fill="x")

# ════════════════════════════════════════════════════════════════════════════════
# 4. BOTONES
# ════════════════════════════════════════════════════════════════════════════════
btn_row = tk.Frame(root, bg=BG_MAIN, pady=12)
btn_row.pack(fill="x")

tk.Button(btn_row, text="🔒  Cerrar Turno", bg=BTN_GRAY, fg=FG_DARK,
          font=FONT_BOLD, relief="flat", bd=1,
          padx=24, pady=8, cursor="hand2").pack(side="left", padx=(30, 8))

tk.Button(btn_row, text="Cancelar", bg=BTN_GRAY, fg=FG_DARK,
          font=FONT_LABEL, relief="flat", bd=1,
          padx=24, pady=8, cursor="hand2").pack(side="left")

# ════════════════════════════════════════════════════════════════════════════════
root.mainloop()