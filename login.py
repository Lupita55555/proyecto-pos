import tkinter as tk
from tkinter import ttk

# ── Paleta ────────────────────────────────────────────────────────────────────
BG_MAIN   = "#f0f0f0"
BG_WHITE  = "#ffffff"
FG_DARK   = "#1a1a1a"
FG_BLUE   = "#1565c0"
FG_TITLE  = "#4a148c"   # morado del título
BTN_GRAY  = "#d0d0d0"

FONT_TITLE = ("Segoe UI", 14, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD  = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)
FONT_LINK  = ("Segoe UI", 9, "underline")

# ── Ventana ───────────────────────────────────────────────────────────────────
root = tk.Tk()
root.title("CopyTec – Comenzar Nuevo Turno")
root.geometry("400x260")
root.configure(bg=BG_MAIN)
root.resizable(False, False)

# ════════════════════════════════════════════════════════════════════════════════
# CUERPO PRINCIPAL
# ════════════════════════════════════════════════════════════════════════════════
main = tk.Frame(root, bg=BG_MAIN, padx=16, pady=12)
main.pack(fill="both", expand=True)

# ── Fila superior: candado + título/subtítulo ─────────────────────────────────
top_row = tk.Frame(main, bg=BG_MAIN)
top_row.pack(fill="x", pady=(0, 10))

# Ícono candado (emoji grande como placeholder)
lock_lbl = tk.Label(top_row, text="🔒", bg=BG_MAIN, font=("Segoe UI", 36))
lock_lbl.pack(side="left", padx=(0, 12))

text_block = tk.Frame(top_row, bg=BG_MAIN)
text_block.pack(side="left", fill="x", expand=True)

tk.Label(text_block, text="Comenzar nuevo turno", bg=BG_MAIN,
         fg=FG_TITLE, font=FONT_TITLE, justify="left").pack(anchor="w")
tk.Label(text_block,
         text="Por favor ingresa tu usuario y contraseña para\ncontinuar.",
         bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL, justify="left").pack(anchor="w")

ttk.Separator(main, orient="horizontal").pack(fill="x", pady=(0, 8))

# ── Campo Usuario ─────────────────────────────────────────────────────────────
tk.Label(main, text="Usuario:", bg=BG_MAIN,
         font=FONT_BOLD, fg=FG_DARK).pack(anchor="w")

usuario_var = tk.StringVar(value="admin")
usuario_cb = ttk.Combobox(main, textvariable=usuario_var,
                           values=["admin"], font=FONT_LABEL)
usuario_cb.pack(fill="x", pady=(2, 8), ipady=3)

# ── Campo Contraseña ──────────────────────────────────────────────────────────
pass_row = tk.Frame(main, bg=BG_MAIN)
pass_row.pack(fill="x")
tk.Label(pass_row, text="Contraseña:", bg=BG_MAIN,
         font=FONT_BOLD, fg=FG_DARK).pack(side="left")
tk.Label(pass_row, text="Olvidé mi contraseña", bg=BG_MAIN,
         fg=FG_BLUE, font=FONT_LINK, cursor="hand2").pack(side="right")

pass_entry = tk.Entry(main, show="•", font=FONT_LABEL,
                      relief="solid", bd=1)
pass_entry.insert(0, "12345")
pass_entry.pack(fill="x", pady=(2, 12), ipady=4)

# ── Botones ───────────────────────────────────────────────────────────────────
btn_row = tk.Frame(main, bg=BG_MAIN)
btn_row.pack(fill="x")

tk.Button(btn_row, text="🔓  Acceder", bg=BTN_GRAY, fg=FG_DARK,
          font=FONT_BOLD, relief="flat", bd=1, padx=20, pady=5,
          cursor="hand2").pack(side="left", padx=(0, 8))

tk.Button(btn_row, text="Salir", bg=BTN_GRAY, fg=FG_DARK,
          font=FONT_LABEL, relief="flat", bd=1, padx=20, pady=5,
          cursor="hand2").pack(side="left")

# ════════════════════════════════════════════════════════════════════════════════
root.mainloop()