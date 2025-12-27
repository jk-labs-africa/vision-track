"""
Fonctions d'export des données (CSV, PDF)
"""
import csv
from datetime import datetime
from django.http import HttpResponse
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from companies.models import Attendance
import logging

logger = logging.getLogger(__name__)


def export_attendances_csv(company, start_date=None, end_date=None, employee_id=None):
    """
    Exporte les pointages en CSV
    
    Args:
        company: Instance Company
        start_date: Date de début (optionnel)
        end_date: Date de fin (optionnel)
        employee_id: Filtrer par employé (optionnel)
    
    Returns:
        HttpResponse avec fichier CSV
    """
    # Requête de base
    queryset = Attendance.objects.filter(
        employee__company=company
    ).select_related('employee').order_by('-timestamp')
    
    # Filtres
    if start_date:
        queryset = queryset.filter(timestamp__date__gte=start_date)
    if end_date:
        queryset = queryset.filter(timestamp__date__lte=end_date)
    if employee_id:
        queryset = queryset.filter(employee__employee_id=employee_id)
    
    # Créer la réponse HTTP
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    filename = f"pointages_{company.name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.csv"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # BOM UTF-8 pour Excel
    response.write('\ufeff')
    
    # Écrire le CSV
    writer = csv.writer(response, delimiter=';')
    
    # En-têtes
    writer.writerow([
        'Date',
        'Heure',
        'Matricule',
        'Employé',
        'Type',
        'Statut',
        'Confiance (%)',
        'Source'
    ])
    
    # Données
    for attendance in queryset:
        writer.writerow([
            attendance.timestamp.strftime('%d/%m/%Y'),
            attendance.timestamp.strftime('%H:%M:%S'),
            attendance.employee.employee_id,
            attendance.employee.full_name,
            attendance.attendance_type,
            attendance.status,
            f"{attendance.confidence * 100:.1f}",
            attendance.source
        ])
    
    logger.info(f"✅ Export CSV généré: {queryset.count()} lignes pour {company.name}")
    
    return response


def export_attendances_pdf(company, start_date=None, end_date=None, employee_id=None):
    """
    Génère un rapport PDF des pointages
    
    Args:
        company: Instance Company
        start_date: Date de début (optionnel)
        end_date: Date de fin (optionnel)
        employee_id: Filtrer par employé (optionnel)
    
    Returns:
        HttpResponse avec fichier PDF
    """
    # Requête de base
    queryset = Attendance.objects.filter(
        employee__company=company
    ).select_related('employee').order_by('-timestamp')
    
    # Filtres
    if start_date:
        queryset = queryset.filter(timestamp__date__gte=start_date)
    if end_date:
        queryset = queryset.filter(timestamp__date__lte=end_date)
    if employee_id:
        queryset = queryset.filter(employee__employee_id=employee_id)
    
    # Créer le buffer
    buffer = BytesIO()
    
    # Créer le document PDF
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30
    )
    
    # Conteneur pour les éléments
    elements = []
    
    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#667eea'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#333333'),
        spaceAfter=12,
    )
    
    # Titre
    title = Paragraph(f"Rapport de Pointages<br/>{company.name}", title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.3*inch))
    
    # Informations
    period_text = "Toute la période"
    if start_date and end_date:
        period_text = f"Du {start_date.strftime('%d/%m/%Y')} au {end_date.strftime('%d/%m/%Y')}"
    elif start_date:
        period_text = f"Depuis le {start_date.strftime('%d/%m/%Y')}"
    elif end_date:
        period_text = f"Jusqu'au {end_date.strftime('%d/%m/%Y')}"
    
    info_text = f"""
    <b>Période:</b> {period_text}<br/>
    <b>Total pointages:</b> {queryset.count()}<br/>
    <b>Généré le:</b> {datetime.now().strftime('%d/%m/%Y à %H:%M')}
    """
    elements.append(Paragraph(info_text, styles['Normal']))
    elements.append(Spacer(1, 0.3*inch))
    
    # Statistiques
    stats_heading = Paragraph("Statistiques", heading_style)
    elements.append(stats_heading)
    
    total_entries = queryset.filter(attendance_type='ENTRÉE').count()
    total_exits = queryset.filter(attendance_type='SORTIE').count()
    total_late = queryset.filter(status='RETARD').count()
    
    stats_data = [
        ['Type', 'Nombre'],
        ['Entrées', str(total_entries)],
        ['Sorties', str(total_exits)],
        ['Retards', str(total_late)],
    ]
    
    stats_table = Table(stats_data, colWidths=[3*inch, 2*inch])
    stats_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    elements.append(stats_table)
    elements.append(Spacer(1, 0.5*inch))
    
    # Tableau des pointages
    data_heading = Paragraph("Détail des Pointages", heading_style)
    elements.append(data_heading)
    
    # Données du tableau (limité aux 100 derniers pour éviter PDF trop lourd)
    table_data = [['Date', 'Heure', 'Employé', 'Type', 'Statut']]
    
    for attendance in queryset[:100]:
        table_data.append([
            attendance.timestamp.strftime('%d/%m/%Y'),
            attendance.timestamp.strftime('%H:%M'),
            attendance.employee.full_name[:25],  # Tronquer si trop long
            attendance.attendance_type,
            attendance.status
        ])
    
    # Créer le tableau
    data_table = Table(table_data, colWidths=[1.2*inch, 1*inch, 2*inch, 1*inch, 1*inch])
    data_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
    ]))
    elements.append(data_table)
    
    # Note si tronqué
    if queryset.count() > 100:
        note = Paragraph(
            f"<i>Note: Seuls les 100 derniers pointages sont affichés. Total: {queryset.count()}</i>",
            styles['Normal']
        )
        elements.append(Spacer(1, 0.2*inch))
        elements.append(note)
    
    # Footer
    elements.append(Spacer(1, 0.5*inch))
    footer = Paragraph(
        "<i>© 2025 VisionTrack - Système de pointage par reconnaissance faciale</i>",
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, alignment=TA_CENTER, textColor=colors.grey)
    )
    elements.append(footer)
    
    # Construire le PDF
    doc.build(elements)
    
    # Récupérer le PDF
    pdf = buffer.getvalue()
    buffer.close()
    
    # Créer la réponse HTTP
    response = HttpResponse(content_type='application/pdf')
    filename = f"rapport_{company.name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write(pdf)
    
    logger.info(f"✅ Rapport PDF généré pour {company.name}")
    
    return response
