import csv
from io import BytesIO

from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


HEADER_FILL = PatternFill(start_color='1E293B', end_color='1E293B', fill_type='solid')
ZEBRA_FILL = PatternFill(start_color='F8FAFC', end_color='F8FAFC', fill_type='solid')
TOTAL_FILL = PatternFill(start_color='E2E8F0', end_color='E2E8F0', fill_type='solid')
HEADER_FONT = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
BODY_FONT = Font(name='Calibri', size=10, color='0F172A')
BOLD_FONT = Font(name='Calibri', size=10, bold=True, color='0F172A')
THIN_BORDER = Border(
    left=Side(style='thin', color='CBD5E1'),
    right=Side(style='thin', color='CBD5E1'),
    top=Side(style='thin', color='CBD5E1'),
    bottom=Side(style='thin', color='CBD5E1'),
)


def _timestamp():
    return timezone.localtime(timezone.now()).strftime('%Y%m%d_%H%M')


def _style_worksheet(ws, headers, widths=None):
    ws.append(headers)
    ws.row_dimensions[1].height = 26
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = THIN_BORDER
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = f'A1:{get_column_letter(len(headers))}1'
    if widths:
        for col_idx, width in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(col_idx)].width = width


def export_clients_to_csv(queryset):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="clientes_crm_{_timestamp()}.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'Nombre',
        'Apellidos',
        'Email',
        'Teléfono',
        'Cargo',
        'Empresa',
        'Sector',
        'Comercial asignado',
        'Estado',
        'Valor estimado ($ ARS)',
        'Interacciones',
        'Fecha de registro',
    ])

    for client in queryset:
        writer.writerow([
            client.pk,
            client.first_name,
            client.last_name,
            client.email,
            client.phone,
            client.position,
            client.company.name if client.company else '',
            client.company.industry if client.company else '',
            client.sales_rep.display_name if client.sales_rep else 'Sin asignar',
            client.get_status_display(),
            f'{client.estimated_value:.2f}',
            getattr(client, 'interactions_count', client.interactions.count()),
            timezone.localtime(client.created_at).strftime('%Y-%m-%d %H:%M'),
        ])

    return response


def export_clients_to_excel(queryset):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Clientes'

    headers = [
        'ID',
        'Nombre completo',
        'Email',
        'Teléfono',
        'Cargo',
        'Empresa',
        'Comercial asignado',
        'Estado',
        'Valor estimado ($ ARS)',
        'Interacciones',
        'Fecha de registro',
    ]
    widths = [8, 26, 28, 18, 22, 24, 22, 18, 18, 14, 18]
    _style_worksheet(ws, headers, widths)

    total_value = 0
    row_idx = 2
    for client in queryset:
        interactions_total = getattr(client, 'interactions_count', client.interactions.count())
        value_float = float(client.estimated_value or 0)
        total_value += value_float

        row_values = [
            client.pk,
            client.full_name,
            client.email,
            client.phone or '—',
            client.position or '—',
            client.company.name if client.company else '—',
            client.sales_rep.display_name if client.sales_rep else 'Sin asignar',
            client.get_status_display(),
            value_float,
            interactions_total,
            timezone.localtime(client.created_at).strftime('%Y-%m-%d %H:%M'),
        ]
        ws.append(row_values)

        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            if row_idx % 2 == 1:
                cell.fill = ZEBRA_FILL
            if col_idx == 9:
                cell.number_format = '"$ "#,##0.00'
                cell.alignment = Alignment(horizontal='right')
            elif col_idx in (1, 10, 11):
                cell.alignment = Alignment(horizontal='center')
        row_idx += 1

    # Summary row
    ws.cell(row=row_idx, column=1, value='TOTAL').font = BOLD_FONT
    ws.cell(row=row_idx, column=2, value=f'{row_idx - 2} clientes').font = BOLD_FONT
    total_cell = ws.cell(row=row_idx, column=9, value=total_value)
    total_cell.font = BOLD_FONT
    total_cell.number_format = '"$ "#,##0.00'
    total_cell.alignment = Alignment(horizontal='right')
    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=row_idx, column=col_idx)
        c.fill = TOTAL_FILL
        c.border = THIN_BORDER

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="clientes_crm_{_timestamp()}.xlsx"'
    return response


def export_interactions_to_csv(queryset):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="interacciones_crm_{_timestamp()}.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'Fecha y hora',
        'Tipo',
        'Asunto',
        'Cliente',
        'Email cliente',
        'Empresa',
        'Comercial',
        'Resultado',
        'Próximo seguimiento',
        'Resumen',
    ])

    for item in queryset:
        writer.writerow([
            item.pk,
            timezone.localtime(item.date).strftime('%Y-%m-%d %H:%M'),
            item.get_interaction_type_display(),
            item.subject,
            item.client.full_name,
            item.client.email,
            item.client.company.name if item.client.company else '',
            item.user.display_name if item.user else 'Sin asignar',
            item.get_outcome_display(),
            item.next_follow_up.strftime('%Y-%m-%d') if item.next_follow_up else '',
            item.summary,
        ])

    return response


def export_interactions_to_excel(queryset):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Interacciones'

    headers = [
        'ID',
        'Fecha y hora',
        'Tipo',
        'Asunto',
        'Cliente',
        'Empresa',
        'Comercial',
        'Resultado',
        'Próximo seguimiento',
        'Resumen',
    ]
    widths = [8, 18, 18, 30, 24, 22, 20, 20, 18, 45]
    _style_worksheet(ws, headers, widths)

    row_idx = 2
    for item in queryset:
        ws.append([
            item.pk,
            timezone.localtime(item.date).strftime('%Y-%m-%d %H:%M'),
            item.get_interaction_type_display(),
            item.subject,
            item.client.full_name,
            item.client.company.name if item.client.company else '—',
            item.user.display_name if item.user else 'Sin asignar',
            item.get_outcome_display(),
            item.next_follow_up.strftime('%Y-%m-%d') if item.next_follow_up else '—',
            item.summary,
        ])

        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            if row_idx % 2 == 1:
                cell.fill = ZEBRA_FILL
            if col_idx in (1, 2, 9):
                cell.alignment = Alignment(horizontal='center', vertical='top')
            elif col_idx == 10:
                cell.alignment = Alignment(wrap_text=True, vertical='top')
            else:
                cell.alignment = Alignment(vertical='top')
        row_idx += 1

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="interacciones_crm_{_timestamp()}.xlsx"'
    return response
