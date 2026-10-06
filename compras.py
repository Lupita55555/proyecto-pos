import tkinter as tk
from tkinter import ttk

# ── Paleta de Colores (Basada en las imágenes) ────────────────────────────────
BG_MAIN        = "#f4f6f9"   # Fondo gris claro general
BG_WHITE       = "#ffffff"   # Fondo de cajas de texto
BG_TOP_BAR     = "#4d3fa3"   # Morado oscuro de la barra superior ("INVENTARIO")
BG_BTN         = "#f8f9fa"   # Fondo grisáceo de los botones de pestañas
BORDER_GRAY    = "#cccccc"   # Bordes de los elementos

FG_WHITE       = "#ffffff"
FG_DARK        = "#2d3748"
FG_PURPLE      = "#4d3fa3"   # Tono morado para los títulos de sección
FG_MUTED       = "#a0aec0"   # Gris para el texto marcador (placeholder)

# Fuentes
FONT_TOP       = ("Segoe UI", 11, "bold")
FONT_TITLE     = ("Segoe UI", 13, "bold")
FONT_LABEL     = ("Segoe UI", 10)
FONT_INPUT     = ("Segoe UI", 10)

# ── Ventana Principal ─────────────────────────────────────────────────────────
root = tk.Tk()
root.title("Ajustar Inventario")
root.geometry("1024x550")
root.configure(bg=BG_MAIN)

# ════════════════════════════════════════════════════════════════════════════════
# 1. BARRA SUPERIOR MORADA (INVENTARIO) - Foto 2
# ════════════════════════════════════════════════════════════════════════════════
top_bar = tk.Frame(root, bg=BG_TOP_BAR, height=32)
top_bar.pack(fill="x")
top_bar.pack_propagate(False)

tk.Label(top_bar, text=" INVENTARIO", bg=BG_TOP_BAR, fg=FG_WHITE, font=FONT_TOP).pack(side="left", padx=5)

# ════════════════════════════════════════════════════════════════════════════════
# 2. SUB-BARRA DE BOTONES (PESTAÑAS DE INVENTARIO) - Foto 2
# ════════════════════════════════════════════════════════════════════════════════
sub_bar = tk.Frame(root, bg="#e2e8f0", height=38, bd=1, relief="solid")
sub_bar.pack(fill="x")
sub_bar.pack_propagate(False)

# Función auxiliar para crear los botones de la sub-barra de forma rápida
def create_tab_button(parent, text, icon=""):
    btn = tk.Button(parent, text=f"{icon} {text}".strip(), bg=BG_BTN, fg=FG_DARK,
                    font=("Segoe UI", 9), relief="groove", bd=1, padx=10)
    btn.pack(side="left", padx=4, pady=4)
    return btn

# Render de las pestañas superiores de la Foto 2
create_tab_button(sub_bar, "Agregar", "➕")
btn_ajustes = create_tab_button(sub_bar, "Ajustes", "✏️")
# Resaltamos un poco el botón "Ajustes" ya que es la sección activa de la Foto 1
btn_ajustes.configure(bg=BG_WHITE, font=("Segoe UI", 9, "bold"))

create_tab_button(sub_bar, "Productos bajos en Inventario", "📉")
create_tab_button(sub_bar, "Reporte de Inventario", "📋")
create_tab_button(sub_bar, "Reporte de Movimientos", "📖")

# Separador horizontal sutil debajo de las pestañas
ttk.Separator(root, orient="horizontal").pack(fill="x")

# ════════════════════════════════════════════════════════════════════════════════
# 3. CONTENIDO PRINCIPAL: AJUSTAR INVENTARIO - Foto 1
# ════════════════════════════════════════════════════════════════════════════════
content_frame = tk.Frame(root, bg=BG_MAIN)
content_frame.pack(fill="both", expand=True, padx=25, pady=20)

# Título de la sección
tk.Label(content_frame, text="AJUSTAR INVENTARIO", bg=BG_MAIN, fg=FG_PURPLE,
         font=FONT_TITLE, anchor="w").pack(fill="x", pady=(0, 20))

# Contenedor para el buscador (Etiqueta + Entrada de texto)
search_row = tk.Frame(content_frame, bg=BG_MAIN)
search_row.pack(fill="x", anchor="w")

# Texto "Código del Producto"
tk.Label(search_row, text="Código del Producto", bg=BG_MAIN, fg=FG_DARK,
         font=FONT_LABEL).pack(side="left", padx=(5, 15))

# Contenedor para simular el estilo exacto de la caja de búsqueda (Borde + Icono + Texto)
entry_container = tk.Frame(search_row, bg=BG_WHITE, bd=1, relief="solid")
entry_container.pack(side="left")

# Mini icono simulado de código de barras / buscador
tk.Label(entry_container, text=" █║ ", bg=BG_WHITE, fg=FG_MUTED, font=("Arial", 10)).pack(side="left", padx=(2, 0))

# Caja de Texto de búsqueda con el texto gris provisional (Placeholder)
entry_search = tk.Entry(entry_container, bg=BG_WHITE, fg=FG_MUTED, font=FONT_INPUT,
                        bd=0, width=32)
entry_search.insert(0, "Ingresa o busca un Código de Barras")
entry_search.pack(side="left", ipady=4, padx=(0, 2))

# Eventos básicos para limpiar el texto gris simulado al dar clic
def on_focus_in(event):
    if entry_search.get() == "Ingresa o busca un Código de Barras":
        entry_search.delete(0, "end")
        entry_search.configure(fg=FG_DARK)

def on_focus_out(event):
    if entry_search.get() == "":
        entry_search.insert(0, "Ingresa o busca un Código de Barras")
        entry_search.configure(fg=FG_MUTED)

entry_search.bind("<FocusIn>", on_focus_in)
entry_search.bind("<FocusOut>", on_focus_out)

# ════════════════════════════════════════════════════════════════════════════════
root.mainloop()