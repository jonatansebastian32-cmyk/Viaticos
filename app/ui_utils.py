# app/ui_utils.py

import locale
import os
import shutil
import tkinter as tk


def format_currency(amount):
    """Formatea un número como moneda."""
    if amount is None: amount = 0.0
    try:
        return locale.currency(amount, grouping=True, symbol='$')
    except Exception:
        return f"${amount:,.2f}"


def aplicar_colores_tabla(tree, rows=None):
    """Aplica colores de fila alternos a un Treeview."""
    if rows is None:
        rows = tree.get_children('')

    try:
        style_name = tree.cget("style") or "Treeview"
        root_app = tree.winfo_toplevel()
        odd_bg = root_app.style.lookup(f'oddrow.{style_name}', 'background') or '#F0F0F0'
        even_bg = root_app.style.lookup(f'evenrow.{style_name}', 'background') or 'white'

        tree.tag_configure('oddrow', background=odd_bg)
        tree.tag_configure('evenrow', background=even_bg)
    except Exception:
        pass

    for i, item_id in enumerate(rows):
        tag_to_apply = 'oddrow' if i % 2 == 0 else 'evenrow'
        current_tags = list(tree.item(item_id, 'tags'))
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

        return os.path.join(persistent_storage_dir, logo_name)

    except Exception as e:
        raise e