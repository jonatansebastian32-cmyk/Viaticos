# run.py
import locale
import sys
import os
import tkinter as tk
from tkinter import messagebox

# --- INICIO DE LA SOLUCIÓN DE IMPORTACIÓN ---
# Añade la carpeta actual (Viaticos_App) al path de Python
# para que pueda encontrar la carpeta 'app'.
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(script_dir)
# --- FIN DE LA SOLUCIÓN DE IMPORTACIÓN ---


# --- Comprobación de Dependencias ---
try:
    import ttkbootstrap as ttk
    from PIL import Image, ImageTk
    import pandas as pd
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
except ImportError as e:
    messagebox.showerror("Error de Dependencias",
                         f"Faltan librerías clave. Instálelas con:\n\npip install ttkbootstrap Pillow pandas matplotlib\n\nError: {e}")
    sys.exit(1)

# --- Importación de la App y Gestores ---
try:
    from app.main_app import AppControlViaticos
    from app.database_manager import DatabaseManager
    from app.ui_utils import setup_directorios_y_logo
except ImportError as e:
    print(f"Error fatal al cargar los módulos de la aplicación: {e}")
    messagebox.showerror("Error de Carga",
                         f"No se pudo iniciar la aplicación.\nRevise la estructura de carpetas (app/main_app.py).\nError: {e}")
    sys.exit(1)

# --- Configuración Inicial ---
try:
    locale.setlocale(locale.LC_ALL, 'es_MX.UTF-8')
except locale.Error:
    try:
        locale.setlocale(locale.LC_ALL, 'Spanish_Mexico')
    except locale.Error:
        print("Advertencia: No se pudo establecer la localización. Usando formato estándar.")


def inicializar_base_de_datos():
    """
    Se asegura de que la DB y los usuarios por defecto existan
    antes de lanzar la aplicación principal.
    """
    try:
        # script_dir ya está definido arriba como la carpeta Viaticos_App
        data_folder_name = "datos_app_VIATICOS"
        project_root = script_dir

        persistent_storage_dir = os.path.join(project_root, data_folder_name)
        db_name = os.path.join(persistent_storage_dir, "viaticos.db")
        facturas_folder = os.path.join(persistent_storage_dir, "facturas")

        # Ruta correcta al logo dentro de la carpeta 'app'
        logo_path_fuente = os.path.join(project_root, "app", "assets", "logo_planelec.png")
        logo_path_destino = os.path.join(persistent_storage_dir, "logo_planelec.png")

        # 1. Asegurar que las carpetas y el logo existan
        setup_directorios_y_logo(
            persistent_storage_dir, facturas_folder, logo_path_fuente, logo_path_destino, "logo_planelec.png"
        )

        # 2. Inicializar el gestor de DB
        db = DatabaseManager(db_name)

        # 3. Registrar usuarios por defecto (admin/user) si no existen
        db.registrar_usuarios_iniciales()

        return True

    except Exception as e:
        messagebox.showerror("Error Crítico de Inicialización",
                             f"No se pudo configurar la base de datos o las carpetas.\n\nError: {e}")
        return False


# --- Ejecución de la App ---
if __name__ == "__main__":

    # Primero, inicializar la DB y los usuarios
    if inicializar_base_de_datos():
        # Si todo está bien, lanzar la aplicación
        app = AppControlViaticos()
        app.mainloop()