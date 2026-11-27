# vistas/corte.py - Pantalla de Corte (verde): corte de cajero y corte del día
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import corte as c_corte
from controladores.dinero import formato
from controladores.sesion import sesion

BG_MAIN = "#f5f5f5"
BG_HEADER = "#2c6e2c"
BG_EMPTY = "#e8e8e8"
BG_SEL_RED = "#fdecea"
BORDER_RED = "#e53935"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_BLUE = "#1565c0"
FG_GREEN = "#2e7d32"
FG_RED = "#c62828"
FG_GRAY = "#757575"
BTN_GRAY = "#9e9e9e"
BTN_ON = "#2c6e2c"

FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_SMALL = ("Segoe UI", 8)
FONT_SEC = ("Segoe UI", 11, "bold")
FONT_TOTAL = ("Segoe UI", 10, "bold")

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
MAX_FILAS_LISTA = 5


def _fecha(s):
    """'2026-01-13 16:00:00' -> '13/Ene/2026'"""
    anio, mes, dia = s[:10].split("-")
    return f"{int(dia):02d}/{MESES[int(mes) - 1]}/{anio}"


def _hora(s):
    """'2026-01-13 16:03:00' -> '4:03 pm'"""
    h = int(s[11:13])
    return f"{h % 12 or 12}:{s[14:16]} {'am' if h < 12 else 'pm'}"


def _mas(x):
    return f"+ {formato(x)}"


def _menos(x):
    return f"- {formato(x)}"


class VistaCorte(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_MAIN)
        self.modo = "CAJERO"
        self.corte = None
        self._construir()
        self._refrescar()

    # ── Estructura fija ───────────────────────────────────────────────────────
    def _construir(self):
        header = tk.Frame(self, bg=BG_HEADER, height=34)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="  CORTE", bg=BG_HEADER, fg=FG_WHITE, font=FONT_TITLE).pack(side="left", pady=4)

        barra = tk.Frame(self, bg=BG_MAIN, pady=6)
        barra.pack(fill="x", padx=8)
        self.btn_cajero = tk.Button(barra, text="✂ Hacer corte de cajero", fg=FG_WHITE, font=FONT_SMALL,
                                    relief="flat", padx=10, pady=4, cursor="hand2",
                                    command=lambda: self._cambiar_modo("CAJERO"))
        self.btn_cajero.pack(side="left", padx=(0, 4))
        self.btn_dia = tk.Button(barra, text="📋 Hacer corte del día", fg=FG_WHITE, font=FONT_SMALL,
                                 relief="flat", padx=10, pady=4, cursor="hand2",
                                 command=lambda: self._cambiar_modo("DIA"))
        self.btn_dia.pack(side="left")
        tk.Button(barra, text="💾 Registrar este corte", bg=FG_BLUE, fg=FG_WHITE, font=FONT_SMALL,
                  relief="flat", padx=10, pady=4, cursor="hand2",
                  command=self._registrar).pack(side="right")

        self.intro = tk.Frame(self, bg=BG_MAIN)
        self.intro.pack(fill="x", padx=12, pady=(0, 2))
        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=8, pady=4)

        cuerpo = tk.Frame(self, bg=BG_MAIN)
        cuerpo.pack(fill="both", expand=True, padx=12)
        self.izq = tk.Frame(cuerpo, bg=BG_MAIN)
        self.izq.pack(side="left", fill="both", expand=True, padx=(0, 10))
        self.der = tk.Frame(cuerpo, bg=BG_MAIN)
        self.der.pack(side="left", fill="both", expand=True)

    # ── Acciones ──────────────────────────────────────────────────────────────
    def _cambiar_modo(self, modo):
        if modo == "DIA" and not c_corte.puede_corte_dia(sesion.usuario):
            messagebox.showwarning("Acceso restringido",
                                   "Solo el administrador puede hacer el corte del día.", parent=self)
            return
        self.modo = modo
        self._refrescar()

    def _refrescar(self):
        try:
            self.corte = c_corte.calcular(self.modo, sesion.caja, sesion.turno)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo calcular el corte:\n{e}", parent=self)
            return
        self._pintar()

    def _registrar(self):
        c = self.corte
        if c is None or c["sin_turnos"]:
            messagebox.showinfo("Corte", "No hay turnos que registrar.", parent=self)
            return
        if c["modo"] == "DIA" and c["abiertos"]:
            nombres = ", ".join(t["nombre_real"] for t in c["abiertos"])
            if not messagebox.askyesno(
                    "Turnos abiertos",
                    f"Todavía hay turnos abiertos: {nombres}.\n"
                    "Sus cifras son provisionales y no tienen arqueo.\n\n¿Registrar el corte de todos modos?",
                    parent=self):
                return
        titulo = "corte de " + c["nombre"] if c["modo"] == "CAJERO" else "corte del día"
        if not messagebox.askyesno(
                "Registrar corte",
                f"Se registrará el {titulo}:\n\n"
                f"Ventas totales: {formato(c['ventas_totales'])}\n"
                f"Ganancia: {formato(c['ganancia'])}\n\n¿Continuar?", parent=self):
            return
        try:
            id_corte = c_corte.registrar(c, sesion.usuario)
        except c_corte.ErrorCorte as e:
            messagebox.showerror("No se pudo registrar", str(e), parent=self)
            return
        messagebox.showinfo("Corte registrado", f"El corte quedó guardado (folio {id_corte}).", parent=self)

    # ── Dibujo ────────────────────────────────────────────────────────────────
    def _oculta_caja(self):
        """El cajero no ve cuánto debería haber en caja (para no arruinar el arqueo a ciegas)."""
        return not sesion.es_admin and not c_corte.CAJERO_VE_DINERO_EN_CAJA

    def _pintar(self):
        c = self.corte
        for marco in (self.intro, self.izq, self.der):
            for w in marco.winfo_children():
                w.destroy()
        self.btn_cajero.config(bg=BTN_ON if self.modo == "CAJERO" else BTN_GRAY)
        self.btn_dia.config(bg=BTN_ON if self.modo == "DIA" else BTN_GRAY)

        if c["sin_turnos"]:
            tk.Label(self.izq, text="No hay turnos registrados hoy en esta caja.", bg=BG_MAIN,
                     fg=FG_GRAY, font=FONT_LABEL).pack(pady=30)
            return
        self._pintar_intro(c)

        izq, der = self.izq, self.der
        # ── columna izquierda ──
        self._seccion(izq, "$", "Ventas Totales", formato(c["ventas_totales"]), FG_BLUE)

        self._seccion(izq, "🖩", "Dinero en Caja")
        if self._oculta_caja():
            self._vacia(izq, "- Solo visible para el administrador -")
        else:
            self._detalle(izq, "Fondo de caja", formato(c["fondo"]))
            self._detalle(izq, "Ventas en Efectivo", _mas(c["ventas_efectivo"]), FG_GREEN)
            self._detalle(izq, "Entradas", _mas(c["total_entradas"]), FG_GREEN)
            self._detalle(izq, "Salidas", _menos(c["total_salidas"]), FG_RED)
            self._detalle(izq, "Devoluciones en efectivo", _menos(c["devoluciones"]), FG_RED)
            self._subtotal(izq, formato(c["dinero_en_caja"]))

        self._seccion(izq, "🪙", "Entradas de efectivo")
        self._lista_movs(izq, c["entradas"], "- No hubo Entradas en Efectivo -", FG_GREEN)

        self._seccion(izq, "🧾", "Impuestos")
        self._detalle(izq, "IVA (16%) – Cobrado", formato(c["iva_cobrado"]), FG_GRAY)
        self._detalle(izq, "IVA (16%) – Ventas Gravadas", formato(c["ventas_gravadas"]), FG_GRAY)
        if c["iva_devuelto"]:                      # transparencia: ya viene descontado arriba
            self._detalle(izq, "Incluye descuento de IVA por devoluciones",
                          _menos(c["iva_devuelto"]), FG_RED)

        # ── columna derecha ──
        self._seccion(der, "📈", "Ganancia", formato(c["ganancia"]), FG_BLUE)

        self._seccion(der, "🛒", "Ventas")
        self._detalle(der, "En Efectivo", _mas(c["ventas_efectivo"]), FG_GREEN)
        self._detalle(der, "Con Tarjeta", _mas(c["ventas_tarjeta"]), FG_GREEN)
        self._detalle(der, "Con Transferencia", _mas(c["ventas_transferencia"]), FG_GREEN)
        self._detalle(der, "Devoluciones de Ventas", _menos(c["devoluciones"]), FG_RED)
        self._subtotal(der, formato(c["ventas_totales"]))

        self._seccion(der, "💰", "Ingresos de contado")
        self._detalle(der, "Ventas en Efectivo", _mas(c["ventas_efectivo"]), FG_GREEN)
        self._detalle(der, "Ventas con Transferencia", _mas(c["ventas_transferencia"]), FG_GREEN)
        self._subtotal(der, formato(c["ingresos_contado"]))

        self._seccion(der, "💸", "Salidas de Efectivo")
        self._lista_movs(der, c["salidas"], "- No hubo Salidas en Efectivo -", FG_RED)

        if not self._oculta_caja():
            self._seccion(der, "🔒", "Arqueo de caja")
            if c["turnos_cerrados"]:
                self._detalle(der, "Efectivo declarado", formato(c["declarado"]))
                self._detalle(der, "Efectivo esperado", formato(c["esperado"]))
                dif = c["diferencia"]
                if dif == 0:
                    self._detalle(der, "Diferencia", "Caja cuadrada", FG_GREEN)
                else:
                    self._detalle(der, "Faltante" if dif < 0 else "Sobrante", formato(abs(dif)),
                                  FG_RED, highlight=True)
            if c["abiertos"]:
                n = len(c["abiertos"])
                self._vacia(der, f"- {n} turno(s) abierto(s): el arqueo se hace al cerrarlos -")

    def _pintar_intro(self, c):
        fila = tk.Frame(self.intro, bg=BG_MAIN)
        fila.pack(anchor="w")

        def texto(t, azul=False):
            tk.Label(fila, text=t, bg=BG_MAIN, font=FONT_LABEL,
                     fg=FG_BLUE if azul else FG_DARK).pack(side="left")

        if c["modo"] == "CAJERO":
            texto("Corte de ")
            texto(c["nombre"], True)
            texto(" iniciado el ")
        else:
            texto("Corte del día, desde el ")
        texto(_fecha(c["inicio"]), True)
        texto(" de la ")
        texto(c["caja"], True)

        fin = _hora(c["fin"]) if c["fin"] else "ahora"
        if c["modo"] == "CAJERO":
            estado = "(Turno Actual)" if not c["fin"] else "(Turno cerrado)"
        else:
            estado = f"({len(c['turnos'])} turno(s), {len(c['abiertos'])} abierto(s))"
        tk.Label(self.intro, text=f"De {_hora(c['inicio'])} a {fin} – {estado}",
                 bg=BG_MAIN, font=FONT_SMALL, fg=FG_GRAY).pack(anchor="w")

    # ── Piezas de la maqueta ──────────────────────────────────────────────────
    def _seccion(self, padre, icono, titulo, valor=None, color=FG_GREEN):
        fila = tk.Frame(padre, bg=BG_MAIN)
        fila.pack(fill="x", pady=(8, 2))
        tk.Label(fila, text=icono, bg=BG_MAIN, font=("Segoe UI", 11)).pack(side="left")
        tk.Label(fila, text=f"  {titulo}", bg=BG_MAIN, font=FONT_SEC, fg=FG_DARK).pack(side="left")
        if valor:
            tk.Label(fila, text=valor, bg=BG_MAIN, font=FONT_SEC, fg=color).pack(side="right")

    def _detalle(self, padre, etiqueta, valor, color=FG_DARK, highlight=False):
        bg = BG_SEL_RED if highlight else BG_MAIN
        fila = tk.Frame(padre, bg=bg, highlightbackground=BORDER_RED if highlight else bg,
                        highlightthickness=1 if highlight else 0)
        fila.pack(fill="x", pady=1)
        tk.Label(fila, text=etiqueta, bg=bg, font=FONT_LABEL, fg=FG_DARK, padx=20).pack(side="left")
        tk.Label(fila, text=valor, bg=bg, font=FONT_LABEL, fg=color).pack(side="right", padx=4)

    def _subtotal(self, padre, valor):
        fila = tk.Frame(padre, bg=BG_MAIN)
        fila.pack(fill="x", pady=(2, 6))
        tk.Label(fila, text=valor, bg=BG_MAIN, font=FONT_TOTAL, fg=FG_DARK).pack(side="right", padx=4)

    def _vacia(self, padre, texto):
        f = tk.Frame(padre, bg=BG_EMPTY, pady=6)
        f.pack(fill="x", pady=4)
        tk.Label(f, text=texto, bg=BG_EMPTY, font=FONT_SMALL, fg=FG_GRAY).pack()

    def _lista_movs(self, padre, movimientos, texto_vacio, color):
        if not movimientos:
            self._vacia(padre, texto_vacio)
            return
        for m in movimientos[:MAX_FILAS_LISTA]:
            self._detalle(padre, f"{_hora(m['fecha_hora'])}  {m['concepto']}", formato(m["monto"]), color)
        resto = len(movimientos) - MAX_FILAS_LISTA
        if resto > 0:
            self._vacia(padre, f"… y {resto} más")
