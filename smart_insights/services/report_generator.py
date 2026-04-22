"""
Smart Report Generator — produces a monthly financial report as PDF
using ReportLab.
"""

import io
from datetime import datetime
from django.http import HttpResponse
from django.db.models import Sum

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)

from core.models import Income, Transaction, SavingsGoal
from smart_insights.services.health_score import calculate_health_score
from smart_insights.services.anomaly_detector import detect_anomalies


def generate_report_pdf(user):
    """
    Generates a full monthly financial report as a PDF.
    Returns an HttpResponse with the PDF file.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            topMargin=0.75 * inch, bottomMargin=0.75 * inch)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle', parent=styles['Title'],
        fontSize=22, spaceAfter=20, textColor=colors.HexColor('#4A148C')
    )
    heading_style = ParagraphStyle(
        'CustomHeading', parent=styles['Heading2'],
        fontSize=14, spaceAfter=10, textColor=colors.HexColor('#6A1B9A')
    )
    normal_style = styles['Normal']

    elements = []
    today = datetime.today()
    month_name = today.strftime('%B %Y')

    # ─── Title ───
    elements.append(Paragraph(f"Money Mate — Financial Report", title_style))
    elements.append(Paragraph(f"Report for: {month_name}", normal_style))
    elements.append(Paragraph(
        f"Generated: {today.strftime('%d %b %Y, %I:%M %p')}",
        normal_style
    ))
    elements.append(Spacer(1, 20))
    elements.append(HRFlowable(width="100%", thickness=2,
                               color=colors.HexColor('#4A148C')))
    elements.append(Spacer(1, 15))

    # ─── Income Summary ───
    total_income_obj = Income.objects.filter(user=user).aggregate(Sum('amount'))
    total_income = float(total_income_obj['amount__sum'] or 0)
    txn_income = float(
        Transaction.objects.filter(user=user, t_type='Income')
        .aggregate(Sum('amount'))['amount__sum'] or 0
    )
    combined_income = total_income + txn_income

    total_expense = float(
        Transaction.objects.filter(user=user, t_type='Expense')
        .aggregate(Sum('amount'))['amount__sum'] or 0
    )
    balance = combined_income - total_expense
    savings_rate = round((balance / combined_income * 100), 1) if combined_income > 0 else 0

    elements.append(Paragraph("1. Income & Expense Summary", heading_style))

    summary_data = [
        ['Metric', 'Amount (₹)'],
        ['Total Income', f'₹{combined_income:,.2f}'],
        ['Total Expense', f'₹{total_expense:,.2f}'],
        ['Net Balance', f'₹{balance:,.2f}'],
        ['Savings Rate', f'{savings_rate}%'],
    ]

    table = Table(summary_data, colWidths=[3 * inch, 3 * inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A148C')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3E5F5')]),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 20))

    # ─── Category Breakdown ───
    elements.append(Paragraph("2. Expense by Category", heading_style))

    category_data = Transaction.objects.filter(
        user=user, t_type='Expense'
    ).values('category').annotate(total=Sum('amount')).order_by('-total')

    if category_data:
        cat_table_data = [['Category', 'Amount (₹)', '% of Total']]
        for item in category_data:
            amt = float(item['total'])
            pct = round((amt / total_expense * 100), 1) if total_expense > 0 else 0
            cat_table_data.append([item['category'], f'₹{amt:,.2f}', f'{pct}%'])

        cat_table = Table(cat_table_data, colWidths=[2.5 * inch, 2 * inch, 1.5 * inch])
        cat_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6A1B9A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3E5F5')]),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(cat_table)
    else:
        elements.append(Paragraph("No expense data available.", normal_style))

    elements.append(Spacer(1, 20))

    # ─── Financial Health Score ───
    elements.append(Paragraph("3. Financial Health Score", heading_style))

    try:
        health = calculate_health_score(user)
        score_text = (
            f"Your health score is <b>{health['score']}/100</b> ({health['label']}). "
            f"Breakdown: Savings {health['savings_component']}/25, "
            f"Expense Ratio {health['expense_component']}/25, "
            f"Goal Progress {health['goal_component']}/20, "
            f"Budget Adherence {health['budget_component']}/15, "
            f"Anomaly Score {health['anomaly_component']}/15."
        )
        elements.append(Paragraph(score_text, normal_style))
    except Exception:
        elements.append(Paragraph("Health score could not be computed.", normal_style))

    elements.append(Spacer(1, 20))

    # ─── Savings Goals ───
    elements.append(Paragraph("4. Savings Goals Progress", heading_style))

    goals = SavingsGoal.objects.filter(user=user)
    if goals.exists():
        goal_data = [['Goal', 'Target (₹)', 'Saved (₹)', 'Progress']]
        for goal in goals:
            target = float(goal.target_amount)
            current = float(goal.current_savings)
            pct = round((current / target * 100), 1) if target > 0 else 0
            goal_data.append([
                goal.goal_name,
                f'₹{target:,.2f}',
                f'₹{current:,.2f}',
                f'{pct}%'
            ])

        goal_table = Table(goal_data, colWidths=[2 * inch, 1.5 * inch, 1.5 * inch, 1 * inch])
        goal_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A148C')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3E5F5')]),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(goal_table)
    else:
        elements.append(Paragraph("No savings goals set.", normal_style))

    elements.append(Spacer(1, 20))

    # ─── Anomalies ───
    elements.append(Paragraph("5. Anomalies Detected", heading_style))

    try:
        anomalies = detect_anomalies(user)
        if anomalies:
            for a in anomalies:
                elements.append(Paragraph(
                    f"⚠ <b>{a['category']}</b>: ₹{a['current_amount']:,.0f} this month "
                    f"vs ₹{a['average_amount']:,.0f} average ({a['deviation_percent']}% above).",
                    normal_style
                ))
        else:
            elements.append(Paragraph("No anomalies detected. ✅", normal_style))
    except Exception:
        elements.append(Paragraph("Anomaly data unavailable.", normal_style))

    elements.append(Spacer(1, 30))

    # ─── Footer ───
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(
        "Generated by Money Mate — AI Financial Decision Support System",
        ParagraphStyle('Footer', parent=normal_style,
                       fontSize=8, textColor=colors.grey, alignment=1)
    ))

    # Build PDF
    doc.build(elements)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="MoneyMate_Report_{today.strftime("%Y_%m")}.pdf"'
    )
    return response
