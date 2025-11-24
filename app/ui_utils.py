# app/ui_utils.py

import locale
import os
import shutil
import tkinter as tk


def format_currency(amount):
    """Formatea un número como moneda."""
    if amount is None: amount = 0.0
    try:
        # Intenta usar la localización establecida en run.py
        return locale.currency(amount, grouping=True, symbol='$')
    except Exception:
        # Fallback si la localización falla
        return f"${amount:,.2f}"


def aplicar_colores_tabla(tree, rows=None):
    """Aplica colores de fila alternos a un Treeview."""
    if rows is None:
        rows = tree.get_children('')

    try:
        # Intenta obtener los colores del tema actual de ttkbootstrap
        style_name = tree.cget("style") or "Treeview"
        root_app = tree.winfo_toplevel()
        odd_bg = root_app.style.lookup(f'oddrow.{style_name}', 'background') or '#F0F0F0'
        even_bg = root_app.style.lookup(f'evenrow.{style_name}', 'background') or 'white'

        tree.tag_configure('oddrow', background=odd_bg)
        tree.tag_configure('evenrow', background=even_bg)
    except Exception:
        # Fallback simple si falla (ej. durante el inicio)
        tree.tag_configure('oddrow', background='#F0F0F0')
        tree.tag_configure('evenrow', background='white')

    for i, item_id in enumerate(rows):
        tag_to_apply = 'oddrow' if i % 2 == 0 else 'evenrow'
        current_tags = list(tree.item(item_id, 'tags'))

        # Limpiar tags de color anteriores
        if 'oddrow' in current_tags: current_tags.remove('oddrow')
        if 'evenrow' in current_tags: current_tags.remove('evenrow')

        current_tags.append(tag_to_apply)
        tree.item(item_id, tags=tuple(current_tags))


def setup_directorios_y_logo(persistent_storage_dir, facturas_folder, logo_fuente, logo_destino, logo_name):
    """Crea directorios necesarios y copia el logo si no existe. Devuelve la ruta final del logo."""
    try:
        os.makedirs(persistent_storage_dir, exist_ok=True)
        os.makedirs(facturas_folder, exist_ok=True)

        if os.path.exists(logo_fuente) and not os.path.exists(logo_destino):
            shutil.copy(logo_fuente, logo_destino)

        # Devuelve la ruta donde la app *siempre* debe buscar el logo
        if os.path.exists(logo_destino):
            return logo_destino
        elif os.path.exists(logo_fuente):
            # Fallback si la copia falló pero el original existe
            return logo_fuente
        else:
            # Si no existe en ningún lado, devuelve la ruta de destino
            return logo_destino

    except Exception as e:
        raise e