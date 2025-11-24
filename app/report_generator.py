# app/report_generator.py

from fpdf import FPDF
import pandas as pd
import os
import webbrowser
from tkinter import messagebox
# --- !! CORRECCIÓN DE IMPORTACIÓN !! ---
from app.ui_utils import format_currency


class ReportGenerator:
    """Maneja toda la generación de archivos PDF y Excel (FPDF, pandas/openpyxl)."""

    def __init__(self, admin_name, logo_path):
        self.admin_name = admin_name
        self.logo_path = logo_path

    def set_admin_name(self, name):
        self.admin_name = name

    def _agregar_firmas(self, pdf, persona_asignada=""):
        pdf.set_y(-40)
        pdf.set_font('Arial', '', 10)
        ancho_total = pdf.w - pdf.l_margin - pdf.r_margin
        ancho_firma = (ancho_total / 2) - 5
        y_linea = pdf.get_y()
        pdf.line(pdf.l_margin, y_linea, pdf.l_margin + ancho_firma, y_linea)
        pdf.line(pdf.l_margin + ancho_firma + 10, y_linea, pdf.l_margin + (2 * ancho_firma) + 10, y_linea)
        pdf.ln(2)
        pdf.cell(ancho_firma, 5, "Firma del Encargado", 0, 0, 'C')
        pdf.cell(10, 5, "", 0, 0, 'C')
        pdf.cell(ancho_firma, 5, "Firma de la Persona", 0, 1, 'C')
        pdf.cell(ancho_firma, 5, f"({self.admin_name})", 0, 0, 'C')
        pdf.cell(10, 5, "", 0, 0, 'C')
        pdf.cell(ancho_firma, 5, f"({persona_asignada})", 0, 1, 'C')

    def exportar_excel_admin(self, filename, df_ingresos, df_viaticos, df_gastos):
        try:
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                df_ingresos.to_excel(writer, sheet_name='Ingresos_Caja_Principal', index=False)
                df_viaticos.to_excel(writer, sheet_name='Viaticos_Creados', index=False)
                df_gastos.to_excel(writer, sheet_name='Gastos_Detallados', index=False)

            messagebox.showinfo("Éxito", f"Reporte de Admin guardado en:\n{filename}")
            webbrowser.open(os.path.dirname(filename))
        except Exception as e:
            messagebox.showerror("Error de Exportación", f"No se pudo guardar el archivo Excel.\nError: {e}")

    def generar_pdf_comprobante(self, nombre_archivo, info_viatico, rows_gastos):
        try:
            nombre, persona, presupuesto = info_viatico
            pdf = FPDF(orientation='P', unit='mm', format='A4')
            pdf.add_page()
            pdf.set_auto_page_break(True, margin=25)
            if os.path.exists(self.logo_path): pdf.image(self.logo_path, x=10, y=10, w=50); pdf.ln(20)

            total_gastado = sum(row[2] for row in rows_gastos)
            saldo_restante = presupuesto - total_gastado

            pdf.set_font('Arial', 'B', 16)
            pdf.cell(0, 10, f"Comprobante de Viático: {nombre}", 0, 1, 'C')
            pdf.set_font('Arial', '', 12)
            pdf.cell(0, 10, f"Persona Asignada: {persona}", 0, 1, 'C')
            pdf.ln(10)

            pdf.set_font('Arial', 'B', 12)
            pdf.cell(60, 8, 'Presupuesto Asignado:', 1, 0, 'R');
            pdf.cell(40, 8, format_currency(presupuesto), 1, 1, 'R')
            pdf.cell(60, 8, 'Total Gastado:', 1, 0, 'R');
            pdf.set_text_color(192, 0, 0);
            pdf.cell(40, 8, format_currency(total_gastado), 1, 1, 'R');
            pdf.set_text_color(0, 0, 0)
            pdf.cell(60, 8, 'Saldo Restante (Devolución):', 1, 0, 'R');
            pdf.set_font('Arial', 'B', 14);
            pdf.cell(40, 8, format_currency(saldo_restante), 1, 1, 'R');
            pdf.ln(10)

            pdf.set_font('Arial', 'B', 10);
            pdf.set_fill_color(230, 230, 230)
            pdf.cell(40, 8, 'Fecha/Hora', 1, 0, 'C', fill=True);
            pdf.cell(110, 8, 'Concepto', 1, 0, 'C', fill=True);
            pdf.cell(40, 8, 'Monto ($)', 1, 1, 'C', fill=True)
            pdf.set_font('Arial', '', 9)

            for fecha, concepto, monto, ruta_factura in rows_gastos:
                pdf.cell(40, 7, fecha, 1, 0, 'L');
                x_antes = pdf.get_x();
                y_antes = pdf.get_y()
                pdf.multi_cell(110, 7, concepto, 1, 'L')
                y_despues = pdf.get_y();
                pdf.set_xy(x_antes + 110, y_antes)
                pdf.cell(40, (y_despues - y_antes), format_currency(monto), 1, 1, 'R')

            self._agregar_firmas(pdf, persona)

            facturas_encontradas = any(row[3] and row[3] != "N/A" and os.path.exists(row[3]) for row in rows_gastos)
            if facturas_encontradas:
                pdf.add_page();
                pdf.set_font('Arial', 'B', 16);
                pdf.cell(0, 10, "Anexo: Comprobantes (Facturas)", 0, 1, 'C');
                pdf.ln(10)
                for fecha, concepto, monto, ruta_factura in rows_gastos:
                    if ruta_factura and ruta_factura != "N/A" and os.path.exists(ruta_factura):
                        if pdf.get_y() > 200:
                            pdf.add_page();
                            pdf.set_font('Arial', 'B', 16);
                            pdf.cell(0, 10, "Anexo: Comprobantes (Continuación)", 0, 1, 'C');
                            pdf.ln(10)
                        pdf.set_font('Arial', 'B', 10);
                        pdf.cell(0, 7, f"Comprobante de: {concepto} ({format_currency(monto)})", 0, 1, 'L')
                        try:
                            pdf.image(ruta_factura, w=190);
                            pdf.ln(5)
                        except Exception as e:
                            pdf.set_text_color(255, 0, 0);
                            pdf.cell(0, 7, f"Error al cargar imagen: {ruta_factura}", 0, 1, 'L');
                            pdf.set_text_color(0, 0, 0)

            pdf.output(nombre_archivo)
            messagebox.showinfo("PDF Generado", f"Se ha creado el comprobante: {nombre_archivo}")
            webbrowser.open(f'file://{os.path.realpath(nombre_archivo)}')
        except Exception as e:
            messagebox.showerror("Error al crear PDF", f"No se pudo generar el PDF: {e}")

    def generar_pdf_admin(self, nombre_archivo, rows_ingresos, rows_viaticos, saldos):
        try:
            pdf = FPDF(orientation='P', unit='mm', format='A4');
            pdf.add_page()
            pdf.set_auto_page_break(True, margin=25)

            # --- RESUMEN FINANCIERO ---
            if os.path.exists(self.logo_path): pdf.image(self.logo_path, x=10, y=10, w=50); pdf.ln(20)
            pdf.set_font('Arial', 'B', 16);
            pdf.cell(0, 10, "Reporte Financiero de Administrador (Confidencial)", 0, 1, 'C');
            pdf.ln(10)

            pdf.set_font('Arial', 'B', 12);
            pdf.cell(60, 8, 'Total Ingresos (Caja):', 1, 0, 'R');
            pdf.set_text_color(0, 128, 0);
            pdf.cell(40, 8, format_currency(saldos['total_ingresos']), 1, 1, 'R');
            pdf.set_text_color(0, 0, 0)
            pdf.cell(60, 8, 'Total Asignado a Viáticos:', 1, 0, 'R');
            pdf.set_text_color(192, 0, 0);
            pdf.cell(40, 8, format_currency(saldos['total_asignado']), 1, 1, 'R');
            pdf.set_text_color(0, 0, 0)
            pdf.set_font('Arial', 'B', 14);
            pdf.cell(60, 10, 'SALDO EN CAJA PRINCIPAL:', 1, 0, 'R');
            pdf.cell(40, 10, format_currency(saldos['saldo_final']), 1, 1, 'R');
            pdf.ln(10)

            # --- DETALLE DE INGRESOS ---
            pdf.set_font('Arial', 'B', 12);
            pdf.cell(0, 10, "Detalle de Ingresos a Caja Principal", 0, 1, 'L')
            pdf.set_font('Arial', 'B', 10);
            pdf.set_fill_color(230, 230, 230);
            pdf.cell(40, 8, 'Fecha', 1, 0, 'C', fill=True);
            pdf.cell(110, 8, 'Concepto', 1, 0, 'C', fill=True);
            pdf.cell(40, 8, 'Monto ($)', 1, 1, 'C', fill=True)
            pdf.set_font('Arial', '', 9)

            for fecha, concepto, monto in rows_ingresos:
                pdf.cell(40, 7, fecha.split(" ")[0], 1, 0, 'L');
                x_antes = pdf.get_x();
                y_antes = pdf.get_y();
                pdf.multi_cell(110, 7, concepto, 1, 'L')
                y_despues = pdf.get_y();
                pdf.set_xy(x_antes + 110, y_antes);
                pdf.cell(40, (y_despues - y_antes), format_currency(monto), 1, 1, 'R')
                if pdf.get_y() > 250:
                    pdf.add_page();
                    pdf.set_font('Arial', 'B', 10);
                    pdf.cell(40, 8, 'Fecha', 1, 0, 'C', fill=True);
                    pdf.cell(110, 8, 'Concepto', 1, 0, 'C', fill=True);
                    pdf.cell(40, 8, 'Monto ($)', 1, 1, 'C', fill=True);
                    pdf.set_font('Arial', '', 9)

            # --- DETALLE DE VIÁTICOS ASIGNADOS ---
            pdf.add_page()
            pdf.set_font('Arial', 'B', 12);
            pdf.cell(0, 10, "Detalle de Viáticos Asignados (Egresos)", 0, 1, 'L')
            pdf.set_font('Arial', 'B', 10);
            pdf.cell(40, 8, 'Fecha Creación', 1, 0, 'C', fill=True);
            pdf.cell(80, 8, 'Nombre Viático', 1, 0, 'C', fill=True);
            pdf.cell(30, 8, 'Persona', 1, 0, 'C', fill=True);
            pdf.cell(40, 8, 'Presupuesto ($)', 1, 1, 'C', fill=True)
            pdf.set_font('Arial', '', 9)

            for fecha, nombre, persona, presupuesto in rows_viaticos:
                pdf.cell(40, 7, fecha.split(" ")[0], 1, 0, 'L');
                x_antes = pdf.get_x();
                y_antes = pdf.get_y();
                pdf.multi_cell(80, 7, nombre, 1, 'L')
                y_despues = pdf.get_y();
                h_celda = (y_despues - y_antes)
                pdf.set_xy(x_antes + 80, y_antes);
                pdf.cell(30, h_celda, persona, 1, 0, 'L');
                pdf.cell(40, h_celda, format_currency(presupuesto), 1, 1, 'R')
                if pdf.get_y() > 250:
                    pdf.add_page();
                    pdf.set_font('Arial', 'B', 10);
                    pdf.cell(40, 8, 'Fecha Creación', 1, 0, 'C', fill=True);
                    pdf.cell(80, 8, 'Nombre Viático', 1, 0, 'C', fill=True);
                    pdf.cell(30, 8, 'Persona', 1, 0, 'C', fill=True);
                    pdf.cell(40, 8, 'Presupuesto ($)', 1, 1, 'C', fill=True);
                    pdf.set_font('Arial', '', 9)

            self._agregar_firmas(pdf, self.admin_name)

            pdf.output(nombre_archivo);
            messagebox.showinfo("PDF Generado", f"Se ha creado el reporte de admin: {nombre_archivo}")
            webbrowser.open(f'file://{os.path.realpath(nombre_archivo)}')
        except Exception as e:
            messagebox.showerror("Error al crear PDF", f"No se pudo generar el PDF de Admin: {e}")