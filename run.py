# run.py
import locale
import sys
import tkinter as tk
from tkinter import messagebox

# Importar la clase principal de la aplicación
# NOTA: Importamos messagebox directamente de tk para manejar errores de dependencias iniciales
try:
    from app.main_app import AppControlViaticos
except ImportError as e:
    # Este bloque solo se ejecutará si la estructura de carpetas o el nombre de la clase es incorrecto.
    print(f"Error fatal al cargar la aplicación principal: {e}")
    messagebox.showerror("Error de Carga", "No se pudo iniciar la aplicación. Revise la estructura de carpetas (app/main_app.py) y el nombre de la clase (AppControlViaticos).")
    sys.exit(1)


# --- Configuración Inicial ---
try:
    locale.setlocale(locale.LC_ALL, 'es_MX.UTF-8')
except locale.Error:
    try:
        locale.setlocale(locale.LC_ALL, 'Spanish_Mexico')
    except locale.Error:
        print("Advertencia: No se pudo establecer la localización. Usando formato estándar.")


# --- Ejecución de la App ---
if __name__ == "__main__":
    try:
        # Se requiere ttkbootstrap y PIL al inicio
        import ttkbootstrap as ttk
        from PIL import Image, ImageTk
    except ImportError:
        messagebox.showerror("Error de Dependencias",
                             "Faltan librerías clave (ttkbootstrap, Pillow). Instálelas con pip.")
        sys.exit(1)

    app = AppControlViaticos()
    app.mainloop()