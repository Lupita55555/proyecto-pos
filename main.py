# main.py - Punto de entrada del programa:  python main.py
import tkinter as tk

from db.conexion import inicializar_db
from controladores.sesion import sesion
from vistas.login import VentanaLogin
from vistas.ventana_principal import VentanaPrincipal


def main():
    inicializar_db()
    root = tk.Tk()
    from controladores import registro
    registro.instalar(root)
    root.withdraw()                      # oculta la ventana principal mientras se hace login

    while True:
        login = VentanaLogin(root)
        root.wait_window(login)          # espera a que se cierre el login

        if not sesion.activa:            # pulsó Salir o cerró la ventana
            root.destroy()
            return

        app = VentanaPrincipal(root)
        root.deiconify()
        root.mainloop()                  # termina con root.quit() (cierre de turno) o root.destroy() (Salir)

        if not app.volver_al_login:      # el usuario eligió Salir: la ventana ya se destruyó
            return

        app.desmontar()                  # turno cerrado: limpia la ventana y vuelve al login
        root.withdraw()


if __name__ == "__main__":
    main()
