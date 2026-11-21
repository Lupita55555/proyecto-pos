# vistas/inventario.py - Módulo de Inventario: barra de secciones + contenido intercambiable
import tkinter as tk
from tkinter import ttk, messagebox

from controladores.sesion import sesion
from vistas.inventario_operaciones import PantallaAgregar, PantallaAjustes
from vistas.inventario_reportes import PantallaBajos, PantallaInventario, PantallaMovimientos, PantallaKardex

BG_MAIN = "#f0f4f8"
BG_TITLE = "#4a3f9f"
BG_WHITE = "#ffffff"
ACCENT_BTN = "#4a90d9"
BTN_GRAY = "#e0e0e0"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GRAY = "#9e9e9e"

# (clave, texto, solo administrador, pantalla)
SECCIONES = [
    ("agregar", "➕ Agregar", True, PantallaAgregar),
    ("ajustes", "✏ Ajustes", False, PantallaAjustes),            # el cajero necesita autorización de un admin
    ("bajos", "🔴 Productos bajos en Inventario", False, PantallaBajos),
    ("reporte", "📋 Reporte de Inventario", True, PantallaInventario),
    ("movimientos", "📖 Reporte de Movimientos", True, PantallaMovimientos),
    ("kardex", "📑 Kardex de inventario", True, PantallaKardex),
]


class VistaInventario(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_MAIN)
        self.botones = {}
        self._fg_normal = {}
        self.pantalla = None
        self.clave_actual = None

        style = ttk.Style()
        style.configure("Inv.Treeview", rowheight=24, font=("Segoe UI", 9))
        style.configure("Inv.Treeview.Heading", font=("Segoe UI", 9, "bold"))

        banner = tk.Frame(self, bg=BG_TITLE, height=28)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text="  INVENTARIO", bg=BG_TITLE, fg=FG_WHITE,
                 font=("Segoe UI", 11, "bold")).pack(side="left", pady=4)

        barra = tk.Frame(self, bg=BG_MAIN, pady=6)
        barra.pack(fill="x", padx=8)
        for clave, texto, solo_admin, _clase in SECCIONES:
            bloqueado = solo_admin and not sesion.es_admin
            b = tk.Button(barra, text=texto, bg=BTN_GRAY, fg=FG_GRAY if bloqueado else FG_DARK,
                          font=("Segoe UI", 8), relief="flat", bd=1, padx=8, pady=4, cursor="hand2",
                          command=lambda c=clave: self.mostrar(c))
            b.pack(side="left", padx=2)
            self.botones[clave] = b
            self._fg_normal[clave] = FG_GRAY if bloqueado else FG_DARK

        self.contenido = tk.Frame(self, bg=BG_WHITE)
        self.contenido.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        primera = next(c for c, _t, solo_admin, _cl in SECCIONES if not solo_admin or sesion.es_admin)
        self.mostrar(primera)

    def mostrar(self, clave):
        _c, _t, solo_admin, clase = next(s for s in SECCIONES if s[0] == clave)
        if solo_admin and not sesion.es_admin:
            messagebox.showwarning("Acceso restringido", "Esta sección es solo para el administrador.",
                                   parent=self)
            return
        if clave == self.clave_actual:
            return
        if self.pantalla is not None:
            self.pantalla.destroy()
        self.pantalla = clase(self.contenido)
        self.pantalla.pack(fill="both", expand=True)
        self.clave_actual = clave
        for c, b in self.botones.items():
            b.config(bg=ACCENT_BTN if c == clave else BTN_GRAY,
                     fg=FG_WHITE if c == clave else self._fg_normal[c])