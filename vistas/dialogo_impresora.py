# vistas/dialogo_impresora.py - Elegir la impresora de tickets y el ancho del papel
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import impresion as c_imp
from vistas.dialogos_venta import _Base, BG_MAIN, FG_DARK, FG_GRAY, FONT_LABEL, FONT_BOLD


class DialogoImpresora(_Base):
    def __init__(self, master):
        super().__init__(master, "Impresora de tickets", 460)
        cfg = c_imp.leer_config()
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text="Impresora:", bg=BG_MAIN, fg=FG_DARK, font=FONT_BOLD).pack(anchor="w")
        self.cb = ttk.Combobox(cuerpo, state="readonly", font=FONT_LABEL, width=52)
        self.cb.pack(fill="x", pady=(2, 8), ipady=2)
        tk.Label(cuerpo, text="Papel:", bg=BG_MAIN, fg=FG_DARK, font=FONT_BOLD).pack(anchor="w")
        self.papel = tk.StringVar(value=cfg["papel"])
        fila = tk.Frame(cuerpo, bg=BG_MAIN)
        fila.pack(anchor="w", pady=(2, 6))
        for papel in c_imp.PAPELES:
            tk.Radiobutton(fila, text=f"{papel}  ({c_imp.PAPELES[papel]} caracteres)", value=papel,
                           variable=self.papel, bg=BG_MAIN, font=FONT_LABEL).pack(side="left", padx=(0, 14))
        if not c_imp.disponible():
            aviso = "La impresión solo funciona en Windows."
        else:
            aviso = "Elige la impresora instalada en Windows. «Prueba» imprime un ticket de ejemplo."
        tk.Label(cuerpo, text=aviso, bg=BG_MAIN, fg=FG_GRAY, font=("Segoe UI", 8), wraplength=420,
                 justify="left").pack(anchor="w")

        nombres = c_imp.listar_impresoras()
        if cfg["impresora"] and cfg["impresora"] not in nombres:
            nombres.append(cfg["impresora"])           # una guardada que ya no aparece se conserva
        self.cb["values"] = [c_imp.SIN_ELEGIR] + nombres
        self.cb.set(cfg["impresora"] or c_imp.SIN_ELEGIR)

        fila_b = tk.Frame(cuerpo, bg=BG_MAIN)
        fila_b.pack(anchor="w", pady=(12, 0))
        tk.Button(fila_b, text="Guardar", bg="#d0d0d0", fg=FG_DARK, font=FONT_BOLD, relief="flat", bd=1,
                  padx=18, pady=5, cursor="hand2", command=self._aceptar).pack(side="left", padx=(0, 8))
        tk.Button(fila_b, text="🖨 Prueba", bg="#d0d0d0", fg=FG_DARK, font=FONT_LABEL, relief="flat", bd=1,
                  padx=14, pady=5, cursor="hand2", command=self._prueba).pack(side="left", padx=(0, 8))
        tk.Button(fila_b, text="Cancelar", bg="#d0d0d0", fg=FG_DARK, font=FONT_LABEL, relief="flat", bd=1,
                  padx=14, pady=5, cursor="hand2", command=self._cancelar).pack(side="left")
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar()

    def _guardar(self):
        c_imp.guardar_config(self.cb.get(), self.papel.get())

    def _prueba(self):
        try:
            self._guardar()
            pdf = c_imp.imprimir_texto(c_imp.texto_prueba())
        except c_imp.ErrorImpresion as e:
            messagebox.showwarning("Impresora", str(e), parent=self)
            return
        messagebox.showinfo("Impresora", f"Prueba guardada como PDF en:\n{pdf}" if pdf
                            else "Se mandó la prueba a la impresora.", parent=self)

    def _aceptar(self):
        try:
            self._guardar()
        except c_imp.ErrorImpresion as e:
            messagebox.showwarning("Impresora", str(e), parent=self)
            return
        self.resultado = True
        self.destroy()


def configurar_impresora(master):
    dlg = DialogoImpresora(master)
    master.wait_window(dlg)
    return dlg.resultado
