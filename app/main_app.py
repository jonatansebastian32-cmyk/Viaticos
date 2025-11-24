# app/main_app.py
import tkinter as tk
from tkinter import ttk, messagebox, Toplevel, filedialog
import datetime
import os
import webbrowser
import shutil
import sqlite3

# --- CORRECCIÓN DE IMPORTACIÓN ---
from app.database_manager import DatabaseManager
from app.report_generator import ReportGenerator
from app.ui_utils import format_currency, aplicar_colores_tabla, setup_directorios_y_logo

# Importaciones de librerías externas
try:
    import ttkbootstrap as ttk
    from ttkbootstrap.constants import *
    from ttkbootstrap.widgets import DateEntry
    from ttkbootstrap.widgets.scrolled import ScrolledFrame
    from PIL import Image, ImageTk
    import pandas as pd
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
except ImportError:
    pass


class AppControlViaticos(ttk.Window):

    def __init__(self):
        super().__init__(themename="litera")

        # --- LÓGICA DE LOGIN REFACTORIZADA ---
        # 1. Configuración inicial de la ventana
        self.title("Gestión de Viáticos - Iniciar Sesión")
        self.geometry("400x300")  # Tamaño inicial para login

        # 2. Setup de Rutas y DB
        self.setup_rutas_y_db()

        if not hasattr(self, 'db'):
            self.quit()  # Salir si la DB falló
            return

        # 3. Inicializar Estado de la App y Reportes
        self.admin_name = self.db.get_config()
        self.reports = ReportGenerator(self.admin_name, self.final_logo_path)

        self._center_window(width=400, height=300)

        # 4. Variables de estado
        self.ruta_factura_seleccionada = None
        self.ventana_editar_gasto = None
        self.ventana_editar_ingreso = None
        self.ventana_editar_viatico = None
        self.ventana_reembolso = None
        self.login_frame = None  # Frame para el login
        self.figura_grafica = None
        self.ax_grafica = None
        self.canvas_grafica = None
        self.pages = {}
        self.mapa_viaticos_abiertos = {}
        self.mapa_viaticos_galeria = {}
        self.mapa_viaticos_visualizar = {}

        self.user_level = None

        # 5. Iniciar con la UI de login
        self.crear_ventana_login()

    def setup_rutas_y_db(self):
        """Inicializa todas las rutas y el gestor de DB."""
        try:
            self.script_dir = os.path.dirname(os.path.abspath(__file__))  # 'app'
            self.data_folder_name = "datos_app_VIATICOS"
            self.project_root = os.path.abspath(os.path.join(self.script_dir, os.pardir))  # 'Viaticos_App'

            self.persistent_storage_dir = os.path.join(self.project_root, self.data_folder_name)
            self.logo_file_name = "logo_planelec.png"
            self.db_name = os.path.join(self.persistent_storage_dir, "viaticos.db")
            self.facturas_folder = os.path.join(self.persistent_storage_dir, "facturas")

            self.logo_path_fuente = os.path.join(self.script_dir, "assets", self.logo_file_name)
            self.logo_path_destino = os.path.join(self.persistent_storage_dir, self.logo_file_name)

            self.final_logo_path = setup_directorios_y_logo(
                self.persistent_storage_dir, self.facturas_folder, self.logo_path_fuente, self.logo_path_destino,
                self.logo_file_name
            )
            self.db = DatabaseManager(self.db_name)

        except Exception as e:
            messagebox.showerror("Error Fatal", f"No se pudo inicializar la aplicación o la base de datos: {e}")
            # No se llama a self.quit() aquí, se maneja en __init__

    def _center_window(self, width, height):
        """Centra la ventana principal en la pantalla."""
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')

    def setup_styles(self):
        self.style.configure("Treeview", rowheight=25, font=("Segoe UI", 9))
        self.style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        self.tree_colors = ('#F0F0F0', 'white')
        self.style.configure('oddrow.Treeview', background=self.tree_colors[0])
        self.style.configure('evenrow.Treeview', background=self.tree_colors[1])
        self.style.map('Treeview', background=[('selected', '#0078d4')])
        self.style.configure('closed.Treeview', foreground='#888888')
        self.style.configure("Card.TFrame", padding=10)
        self.style.configure("Card.Title.TLabel", font=("Segoe UI", 10, "bold"), bootstyle="primary")
        self.style.configure("Card.Data.TLabel", font=("Segoe UI", 16, "bold"), bootstyle="primary")

    def show_page(self, page_name):
        page = self.pages[page_name]
        page.tkraise()

    def crear_ventana_login(self):
        """Crea la UI de login DENTRO de la ventana principal."""
        self.login_frame = ttk.Frame(self, padding=20)
        self.login_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Centrar el contenido del login
        self.login_frame.columnconfigure(0, weight=1)
        self.login_frame.rowconfigure(0, weight=1)

        form_frame = ttk.Frame(self.login_frame)
        form_frame.grid(row=0, column=0)

        ttk.Label(form_frame, text="Inicio de Sesión", font=("Segoe UI", 16, "bold")).pack(pady=10)

        ttk.Label(form_frame, text="Usuario:", font=("Segoe UI", 10)).pack(anchor='w')
        self.login_user_entry = ttk.Entry(form_frame, width=30)
        self.login_user_entry.pack(fill='x', pady=5)
        self.login_user_entry.focus_set()

        ttk.Label(form_frame, text="Contraseña:", font=("Segoe UI", 10)).pack(anchor='w')
        self.login_pass_entry = ttk.Entry(form_frame, width=30, show="*")
        self.login_pass_entry.pack(fill='x', pady=5)
        self.login_pass_entry.bind("<Return>", self.verificar_login)

        btn_login = ttk.Button(form_frame, text="Ingresar", command=self.verificar_login, bootstyle=SUCCESS)
        btn_login.pack(pady=10, fill='x')

    def verificar_login(self, event=None):
        usuario = self.login_user_entry.get()
        password = self.login_pass_entry.get()

        try:
            rol = self.db.verificar_login(usuario, password)

            if rol:
                self.user_level = rol  # rol será 'admin' o 'user'
            else:
                messagebox.showerror("Error", "Usuario o contraseña incorrectos.", parent=self)
                return

            # --- ¡ÉXITO! Destruir UI de login y construir la app ---
            self.login_frame.destroy()
            self.construir_app_principal()

        except Exception as e:
            messagebox.showerror("Error de Carga", f"No se pudo cargar los datos iniciales o permisos: {e}")

    def construir_app_principal(self):
        """Llamada DESPUÉS del login. Construye la UI principal."""
        # 1. Ajustar la ventana al tamaño de la app
        self.title("Gestión de Viáticos Planelec")
        self.geometry("1400x800")
        self.minsize(1200, 700)
        self._center_window(1400, 800)

        # 2. Configurar estilos y crear widgets
        self.setup_styles()
        self.crear_widgets()  # ¡Esta función ahora se llama AQUÍ!

        # 3. Cargar datos y configurar permisos
        self.configurar_sidebar_por_permisos()
        self.load_config()
        self.actualizar_toda_la_app()
        self.show_page("dashboard")

    # -----------------------------------------------------------------
    # --- DESDE AQUÍ, EL CÓDIGO ES EL MISMO QUE TE PASÉ ANTES ---
    # -----------------------------------------------------------------

    def configurar_sidebar_por_permisos(self):
        if self.user_level == "user":
            self.btn_fondos.pack_forget()
            self.btn_gestion.pack_forget()
            self.btn_reportes_admin.pack_forget()
            self.label_header_user.config(text=f"Usuario: user (Estándar)")
        else:
            self.btn_fondos.pack(fill="x", pady=2, ipady=5)
            self.btn_gestion.pack(fill="x", pady=2, ipady=5)
            self.btn_reportes_admin.pack(fill="x", pady=2, ipady=5)
            self.label_header_user.config(text=f"Usuario: Admin")

    def load_config(self):
        try:
            self.admin_name = self.db.get_config()
            self.reports.set_admin_name(self.admin_name)
            if hasattr(self, 'entry_admin_name'):
                self.entry_admin_name.delete(0, 'end')
                self.entry_admin_name.insert(0, self.admin_name)
        except Exception as e:
            print(f"Advertencia: No se pudo cargar config: {e}")

    def save_config(self):
        try:
            new_name = self.entry_admin_name.get()
            if not new_name:
                messagebox.showwarning("Campo Vacío", "El nombre no puede estar vacío.");
                return

            self.db.save_config(new_name)
            self.admin_name = new_name
            self.reports.set_admin_name(new_name)
            messagebox.showinfo("Éxito", "Configuración guardada.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar la configuración: {e}")

    def toggle_theme(self):
        try:
            if self.style.theme.type == "darkly":
                self.style.theme_use("litera")
                self.tree_colors = ('#F0F0F0', 'white')
            else:
                self.style.theme_use("darkly")
                self.tree_colors = ('#333333', '#2A2A2A')

            self.style.configure('oddrow.Treeview', background=self.tree_colors[0])
            self.style.configure('evenrow.Treeview', background=self.tree_colors[1])

            self.actualizar_vista_gastos()
            self.actualizar_saldos_y_dashboard()
            self.actualizar_graficas()
            if self.user_level == 'admin':
                self.cargar_tablas_admin()
        except Exception as e:
            messagebox.showerror("Error de Tema", f"No se pudo cambiar el tema.\n{e}")

    def crear_widgets(self):
        """Crea toda la UI principal (Header, Sidebar, Páginas)."""
        header_frame = ttk.Frame(self, height=50, bootstyle=PRIMARY)
        header_frame.pack(side="top", fill="x")
        header_frame.pack_propagate(False)

        label_header_title = ttk.Label(header_frame, text="Gestión de Viáticos", bootstyle=(PRIMARY, INVERSE),
                                       font=("Segoe UI", 14, "bold"))
        label_header_title.pack(side="left", padx=20)

        self.label_header_user = ttk.Label(self, text="Usuario: (cargando...)", bootstyle=(PRIMARY, INVERSE),
                                           font=("Segoe UI", 12))
        self.label_header_user.pack(in_=header_frame, side="right", padx=20)

        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True)

        sidebar_frame = ttk.Frame(main_frame, width=240, bootstyle=SECONDARY)
        sidebar_frame.pack(side="left", fill="y")
        sidebar_frame.pack_propagate(False)

        content_frame = ttk.Frame(main_frame, padding=10)
        content_frame.pack(side="right", fill="both", expand=True)

        page_names = ("dashboard", "viaticos", "registrar_gasto", "fondos",
                      "galeria", "analiticas", "gestion", "reportes_admin", "configuracion")

        # Configuración del Page Manager
        for page_name in page_names:
            page_frame = ttk.Frame(content_frame)
            page_frame.grid(row=0, column=0, sticky="nsew")
            self.pages[page_name] = page_frame

        content_frame.grid_rowconfigure(0, weight=1)
        content_frame.grid_columnconfigure(0, weight=1)

        # Botones del Sidebar
        (ttk.Button(sidebar_frame, text="🏠 Dashboard", bootstyle=("secondary", "TButton"), style="Sidebar.TButton",
                    command=lambda: self.show_page("dashboard"))
         .pack(fill="x", pady=(10, 2), ipady=5))
        (ttk.Button(sidebar_frame, text="💳 Viáticos", bootstyle=("secondary", "TButton"), style="Sidebar.TButton",
                    command=lambda: self.show_page("viaticos"))
         .pack(fill="x", pady=2, ipady=5))
        (ttk.Button(sidebar_frame, text="📠 Registrar Gasto", bootstyle=("secondary", "TButton"),
                    style="Sidebar.TButton", command=lambda: self.show_page("registrar_gasto"))
         .pack(fill="x", pady=2, ipady=5))

        self.btn_fondos = ttk.Button(sidebar_frame, text="🏦 Fondos", bootstyle=("secondary", "TButton"),
                                     style="Sidebar.TButton", command=lambda: self.show_page("fondos"))
        self.btn_fondos.pack(fill="x", pady=2, ipady=5)

        (ttk.Button(sidebar_frame, text="🖼️ Galería de Facturas", bootstyle=("secondary", "TButton"),
                    style="Sidebar.TButton", command=lambda: self.show_page("galeria"))
         .pack(fill="x", pady=2, ipady=5))
        (ttk.Button(sidebar_frame, text="📈 Analíticas", bootstyle=("secondary", "TButton"), style="Sidebar.TButton",
                    command=lambda: self.show_page("analiticas"))
         .pack(fill="x", pady=2, ipady=5))

        self.btn_gestion = ttk.Button(sidebar_frame, text="⚙️ Gestión (Admin)", bootstyle=("secondary", "TButton"),
                                      style="Sidebar.TButton", command=lambda: self.show_page("gestion"))
        self.btn_gestion.pack(fill="x", pady=2, ipady=5)

        self.btn_reportes_admin = ttk.Button(sidebar_frame, text="📊 Reportes (Admin)",
                                             bootstyle=("secondary", "TButton"),
                                             style="Sidebar.TButton", command=lambda: self.show_page("reportes_admin"))
        self.btn_reportes_admin.pack(fill="x", pady=2, ipady=5)

        (ttk.Button(sidebar_frame, text="🔧 Configuración", bootstyle=("secondary", "TButton"), style="Sidebar.TButton",
                    command=lambda: self.show_page("configuracion"))
         .pack(fill="x", side="bottom", pady=10, ipady=5))

        # --- Creación de Páginas (Widgets de Contenido) ---
        self.crear_pagina_dashboard(self.pages["dashboard"])
        self.crear_pagina_viaticos(self.pages["viaticos"])
        self.crear_pagina_registrar_gasto(self.pages["registrar_gasto"])
        self.crear_pagina_fondos(self.pages["fondos"])
        self.crear_pagina_galeria(self.pages["galeria"])
        self.crear_pagina_analiticas(self.pages["analiticas"])
        self.crear_pagina_gestion(self.pages["gestion"])
        self.crear_pagina_reportes_admin(self.pages["reportes_admin"])
        self.crear_pagina_configuracion(self.pages["configuracion"])

    # --- 8 FUNCIONES PARA CREAR CADA PÁGINA ---
    # ... (Pega tus 8 funciones `crear_pagina_...` aquí) ...

    def crear_pagina_dashboard(self, page):
        ttk.Label(page, text="Dashboard Principal", font=("Segoe UI", 16, "bold")).pack(pady=10)
        frame_dashboard = ttk.Frame(page, padding=5);
        frame_dashboard.pack(fill='x', pady=5)
        card1 = ttk.Frame(frame_dashboard, bootstyle=LIGHT, borderwidth=1, relief="solid");
        card1.pack(side="left", fill="x", expand=True, padx=5)
        ttk.Label(card1, text="Saldo Total (Banco)", bootstyle=(PRIMARY, "TLabel"), font=("Segoe UI", 10, "bold")).pack(
            pady=(5, 0))
        self.label_saldo_banco = ttk.Label(card1, text="$0.00", font=("Segoe UI", 16, "bold"), bootstyle=PRIMARY);
        self.label_saldo_banco.pack(pady=(0, 5))
        card2 = ttk.Frame(frame_dashboard, bootstyle=LIGHT, borderwidth=1, relief="solid");
        card2.pack(side="left", fill="x", expand=True, padx=5)
        ttk.Label(card2, text="Saldo Total (Efectivo)", bootstyle=(PRIMARY, "TLabel"),
                  font=("Segoe UI", 10, "bold")).pack(pady=(5, 0))
        self.label_saldo_efectivo = ttk.Label(card2, text="$0.00", font=("Segoe UI", 16, "bold"), bootstyle=PRIMARY);
        self.label_saldo_efectivo.pack(pady=(0, 5))
        card3 = ttk.Frame(frame_dashboard, bootstyle=LIGHT, borderwidth=1, relief="solid");
        card3.pack(side="left", fill="x", expand=True, padx=5)
        ttk.Label(card3, text="Total Asignado (Abierto)", bootstyle=(PRIMARY, "TLabel"),
                  font=("Segoe UI", 10, "bold")).pack(pady=(5, 0))
        self.label_saldo_asignado = ttk.Label(card3, text="$0.00", font=("Segoe UI", 16, "bold"), bootstyle=PRIMARY);
        self.label_saldo_asignado.pack(pady=(0, 5))
        card4 = ttk.Frame(frame_dashboard, bootstyle=LIGHT, borderwidth=1, relief="solid");
        card4.pack(side="left", fill="x", expand=True, padx=5)
        ttk.Label(card4, text="Viáticos Activos", bootstyle=(PRIMARY, "TLabel"), font=("Segoe UI", 10, "bold")).pack(
            pady=(5, 0))
        self.label_viaticos_activos = ttk.Label(card4, text="0", font=("Segoe UI", 16, "bold"), bootstyle=PRIMARY);
        self.label_viaticos_activos.pack(pady=(0, 5))
        ttk.Separator(page, orient='horizontal').pack(fill='x', pady=15)
        frame_agenda_header = ttk.Frame(page);
        frame_agenda_header.pack(fill='x', pady=5)
        ttk.Label(frame_agenda_header, text="Agenda de Próximos Viajes (Abiertos)", font=("Arial", 14, "bold")).pack(
            anchor='w', side='left')
        btn_ver_todos = ttk.Button(frame_agenda_header, text="Ver Agenda Completa (Todos)", bootstyle=(INFO, OUTLINE),
                                   command=self.abrir_agenda_viaticos_popup)
        btn_ver_todos.pack(side='right', padx=5)
        cols = ('Salida', 'Regreso', 'Nombre', 'Persona', 'Presupuesto');
        self.tree_agenda = ttk.Treeview(page, columns=cols, show='headings', height=15)
        for col in cols: self.tree_agenda.heading(col, text=col)
        self.tree_agenda.column('Salida', width=90);
        self.tree_agenda.column('Regreso', width=90);
        self.tree_agenda.column('Nombre', width=150);
        self.tree_agenda.column('Persona', width=100);
        self.tree_agenda.column('Presupuesto', width=90, anchor='e')
        self.tree_agenda.pack(fill="both", expand=True)

    def crear_pagina_viaticos(self, page):
        ttk.Label(page, text="Movimientos de Viáticos", font=("Segoe UI", 16, "bold")).pack(pady=10)
        frame_filtros_avanzados = ttk.Frame(page, padding=5);
        frame_filtros_avanzados.pack(fill='x')
        ttk.Label(frame_filtros_avanzados, text="Buscar Concepto:").grid(row=0, column=0, padx=5, pady=5)
        self.filtro_concepto = ttk.Entry(frame_filtros_avanzados);
        self.filtro_concepto.grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        ttk.Label(frame_filtros_avanzados, text="Desde:").grid(row=1, column=0, padx=5, pady=5)
        self.filtro_fecha_inicio = DateEntry(frame_filtros_avanzados, width=12, dateformat='%Y-%m-%d',
                                             bootstyle=PRIMARY)
        self.filtro_fecha_inicio.grid(row=1, column=1, padx=5, pady=5, sticky='w')
        ttk.Label(frame_filtros_avanzados, text="Hasta:").grid(row=1, column=2, padx=5, pady=5)
        self.filtro_fecha_fin = DateEntry(frame_filtros_avanzados, width=12, dateformat='%Y-%m-%d', bootstyle=PRIMARY)
        self.filtro_fecha_fin.grid(row=1, column=3, padx=5, pady=5, sticky='w')
        btn_filtrar = ttk.Button(frame_filtros_avanzados, text="🔍 Filtrar", bootstyle=PRIMARY,
                                 command=self.actualizar_vista_gastos)
        btn_filtrar.grid(row=0, column=2, padx=5, pady=5, rowspan=2, sticky='nsew')
        btn_limpiar_filtro = ttk.Button(frame_filtros_avanzados, text="Limpiar", bootstyle=SECONDARY,
                                        command=self.limpiar_filtros)
        btn_limpiar_filtro.grid(row=0, column=3, padx=5, pady=5, rowspan=2, sticky='nsew')
        frame_filtros_avanzados.columnconfigure(1, weight=1)
        ttk.Separator(page, orient='horizontal').pack(fill='x', pady=10)
        f_seleccion_viatico = ttk.Frame(page);
        f_seleccion_viatico.pack(fill='x')
        ttk.Label(f_seleccion_viatico, text="Seleccionar Viático:").pack(anchor='w', side='left', padx=(0, 5))

        self.check_mostrar_cerrados_var = tk.BooleanVar(value=True)  # Marcado por defecto

        self.check_mostrar_cerrados = ttk.Checkbutton(f_seleccion_viatico, text="Mostrar cerrados",
                                                      variable=self.check_mostrar_cerrados_var,
                                                      command=self.cargar_viaticos_dropdowns, bootstyle="round-toggle")
        self.check_mostrar_cerrados.pack(anchor='w', side='right', padx=5)
        self.combo_viatico_visualizar = ttk.Combobox(f_seleccion_viatico, state="readonly");
        self.combo_viatico_visualizar.pack(fill='x', pady=5, expand=True)
        self.combo_viatico_visualizar.bind("<<ComboboxSelected>>", self.limpiar_filtros)
        self.label_resumen_viatico = ttk.Label(page, text="Seleccione un viático...", style="Resumen.TLabel");
        self.label_resumen_viatico.pack(pady=10)
        cols = ('ID', 'Fecha/Hora', 'Concepto', 'Monto', 'Metodo', 'Facturado', 'Factura');
        self.tree_gastos = ttk.Treeview(page, columns=cols, show='headings', height=10)
        for col in cols: self.tree_gastos.heading(col, text=col)
        self.tree_gastos.column('ID', width=30);
        self.tree_gastos.column('Fecha/Hora', width=130);
        self.tree_gastos.column('Concepto', width=150)
        self.tree_gastos.column('Monto', width=80, anchor="e");
        self.tree_gastos.column('Metodo', width=90, anchor="center")
        self.tree_gastos.column('Facturado', width=70, anchor="center");
        self.tree_gastos.column('Factura', width=100)
        self.tree_gastos.pack(fill="both", expand=True)
        frame_botones_tabla = ttk.Frame(page);
        frame_botones_tabla.pack(fill="x", pady=10)
        btn_pdf_comprobante = ttk.Button(frame_botones_tabla, text="PDF Comprobante", bootstyle=PRIMARY,
                                         command=self.generar_pdf_comprobante);
        btn_pdf_comprobante.pack(side="left", expand=True, fill="x", padx=5)
        btn_ver_factura = ttk.Button(frame_botones_tabla, text="Ver Factura", bootstyle=INFO, command=self.ver_factura);
        btn_ver_factura.pack(side="left", expand=True, fill="x", padx=5)
        btn_editar_gasto = ttk.Button(frame_botones_tabla, text="Editar Gasto", bootstyle=SECONDARY,
                                      command=self.abrir_ventana_edicion_gasto);
        btn_editar_gasto.pack(side="left", expand=True, fill="x", padx=5)
        btn_borrar_gasto = ttk.Button(frame_botones_tabla, text="Borrar Gasto", bootstyle=DANGER,
                                      command=self.eliminar_gasto);
        btn_borrar_gasto.pack(side="left", expand=True, fill="x", padx=5)

    def crear_pagina_registrar_gasto(self, page):
        frame_form = ttk.Frame(page, width=400);
        frame_form.pack(padx=20, pady=20)
        ttk.Label(frame_form, text="Registrar Gasto a un Viático", font=("Segoe UI", 14, "bold")).pack(pady=10)
        ttk.Label(frame_form, text="Asignar Gasto a:").pack(anchor="w")
        self.combo_viatico_asignar = ttk.Combobox(frame_form, state="readonly", width=37);
        self.combo_viatico_asignar.pack(fill='x', pady=5)
        ttk.Label(frame_form, text="Concepto:").pack(anchor="w");
        self.entry_gasto_concepto = ttk.Entry(frame_form, width=40);
        self.entry_gasto_concepto.pack(pady=5, fill='x')
        ttk.Label(frame_form, text="Monto ($) (ej: 2,500.00):").pack(anchor="w");
        self.entry_gasto_monto = ttk.Entry(frame_form, width=40);
        self.entry_gasto_monto.pack(pady=5, fill='x')
        ttk.Label(frame_form, text="Método de Pago:").pack(anchor="w");
        self.combo_gasto_metodo = ttk.Combobox(frame_form, values=["EFECTIVO", "PAGO EN LINEA"], width=37,
                                               state="readonly");
        self.combo_gasto_metodo.pack(pady=5, fill='x');
        self.combo_gasto_metodo.current(0)
        ttk.Label(frame_form, text="¿Facturado?:").pack(anchor="w");
        self.combo_gasto_facturado = ttk.Combobox(frame_form, values=["NO", "SI"], width=37, state="readonly");
        self.combo_gasto_facturado.pack(pady=5, fill='x');
        self.combo_gasto_facturado.current(0)
        btn_subir_factura = ttk.Button(frame_form, text="Subir Factura (Opcional)", bootstyle=SECONDARY,
                                       command=self.seleccionar_factura);
        btn_subir_factura.pack(pady=5, fill="x")
        self.label_factura_seleccionada = ttk.Label(frame_form, text="Factura: Ninguna", wraplength=300);
        self.label_factura_seleccionada.pack(pady=5)
        btn_registrar_gasto = ttk.Button(frame_form, text="Registrar Gasto", bootstyle=SUCCESS,
                                         command=self.registrar_gasto);
        btn_registrar_gasto.pack(pady=20, fill="x")

    def crear_pagina_fondos(self, page):
        ttk.Label(page, text="Gestión de Fondos", font=("Segoe UI", 16, "bold")).pack(pady=10)
        frame_saldos = ttk.Frame(page, padding=10, bootstyle=LIGHT, borderwidth=1, relief="solid");
        frame_saldos.pack(fill='x', pady=10)
        ttk.Label(frame_saldos, text="Saldo en Banco:", bootstyle=(PRIMARY, "TLabel"),
                  font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky='w', padx=10)
        self.label_saldo_banco_fondos = ttk.Label(frame_saldos, text="$0.00", font=("Segoe UI", 16, "bold"),
                                                  bootstyle=PRIMARY);
        self.label_saldo_banco_fondos.grid(row=0, column=1, sticky='w', padx=10)
        ttk.Label(frame_saldos, text="Saldo en Efectivo:", bootstyle=(PRIMARY, "TLabel"),
                  font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky='w', padx=10)
        self.label_saldo_efectivo_fondos = ttk.Label(frame_saldos, text="$0.00", font=("Segoe UI", 16, "bold"),
                                                     bootstyle=PRIMARY);
        self.label_saldo_efectivo_fondos.grid(row=1, column=1, sticky='w', padx=10)
        frame_container = ttk.Frame(page);
        frame_container.pack(fill='both', expand=True, pady=10)
        frame_container.columnconfigure(0, weight=1);
        frame_container.columnconfigure(1, weight=1)
        frame_ingreso = ttk.Labelframe(frame_container, text="Registrar Ingreso a Caja", padding=10);
        frame_ingreso.grid(row=0, column=0, sticky='nsew', padx=(0, 5))
        ttk.Label(frame_ingreso, text="Concepto:").grid(row=0, column=0, padx=5, pady=5, sticky='w');
        self.entry_admin_ingreso_concepto = ttk.Entry(frame_ingreso);
        self.entry_admin_ingreso_concepto.grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        ttk.Label(frame_ingreso, text="Monto:").grid(row=1, column=0, padx=5, pady=5, sticky='w');
        self.entry_admin_ingreso_monto = ttk.Entry(frame_ingreso);
        self.entry_admin_ingreso_monto.grid(row=1, column=1, padx=5, pady=5, sticky='ew')
        ttk.Label(frame_ingreso, text="Fuente:").grid(row=2, column=0, padx=5, pady=5, sticky='w');
        self.combo_admin_ingreso_fuente = ttk.Combobox(frame_ingreso, values=["Banco", "Efectivo"], state="readonly");
        self.combo_admin_ingreso_fuente.grid(row=2, column=1, padx=5, pady=5, sticky='ew');
        self.combo_admin_ingreso_fuente.current(0)
        btn_admin_ingreso = ttk.Button(frame_ingreso, text="Registrar Ingreso", bootstyle=SUCCESS,
                                       command=self.registrar_ingreso_admin);
        btn_admin_ingreso.grid(row=3, column=0, columnspan=2, pady=10, sticky='ew')
        frame_ingreso.columnconfigure(1, weight=1)
        frame_contador = ttk.Labelframe(frame_container, text="Contador de Efectivo (Arqueo)", padding=10);
        frame_contador.grid(row=0, column=1, sticky='nsew', padx=(5, 0))
        self.denominaciones = [1000, 500, 200, 100, 50, 20, 10, 5, 2, 1, 0.5];
        self.denom_entries = {}
        frame_col1 = ttk.Frame(frame_contador);
        frame_col1.pack(side='left', fill='x', expand=True, padx=5)
        frame_col2 = ttk.Frame(frame_contador);
        frame_col2.pack(side='left', fill='x', expand=True, padx=5)
        cols = [frame_col1, frame_col2]
        for i, denom in enumerate(self.denominaciones):
            col_frame = cols[i % 2];
            f_denom = ttk.Frame(col_frame);
            f_denom.pack(fill='x', pady=2)
            lbl = ttk.Label(f_denom, text=f"$ {denom} x", width=8, anchor='e');
            lbl.pack(side='left', padx=(0, 5))
            entry = ttk.Entry(f_denom, width=10);
            entry.pack(side='left', fill='x', expand=True)
            entry.bind("<KeyRelease>", self.calcular_conteo);
            self.denom_entries[denom] = entry
        self.label_total_conteo = ttk.Label(frame_contador, text="Total Contado: $0.00", font=("Segoe UI", 14, "bold"),
                                            bootstyle=INFO);
        self.label_total_conteo.pack(pady=10, side='bottom', fill='x')

    def crear_pagina_galeria(self, page):
        ttk.Label(page, text="Galería de Comprobantes", font=("Segoe UI", 16, "bold")).pack(pady=10)
        frame_selector = ttk.Frame(page);
        frame_selector.pack(fill='x', pady=5)
        ttk.Label(frame_selector, text="Seleccionar Viático:").pack(side='left', padx=5)
        self.combo_galeria_viatico = ttk.Combobox(frame_selector, state="readonly", width=50);
        self.combo_galeria_viatico.pack(side='left', fill='x', expand=True, padx=5)
        self.combo_galeria_viatico.bind("<<ComboboxSelected>>", self.cargar_galeria)
        ttk.Separator(page, orient='horizontal').pack(fill='x', pady=10)
        canvas_frame = ttk.Frame(page);
        canvas_frame.pack(fill="both", expand=True)
        self.canvas_galeria = tk.Canvas(canvas_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas_galeria.yview)
        self.frame_galeria_thumbnails = ttk.Frame(self.canvas_galeria)
        self.frame_galeria_thumbnails.bind("<Configure>", lambda e: self.canvas_galeria.configure(
            scrollregion=self.canvas_galeria.bbox("all")))
        self.canvas_galeria.create_window((0, 0), window=self.frame_galeria_thumbnails, anchor="nw")
        self.canvas_galeria.configure(yscrollcommand=scrollbar.set)
        self.canvas_galeria.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def crear_pagina_analiticas(self, page):
        frame_selector = ttk.Frame(page);
        frame_selector.pack(fill='x', pady=5)
        ttk.Label(frame_selector, text="Ver Gráfica de:", font=("Arial", 11, "bold")).pack(side="left", padx=5)
        self.combo_grafica_tipo = ttk.Combobox(frame_selector, state="readonly",
                                               values=["Gasto Total por Viático", "Gasto Total por Persona",
                                                       "Gasto por Método de Pago", "Gasto Total por Mes"])
        self.combo_grafica_tipo.pack(side="left", fill="x", expand=True, padx=5);
        self.combo_grafica_tipo.current(0)
        self.combo_grafica_tipo.bind("<<ComboboxSelected>>", self.actualizar_graficas)
        btn_refrescar = ttk.Button(frame_selector, text="Refrescar", bootstyle=PRIMARY,
                                   command=self.actualizar_graficas);
        btn_refrescar.pack(side="left", padx=5)
        frame_graficas = ttk.Frame(page);
        frame_graficas.pack(fill="both", expand=True)
        self.figura_grafica = Figure(figsize=(5, 5), dpi=100)
        self.ax_grafica = self.figura_grafica.add_subplot(1, 1, 1)
        self.canvas_grafica = FigureCanvasTkAgg(self.figura_grafica, master=frame_graficas)
        self.canvas_grafica.draw();
        self.canvas_grafica.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)

    def crear_pagina_gestion(self, page):
        ttk.Label(page, text="Gestión de Datos Maestros", font=("Segoe UI", 16, "bold")).pack(pady=10)
        scrolled_frame = ScrolledFrame(page, autohide=True);
        scrolled_frame.pack(fill="both", expand=True, padx=5, pady=5)
        inner_frame = scrolled_frame.container
        frame_crear_viatico = ttk.Labelframe(inner_frame, text="Crear Nuevo Viático (Asignar Fondos)", padding=10)
        frame_crear_viatico.pack(fill='x', pady=10, expand=False)
        f_cv1 = ttk.Frame(frame_crear_viatico);
        f_cv1.pack(fill='x')
        ttk.Label(f_cv1, text="Nombre Viático:", width=15).pack(side='left', padx=5);
        self.entry_admin_viatico_nombre = ttk.Entry(f_cv1);
        self.entry_admin_viatico_nombre.pack(side='left', fill='x', expand=True, padx=5)
        ttk.Label(f_cv1, text="Persona Asignada:", width=15).pack(side='left', padx=5);
        self.entry_admin_viatico_persona = ttk.Entry(f_cv1);
        self.entry_admin_viatico_persona.pack(side='left', fill='x', expand=True, padx=5)
        f_cv2 = ttk.Frame(frame_crear_viatico);
        f_cv2.pack(fill='x', pady=5)
        ttk.Label(f_cv2, text="Presupuesto ($):", width=15).pack(side='left', padx=5);
        self.entry_admin_viatico_presupuesto = ttk.Entry(f_cv2);
        self.entry_admin_viatico_presupuesto.pack(side='left', fill='x', expand=True, padx=5)
        ttk.Label(f_cv2, text="Fuente Fondos:", width=15).pack(side='left', padx=5);
        self.combo_admin_viatico_fuente = ttk.Combobox(f_cv2, values=["Banco", "Efectivo"], state="readonly");
        self.combo_admin_viatico_fuente.pack(side='left', fill='x', expand=True, padx=5);
        self.combo_admin_viatico_fuente.current(0)
        f_cv3 = ttk.Frame(frame_crear_viatico);
        f_cv3.pack(fill='x', pady=5)
        ttk.Label(f_cv3, text="Fecha Salida:", width=15).pack(side='left', padx=5);
        self.cal_admin_viatico_salida = DateEntry(f_cv3, dateformat='%Y-%m-%d', bootstyle=PRIMARY);
        self.cal_admin_viatico_salida.pack(side='left', fill='x', expand=True, padx=5)
        ttk.Label(f_cv3, text="Fecha Regreso:", width=15).pack(side='left', padx=5);
        self.cal_admin_viatico_regreso = DateEntry(f_cv3, dateformat='%Y-%m-%d', bootstyle=PRIMARY);
        self.cal_admin_viatico_regreso.pack(side='left', fill='x', expand=True, padx=5)
        btn_admin_crear_viatico = ttk.Button(frame_crear_viatico, text="Crear Viático", bootstyle=SUCCESS,
                                             command=self.crear_viatico);
        btn_admin_crear_viatico.pack(pady=10, fill='x')
        frame_ingresos = ttk.Labelframe(inner_frame, text="Gestión de Ingresos de Caja", padding=10)
        frame_ingresos.pack(fill='x', pady=10, expand=False)
        cols_ingresos = ('ID', 'Fecha', 'Concepto', 'Monto', 'Fuente');
        self.tree_admin_ingresos = ttk.Treeview(frame_ingresos, columns=cols_ingresos, show='headings', height=6)
        for col in cols_ingresos: self.tree_admin_ingresos.heading(col, text=col)
        self.tree_admin_ingresos.column('ID', width=30);
        self.tree_admin_ingresos.column('Fecha', width=80);
        self.tree_admin_ingresos.column('Concepto', width=120)
        self.tree_admin_ingresos.column('Monto', width=70, anchor='e');
        self.tree_admin_ingresos.column('Fuente', width=60, anchor='center')
        self.tree_admin_ingresos.pack(fill='both', expand=True, side='left')
        f_botones_ingresos = ttk.Frame(frame_ingresos);
        f_botones_ingresos.pack(fill='y', side='left', padx=5)
        btn_edit_ingreso = ttk.Button(f_botones_ingresos, text="Editar", bootstyle=SECONDARY,
                                      command=self.abrir_ventana_edicion_ingreso);
        btn_edit_ingreso.pack(pady=2, fill='x')
        btn_del_ingreso = ttk.Button(f_botones_ingresos, text="Borrar", bootstyle=DANGER,
                                     command=self.eliminar_ingreso_admin);
        btn_del_ingreso.pack(pady=2, fill='x')
        frame_viaticos = ttk.Labelframe(inner_frame, text="Gestión de Viáticos Creados", padding=10)
        frame_viaticos.pack(fill='x', pady=10, expand=False)
        cols_viaticos = ('ID', 'Nombre', 'Persona', 'Presupuesto', 'Fuente', 'Estado');
        self.tree_admin_viaticos = ttk.Treeview(frame_viaticos, columns=cols_viaticos, show='headings', height=8)
        for col in cols_viaticos: self.tree_admin_viaticos.heading(col, text=col)
        self.tree_admin_viaticos.column('ID', width=30);
        self.tree_admin_viaticos.column('Nombre', width=100);
        self.tree_admin_viaticos.column('Persona', width=70)
        self.tree_admin_viaticos.column('Presupuesto', width=70, anchor='e');
        self.tree_admin_viaticos.column('Fuente', width=60, anchor='center');
        self.tree_admin_viaticos.column('Estado', width=50, anchor='center')
        self.tree_admin_viaticos.tag_configure('closed', foreground='#888888')
        self.tree_admin_viaticos.pack(fill='both', expand=True, side='left')
        f_botones_viaticos = ttk.Frame(frame_viaticos);
        f_botones_viaticos.pack(fill='y', side='left', padx=5)
        btn_edit_viatico = ttk.Button(f_botones_viaticos, text="Editar", bootstyle=SECONDARY,
                                      command=self.abrir_ventana_edicion_viatico);
        btn_edit_viatico.pack(pady=2, fill='x')
        btn_reembolso_viatico = ttk.Button(f_botones_viaticos, text="Cerrar", bootstyle=SUCCESS,
                                           command=self.abrir_ventana_reembolso);
        btn_reembolso_viatico.pack(pady=2, fill='x')
        btn_del_viatico = ttk.Button(f_botones_viaticos, text="Borrar", bootstyle=DANGER,
                                     command=self.eliminar_viatico_admin);
        btn_del_viatico.pack(pady=2, fill='x')
        ttk.Frame(inner_frame, height=20).pack()

    def crear_pagina_reportes_admin(self, page):
        ttk.Label(page, text="Reportes de Administrador", font=("Segoe UI", 16, "bold")).pack(pady=10)
        frame_reportes = ttk.Labelframe(page, text="Reportes Maestros", padding=20)
        frame_reportes.pack(fill='x', pady=10, padx=20)
        btn_export_admin = ttk.Button(frame_reportes, text="Exportar TODO a Excel", bootstyle=(SUCCESS, OUTLINE),
                                      command=self.exportar_excel_admin);
        btn_export_admin.pack(pady=10, fill='x', ipady=5)
        btn_pdf_admin = ttk.Button(frame_reportes, text="Generar Reporte PDF Admin (Privado)",
                                   bootstyle=(DANGER, OUTLINE), command=self.generar_pdf_admin)
        btn_pdf_admin.pack(pady=10, fill='x', ipady=5)

    def crear_pagina_configuracion(self, page):
        frame_config = ttk.Frame(page, width=400);
        frame_config.pack(padx=20, pady=20)
        ttk.Label(frame_config, text="Configuración de la Aplicación", font=("Segoe UI", 14, "bold")).pack(pady=10)
        ttk.Separator(frame_config, orient='horizontal').pack(fill='x', pady=10)
        ttk.Label(frame_config, text="Nombre del Encargado (para firmas PDF):").pack(anchor='w')
        self.entry_admin_name = ttk.Entry(frame_config, width=40);
        self.entry_admin_name.pack(fill='x', pady=5)
        btn_save_config = ttk.Button(frame_config, text="Guardar Nombre", bootstyle=PRIMARY, command=self.save_config);
        btn_save_config.pack(fill='x', pady=5)
        ttk.Separator(frame_config, orient='horizontal').pack(fill='x', pady=10)
        ttk.Label(frame_config, text="Apariencia de la Aplicación:").pack(anchor='w', pady=5)
        btn_toggle_theme = ttk.Button(frame_config, text="Cambiar Tema (Claro/Oscuro)", bootstyle=INFO,
                                      command=self.toggle_theme);
        btn_toggle_theme.pack(fill='x', pady=5)

    # --- MÉTODOS DE CONTROL (CONTROLADORES) ---

    def actualizar_toda_la_app(self, id_viatico_a_seleccionar=None):
        """Actualiza todos los componentes de la UI, intentando mantener la selección del viático si se provee."""
        print("Actualizando toda la app...")
        self.actualizar_saldos_y_dashboard()
        if self.user_level == 'admin':
            self.cargar_tablas_admin()

        self.cargar_viaticos_dropdowns(id_a_seleccionar=id_viatico_a_seleccionar)

        self.actualizar_graficas()

    def registrar_ingreso_admin(self, concepto_reembolso=None, monto_reembolso=None, fuente_reembolso=None):
        try:
            if monto_reembolso is not None:
                concepto, monto, fuente = concepto_reembolso, monto_reembolso, fuente_reembolso
            else:
                concepto = self.entry_admin_ingreso_concepto.get()
                monto_str = self.entry_admin_ingreso_monto.get().replace(",", "")
                fuente = self.combo_admin_ingreso_fuente.get()
                if not concepto or not monto_str:
                    messagebox.showwarning("Campos Vacíos", "Debe ingresar un Concepto y un Monto.");
                    return
                monto = round(float(monto_str), 2)
            if monto < 0: raise ValueError

            fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            self.db.registrar_ingreso(fecha, concepto, monto, fuente)

            if monto_reembolso is None:
                self.entry_admin_ingreso_concepto.delete(0, 'end');
                self.entry_admin_ingreso_monto.delete(0, 'end')
                messagebox.showinfo("Éxito", "Ingreso a Caja Principal registrado.")

            id_viatico_actual = self.mapa_viaticos_visualizar.get(self.combo_viatico_visualizar.get())
            self.actualizar_toda_la_app(id_viatico_a_seleccionar=id_viatico_actual)

        except ValueError:
            messagebox.showerror("Monto Inválido", "El monto debe ser un número positivo.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo registrar el ingreso: {e}")

    def actualizar_saldos_y_dashboard(self):
        try:
            data = self.db.get_dashboard_data()

            self.label_saldo_banco.config(text=format_currency(data["saldo_neto_banco"]))
            self.label_saldo_efectivo.config(text=format_currency(data["saldo_neto_efectivo"]))
            self.label_saldo_asignado.config(text=format_currency(data["total_asignado_abierto"]))
            self.label_viaticos_activos.config(text=f"{data['count_viaticos_abiertos']}")

            if self.user_level == 'admin' and hasattr(self, 'label_saldo_banco_fondos'):
                self.label_saldo_banco_fondos.config(text=format_currency(data["saldo_neto_banco"]))
                self.label_saldo_efectivo_fondos.config(text=format_currency(data["saldo_neto_efectivo"]))

            for i in self.tree_agenda.get_children(): self.tree_agenda.delete(i)
            for row in data["rows_agenda"]:
                valores_formateados = (row[0], row[1], row[2], row[3], format_currency(row[4]))
                self.tree_agenda.insert('', 'end', values=valores_formateados)

            aplicar_colores_tabla(self.tree_agenda)

        except Exception as e:
            messagebox.showerror("Error de Dashboard", f"No se pudo actualizar el dashboard: {e}")

    def calcular_conteo(self, event=None):
        total = 0.0
        try:
            for denom, entry in self.denom_entries.items():
                cantidad_str = entry.get()
                if cantidad_str:
                    total += int(cantidad_str) * float(denom)
            self.label_total_conteo.config(text=f"Total Contado: {format_currency(total)}")
        except ValueError:
            self.label_total_conteo.config(text="Total Contado: ¡Error! Solo números.")
        except Exception as e:
            print(f"Error conteo: {e}")

    def cargar_galeria(self, event=None):
        for widget in self.frame_galeria_thumbnails.winfo_children():
            widget.destroy()
        texto_viatico_sel = self.combo_galeria_viatico.get()
        if not texto_viatico_sel: return
        id_viatico = self.mapa_viaticos_galeria.get(texto_viatico_sel)
        if not id_viatico: return

        try:
            with self.db.crear_conexion() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT ruta_factura, concepto, monto FROM gastos_viaticos WHERE id_viatico = ? AND ruta_factura != 'N/A'",
                    (id_viatico,))
                facturas = cursor.fetchall()

            if not facturas:
                ttk.Label(self.frame_galeria_thumbnails, text="No hay comprobantes de imagen para este viático.").pack(
                    pady=20)
                return

            self.galeria_imagenes = []
            for i, (ruta, concepto, monto) in enumerate(facturas):
                if not os.path.exists(ruta): continue
                try:
                    img = Image.open(ruta);
                    img.thumbnail((150, 150));
                    img_tk = ImageTk.PhotoImage(img)
                    self.galeria_imagenes.append(img_tk)
                    card = ttk.Frame(self.frame_galeria_thumbnails, bootstyle=LIGHT, borderwidth=1, relief="solid")
                    lbl_img = ttk.Label(card, image=img_tk, cursor="hand2")
                    lbl_img.pack(pady=5, padx=5)
                    lbl_img.bind("<Button-1>", lambda e, r=ruta: webbrowser.open(f'file://{os.path.realpath(r)}'))
                    lbl_desc = ttk.Label(card, text=f"{concepto}\n{format_currency(monto)}", wraplength=140,
                                         justify="center")
                    lbl_desc.pack(pady=5, padx=5)
                    card.grid(row=i // 4, column=i % 4, padx=10, pady=10)
                except Exception as e:
                    print(f"Error al cargar imagen de galería: {e}")
        except Exception as e:
            messagebox.showwarning("Error de Galería", f"No se pudo cargar la galería: {e}")

    def cargar_tablas_admin(self):
        try:
            data = self.db.get_admin_tablas_data()
            rows_ingresos = data["ingresos"]
            rows_viaticos = data["viaticos"]

            for i in self.tree_admin_ingresos.get_children(): self.tree_admin_ingresos.delete(i)
            for row in rows_ingresos:
                fecha_corta = row[1].split(" ")[0]
                valores_formateados = (row[0], fecha_corta, row[2], format_currency(row[3]), row[4])
                self.tree_admin_ingresos.insert('', 'end', values=valores_formateados)
            aplicar_colores_tabla(self.tree_admin_ingresos)

            for i in self.tree_admin_viaticos.get_children(): self.tree_admin_viaticos.delete(i)
            for row in rows_viaticos:
                state_tag = 'closed' if row[5] == 'CERRADO' else ''
                valores_formateados = (row[0], row[1], row[2], format_currency(row[3]), row[4], row[5])
                self.tree_admin_viaticos.insert('', 'end', values=valores_formateados, tags=(state_tag,))
            aplicar_colores_tabla(self.tree_admin_viaticos)

        except Exception as e:
            messagebox.showwarning("Error de Carga (Admin)", f"No se pudieron cargar las tablas de gestión: {e}")

    def eliminar_ingreso_admin(self):
        try:
            selected_item = self.tree_admin_ingresos.focus()
            if not selected_item: return
            item_data = self.tree_admin_ingresos.item(selected_item)
            ingreso_id = item_data['values'][0]
            if messagebox.askyesno("Confirmar Borrado", f"¿Eliminar el ingreso ID {ingreso_id}?"):
                self.db.delete_ingreso(ingreso_id)

                id_viatico_actual = self.mapa_viaticos_visualizar.get(self.combo_viatico_visualizar.get())
                self.actualizar_toda_la_app(id_viatico_a_seleccionar=id_viatico_actual)

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar el ingreso: {e}")

    def eliminar_viatico_admin(self):
        try:
            selected_item = self.tree_admin_viaticos.focus()
            if not selected_item: return
            item_data = self.tree_admin_viaticos.item(selected_item)
            viatico_id, viatico_nombre = item_data['values'][0], item_data['values'][1]
            if messagebox.askyesno("Confirmación Extrema",
                                   f"¿Eliminar el viático '{viatico_nombre}'?\n\n¡TODOS LOS GASTOS ASOCIADOS SE BORRARÁN!"):
                self.db.delete_viatico(viatico_id)
                self.actualizar_toda_la_app()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar el viático: {e}")

    def crear_viatico(self):
        nombre = self.entry_admin_viatico_nombre.get();
        persona = self.entry_admin_viatico_persona.get()
        presupuesto_str = self.entry_admin_viatico_presupuesto.get().replace(",", "");
        fuente_presupuesto = self.combo_admin_viatico_fuente.get()
        fecha_salida = self.cal_admin_viatico_salida.entry.get();
        fecha_regreso = self.cal_admin_viatico_regreso.entry.get()
        if not all([nombre, persona, presupuesto_str, fecha_salida, fecha_regreso]):
            messagebox.showwarning("Campos Vacíos", "Complete todos los campos.");
            return
        try:
            presupuesto = round(float(presupuesto_str), 2)
            fecha_creacion = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            self.db.crear_viatico(fecha_creacion, nombre, persona, presupuesto, fecha_salida, fecha_regreso,
                                  fuente_presupuesto)

            self.entry_admin_viatico_nombre.delete(0, 'end');
            self.entry_admin_viatico_persona.delete(0, 'end');
            self.entry_admin_viatico_presupuesto.delete(0, 'end')

            id_viatico_actual = self.mapa_viaticos_visualizar.get(self.combo_viatico_visualizar.get())
            self.actualizar_toda_la_app(id_viatico_a_seleccionar=id_viatico_actual)

            messagebox.showinfo("Éxito", f"Viático '{nombre}' creado.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Ya existe un viático con ese nombre.")
        except ValueError:
            messagebox.showerror("Monto Inválido", "El presupuesto debe ser un número (ej: 3000 o 3,000).")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo crear el viático: {e}")

    def abrir_agenda_viaticos_popup(self):
        agenda_window = Toplevel(self);
        agenda_window.title("Agenda de Viajes (Todos)")
        agenda_window.transient(self)
        agenda_window.grab_set()

        frame = ttk.Frame(agenda_window, padding="10");
        frame.pack(fill="both", expand=True)
        cols = ('Salida', 'Regreso', 'Nombre', 'Persona', 'Presupuesto', 'Estado')
        tree_agenda_popup = ttk.Treeview(frame, columns=cols, show='headings', height=15)
        for col in cols: tree_agenda_popup.heading(col, text=col)
        tree_agenda_popup.column('Salida', width=90);
        tree_agenda_popup.column('Regreso', width=90);
        tree_agenda_popup.column('Nombre', width=150)
        tree_agenda_popup.column('Persona', width=100);
        tree_agenda_popup.column('Presupuesto', width=90, anchor='e');
        tree_agenda_popup.column('Estado', width=70, anchor='center')
        tree_agenda_popup.pack(fill="both", expand=True)
        try:
            # (Falta implementar esta consulta en la DB)
            pass
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar la agenda: {e}", parent=agenda_window)

    def abrir_ventana_reembolso(self):
        try:
            selected_item = self.tree_admin_viaticos.focus()
            if not selected_item:
                messagebox.showwarning("Sin Selección", "Seleccione un viático de la tabla para cerrar/reembolsar.");
                return
            item_data = self.tree_admin_viaticos.item(selected_item)
            viatico_id, viatico_nombre, viatico_estado = item_data['values'][0], item_data['values'][1], \
                item_data['values'][5]
            if viatico_estado == 'CERRADO':
                messagebox.showinfo("Viático Cerrado", "Este viático ya ha sido cerrado.");
                return

            result = self.db.get_reembolso_data(viatico_id)
            if not result:
                messagebox.showerror("Error", "No se encontró el viático en la DB.");
                return

            presupuesto, fuente, gastado = result["presupuesto"], result["fuente"], result["gastado"]
            sobrante_esperado = presupuesto - gastado

            self.ventana_reembolso = Toplevel(self);
            self.ventana_reembolso.title(f"Cerrar Viático: {viatico_nombre}")
            self.ventana_reembolso.transient(self)
            self.ventana_reembolso.grab_set()

            frame = ttk.Frame(self.ventana_reembolso, padding=20)
            frame.pack()

            ttk.Label(frame, text=f"Presupuesto: {format_currency(presupuesto)}").pack(pady=2)
            ttk.Label(frame, text=f"Gastado: {format_currency(gastado)}").pack(pady=2)
            ttk.Label(frame, text=f"Sobrante Esperado: {format_currency(sobrante_esperado)}",
                      font=("-weight", "bold")).pack(pady=5)

            ttk.Label(frame, text="Monto a Reembolsar (Devolver a Caja):").pack(pady=5)
            entry_reembolso = ttk.Entry(frame)
            entry_reembolso.pack()
            entry_reembolso.insert(0, f"{sobrante_esperado:.2f}")

            ttk.Button(frame, text="Confirmar Cierre y Reembolso", bootstyle=SUCCESS,
                       command=lambda: self.procesar_reembolso(viatico_id, viatico_nombre, entry_reembolso,
                                                               fuente)).pack(pady=10)

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la ventana de reembolso: {e}")

    def procesar_reembolso(self, viatico_id, viatico_nombre, entry_reembolso, fuente_reembolso):
        try:
            monto_str = entry_reembolso.get().replace(",", "");
            monto_reembolsado = round(float(monto_str), 2)
            if monto_reembolsado < 0:
                messagebox.showwarning("Monto Inválido", "El reembolso no puede ser negativo.",
                                       parent=self.ventana_reembolso);
                return

            concepto = f"Reembolso de viático: {viatico_nombre}"
            fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.db.procesar_reembolso(viatico_id, concepto, monto_reembolsado, fuente_reembolso, fecha)

            self.ventana_reembolso.destroy()
            self.actualizar_toda_la_app()
            messagebox.showinfo("Éxito",
                                f"El viático ha sido cerrado. Reembolso de {format_currency(monto_reembolsado)} registrado en '{fuente_reembolso}'.")
        except ValueError:
            messagebox.showerror("Monto Inválido", "El monto del reembolso debe ser un número.",
                                 parent=self.ventana_reembolso)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo procesar el reembolso: {e}", parent=self.ventana_reembolso)

    def abrir_ventana_edicion_ingreso(self):
        messagebox.showinfo("Próximamente", "La edición de ingresos aún no está implementada.")

    def guardar_edicion_ingreso(self, ingreso_id, entry_concepto, entry_monto, combo_fuente):
        pass

    def abrir_ventana_edicion_viatico(self):
        messagebox.showinfo("Próximamente", "La edición de viáticos aún no está implementada.")

    def guardar_edicion_viatico(self, viatico_id, entry_nombre, entry_persona, entry_presupuesto, cal_salida,
                                cal_regreso, combo_fuente):
        pass

    def cargar_viaticos_dropdowns(self, event=None, id_a_seleccionar=None):
        try:
            mostrar_cerrados = self.check_mostrar_cerrados_var.get()
            data = self.db.get_viaticos_dropdown_data(mostrar_cerrados)

            self.mapa_viaticos_visualizar = {nombre: id_ for id_, nombre in data["visualizar"]}
            self.mapa_viaticos_abiertos = {nombre: id_ for id_, nombre in data["abiertos_solo"]}
            self.mapa_viaticos_galeria = {nombre: id_ for id_, nombre in data["todos"]}

            nombres_visualizar = list(self.mapa_viaticos_visualizar.keys())
            nombres_abiertos = list(self.mapa_viaticos_abiertos.keys())
            nombres_galeria = list(self.mapa_viaticos_galeria.keys())

            self.combo_viatico_visualizar["values"] = nombres_visualizar
            self.combo_viatico_asignar["values"] = nombres_abiertos
            self.combo_galeria_viatico["values"] = nombres_galeria

            nombre_a_seleccionar = None
            if id_a_seleccionar:
                for nombre, id_ in self.mapa_viaticos_visualizar.items():
                    if id_ == id_a_seleccionar:
                        nombre_a_seleccionar = nombre
                        break

            if nombre_a_seleccionar:
                self.combo_viatico_visualizar.set(nombre_a_seleccionar)
            elif nombres_visualizar:
                self.combo_viatico_visualizar.set(nombres_visualizar[0])
            else:
                self.combo_viatico_visualizar.set("")

            if nombres_abiertos:
                self.combo_viatico_asignar.set(nombres_abiertos[0])
            else:
                self.combo_viatico_asignar.set("")

            if nombres_galeria:
                self.combo_galeria_viatico.set(nombres_galeria[0])
            else:
                self.combo_galeria_viatico.set("")

            self.actualizar_vista_gastos()

        except Exception as e:
            messagebox.showwarning("Error de Carga (Listas)", f"No se pudieron cargar las listas de viáticos: {e}")

    def registrar_gasto(self):
        texto_viatico_sel = self.combo_viatico_asignar.get();
        if not texto_viatico_sel:
            messagebox.showwarning("Sin Viático", "Seleccione un viático para asignar el gasto.");
            return
        id_viatico = self.mapa_viaticos_abiertos.get(texto_viatico_sel)
        if not id_viatico:
            messagebox.showwarning("Error de Viático", "El viático seleccionado no es válido o está cerrado.");
            return

        concepto = self.entry_gasto_concepto.get();
        monto_str = self.entry_gasto_monto.get().replace(",", "")
        metodo_pago = self.combo_gasto_metodo.get();
        facturado = self.combo_gasto_facturado.get()
        if not concepto or not monto_str: return
        try:
            monto = round(float(monto_str), 2)
        except ValueError:
            messagebox.showerror("Monto Inválido", "El monto debe ser un número.");
            return

        fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ruta_factura_db = "N/A"

        if self.ruta_factura_seleccionada:
            try:
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                concepto_limpio = "".join(c for c in concepto if c.isalnum() or c in (' ', '.', '_')).rstrip().replace(
                    " ", "_")[:20]
                extension = os.path.splitext(os.path.basename(self.ruta_factura_seleccionada))[1]
                nuevo_nombre = f"{timestamp}_{concepto_limpio}{extension}"
                ruta_destino_db = os.path.join(self.facturas_folder, nuevo_nombre)
                shutil.copy(self.ruta_factura_seleccionada, ruta_destino_db);
                ruta_factura_db = ruta_destino_db
            except Exception as e:
                messagebox.showwarning("Error de Factura", f"No se pudo copiar el archivo de factura: {e}")
                ruta_factura_db = "N/A"

        try:
            self.db.registrar_gasto(id_viatico, fecha, concepto, monto, metodo_pago, facturado, ruta_factura_db)
            self.entry_gasto_concepto.delete(0, 'end');
            self.entry_gasto_monto.delete(0, 'end')
            self.ruta_factura_seleccionada = None;
            self.label_factura_seleccionada.config(text="Factura: Ninguna")

            id_viatico_actual = self.mapa_viaticos_visualizar.get(self.combo_viatico_visualizar.get())
            self.actualizar_toda_la_app(id_viatico_a_seleccionar=id_viatico_actual)

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo registrar el gasto: {e}")

    def actualizar_vista_gastos(self, event=None):
        texto_viatico_sel = self.combo_viatico_visualizar.get()
        for i in self.tree_gastos.get_children(): self.tree_gastos.delete(i)

        if not texto_viatico_sel:
            self.label_resumen_viatico.config(text="Seleccione un viático para ver su resumen.");
            return

        id_viatico = self.mapa_viaticos_visualizar.get(texto_viatico_sel)
        if not id_viatico:
            self.label_resumen_viatico.config(text="Por favor, re-seleccione un viático de la lista.");
            return

        try:
            concepto_filtro = self.filtro_concepto.get()
            fecha_inicio = self.filtro_fecha_inicio.entry.get()
            fecha_fin = self.filtro_fecha_fin.entry.get()

            info_viatico, rows_gastos = self.db.get_gastos_data(id_viatico, concepto_filtro, fecha_inicio, fecha_fin)

            if not info_viatico: return
            nombre, persona, presupuesto, estado = info_viatico

            total_gastado = 0.0
            for row in rows_gastos:
                ruta_corta = "N/A"
                if row[6] and row[6] != "N/A":
                    ruta_corta = os.path.basename(row[6])
                valores_formateados = (row[0], row[1], row[2], format_currency(row[3]), row[4], row[5], ruta_corta)
                self.tree_gastos.insert('', 'end', values=valores_formateados)
                total_gastado += row[3]

            aplicar_colores_tabla(self.tree_gastos)

            saldo_viatico = presupuesto - total_gastado
            resumen_texto = f"Viático: {nombre} ({persona}) | Estado: {estado}\n"
            resumen_texto += f"Presupuesto: {format_currency(presupuesto)} | Gastado: {format_currency(total_gastado)} | Restante: {format_currency(saldo_viatico)}"
            self.label_resumen_viatico.config(text=resumen_texto)

        except Exception as e:
            messagebox.showwarning("Error (Gastos)", f"No se pudo actualizar la vista de gastos: {e}")

    def limpiar_filtros(self, event=None):
        self.filtro_concepto.delete(0, 'end')
        self.filtro_fecha_inicio.entry.delete(0, 'end')
        self.filtro_fecha_fin.entry.delete(0, 'end')
        self.actualizar_vista_gastos()

    def seleccionar_factura(self, ventana_padre=None):
        if ventana_padre:
            ruta = filedialog.askopenfilename(parent=ventana_padre, title="Seleccione una factura",
                                              filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
            if ruta:
                self.ruta_factura_edicion = ruta;
                self.label_factura_edicion.config(text=f"Nueva: ...{os.path.basename(ruta)}")
        else:
            ruta = filedialog.askopenfilename(title="Seleccione una factura",
                                              filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
            if ruta:
                self.ruta_factura_seleccionada = ruta;
                self.label_factura_seleccionada.config(text=f"Factura: ...{os.path.basename(ruta)}")

    def ver_factura(self):
        try:
            selected_item = self.tree_gastos.focus();
            if not selected_item: return
            item_data = self.tree_gastos.item(selected_item);
            gasto_id = item_data['values'][0]

            ruta_factura = self.db.get_factura_path(gasto_id)

            if not ruta_factura or ruta_factura[0] == "N/A":
                messagebox.showinfo("Sin Factura", "Este registro no tiene factura.");
                return
            ruta_completa = ruta_factura[0]
            if os.path.exists(ruta_completa):
                webbrowser.open(f'file://{os.path.realpath(ruta_completa)}')
            else:
                messagebox.showerror("Error", f"No se encontró el archivo:\n{ruta_completa}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la factura: {e}")

    def eliminar_gasto(self):
        try:
            selected_item = self.tree_gastos.focus();
            if not selected_item: return
            item_data = self.tree_gastos.item(selected_item)
            gasto_id = item_data['values'][0];

            if messagebox.askyesno("Confirmar Borrado", f"¿Eliminar el gasto ID {gasto_id}?"):
                ruta_factura_a_borrar = self.db.delete_gasto(gasto_id)

                if ruta_factura_a_borrar and ruta_factura_a_borrar != "N/A" and os.path.exists(ruta_factura_a_borrar):
                    try:
                        os.remove(ruta_factura_a_borrar)
                    except Exception as e:
                        messagebox.showwarning("Error de Archivo", f"No se pudo borrar el archivo de factura: {e}")

                id_viatico_actual = self.mapa_viaticos_visualizar.get(self.combo_viatico_visualizar.get())
                self.actualizar_toda_la_app(id_viatico_a_seleccionar=id_viatico_actual)

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar el gasto: {e}")

    def abrir_ventana_edicion_gasto(self):
        messagebox.showinfo("Próximamente", "La edición de gastos aún no está implementada.")

    def guardar_edicion_gasto(self, entry_concepto, entry_monto, combo_metodo, combo_facturado):
        pass

    def actualizar_graficas(self, event=None):
        tipo_grafica = self.combo_grafica_tipo.get()
        if not tipo_grafica or not self.ax_grafica: return
        self.ax_grafica.clear()

        bg_color = self.style.colors.get('bg');
        fg_color = self.style.colors.get('fg')
        self.figura_grafica.patch.set_facecolor(bg_color);
        self.ax_grafica.set_facecolor(bg_color)
        self.ax_grafica.tick_params(colors=fg_color);
        self.ax_grafica.spines['bottom'].set_color(fg_color)
        self.ax_grafica.spines['top'].set_color(fg_color);
        self.ax_grafica.spines['left'].set_color(fg_color);
        self.ax_grafica.spines['right'].set_color(fg_color)
        self.ax_grafica.yaxis.label.set_color(fg_color);
        self.ax_grafica.xaxis.label.set_color(fg_color);
        self.ax_grafica.title.set_color(fg_color)

        try:
            df = self.db.get_grafica_data(tipo_grafica)

            if not df.empty and df['monto'].sum() > 0:
                if tipo_grafica == "Gasto Total por Viático":
                    data = df.groupby('nombre_viatico')['monto'].sum()
                    wedges, texts, autotexts = self.ax_grafica.pie(data, autopct='%1.1f%%', startangle=90,
                                                                   textprops={'color': fg_color})
                    self.ax_grafica.legend(wedges, data.index, title="Viáticos", loc="center left",
                                           bbox_to_anchor=(1, 0, 0.5, 1), labelcolor=fg_color)
                    self.ax_grafica.set_title("Gasto Total por Viático");
                    [autotext.set_color('white') for autotext in autotexts]

                elif tipo_grafica == "Gasto Total por Persona":
                    data = df.groupby('persona_asignada')['monto'].sum()
                    wedges, texts, autotexts = self.ax_grafica.pie(data, autopct='%1.1f%%', startangle=90,
                                                                   textprops={'color': fg_color})
                    self.ax_grafica.legend(wedges, data.index, title="Personas", loc="center left",
                                           bbox_to_anchor=(1, 0, 0.5, 1), labelcolor=fg_color)
                    self.ax_grafica.set_title("Gasto Total por Persona");
                    [autotext.set_color('white') for autotext in autotexts]

                elif tipo_grafica == "Gasto por Método de Pago":
                    data = df.groupby('metodo_pago')['monto'].sum()
                    wedges, texts, autotexts = self.ax_grafica.pie(data, autopct='%1.1f%%', startangle=90,
                                                                   textprops={'color': fg_color})
                    self.ax_grafica.legend(wedges, data.index, title="Métodos", loc="center left",
                                           bbox_to_anchor=(1, 0, 0.5, 1), labelcolor=fg_color)
                    self.ax_grafica.set_title("Gasto por Método de Pago");
                    [autotext.set_color('white') for autotext in autotexts]

                elif tipo_grafica == "Gasto Total por Mes":
                    df['fecha'] = pd.to_datetime(df['fecha']);
                    data = df.set_index('fecha').resample('M')['monto'].sum()
                    data.index = data.index.strftime('%Y-%b');
                    data.plot(kind='bar', ax=self.ax_grafica, rot=45)
                    self.ax_grafica.set_title("Gastos Totales por Mes");
                    self.ax_grafica.set_ylabel("Total Gastado ($)")

            else:
                self.ax_grafica.text(0.5, 0.5, "Sin datos", ha='center', va='center', color=fg_color);
                self.ax_grafica.set_title(tipo_grafica)

            self.figura_grafica.tight_layout()
            self.canvas_grafica.draw()
        except Exception as e:
            messagebox.showerror("Error de Gráficas", f"No se pudieron cargar las analíticas.\n\nError: {e}")

    def exportar_excel_admin(self):
        filename = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")],
                                                title="Guardar Reporte Admin como...")
        if not filename: return

        try:
            df_ingresos, df_viaticos, df_gastos = self.db.get_excel_export_data()
            self.reports.exportar_excel_admin(filename, df_ingresos, df_viaticos, df_gastos)

        except Exception as e:
            messagebox.showerror("Error de Exportación", f"No se pudo obtener o guardar el archivo Excel.\nError: {e}")

    def generar_pdf_comprobante(self):
        texto_viatico_sel = self.combo_viatico_visualizar.get()
        if not texto_viatico_sel:
            messagebox.showwarning("Sin Selección", "Debe seleccionar un viático de la lista.");
            return
        id_viatico = self.mapa_viaticos_visualizar.get(texto_viatico_sel)
        if not id_viatico: return

        try:
            info_viatico, rows_gastos = self.db.get_comprobante_pdf_data(id_viatico)

            if not info_viatico:
                messagebox.showerror("Error", "No se encontró el viático en la base de datos.");
                return

            nombre_viatico = info_viatico[0]
            nombre_limpio = "".join(c for c in nombre_viatico if c.isalnum() or c in (' ', '.', '_')).rstrip()
            nombre_archivo = f"Comprobante_Viatico_{nombre_limpio.replace(' ', '_')}.pdf"

            self.reports.generar_pdf_comprobante(nombre_archivo, info_viatico, rows_gastos)

        except Exception as e:
            messagebox.showerror("Error al crear PDF", f"No se pudo generar el PDF: {e}")

    def generar_pdf_admin(self):
        try:
            rows_ingresos, rows_viaticos, saldos = self.db.get_admin_pdf_data()
            nombre_archivo = f"Reporte_Admin_{datetime.date.today()}.pdf";

            self.reports.generar_pdf_admin(nombre_archivo, rows_ingresos, rows_viaticos, saldos)

        except Exception as e:
            messagebox.showerror("Error al crear PDF", f"No se pudo generar el PDF de Admin: {e}")