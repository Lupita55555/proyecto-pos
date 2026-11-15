# main.py - Punto de entrada del programa:  python main.py
import tkinter as tk

from db.conexion import inicializar_db
from controladores.sesion import sesion
from vistas.login import VentanaLogin
from vistas.ventana_principal import VentanaPrincipal


def main():
    inicializar_db()
    root = tk.Tk()
    root.withdraw()                      # oculta la ventana principal mientras se hace login

    login = VentanaLogin(root)
    root.wait_window(login)              # espera a que se cierre el login

    if not sesion.activa:                # pulsó Salir o cerró la ventana
        root.destroy()
        return

    VentanaPrincipal(root)
    root.deiconify()
    root.mainloop()


if __name__ == "__main__":
    main()