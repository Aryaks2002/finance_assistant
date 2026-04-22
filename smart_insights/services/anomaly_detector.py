"""
Anomaly Detection — flags categories where current month spending
is >30% above the 3-month rolling average.
"""

from datetime import datetime, timedelta
from django.db.models import Sum
from core.models import Transaction
from smart_insights.models import AnomalyAlert, Notification


def _get_category_monthly_averages(user, months=3):
    """Returns {category: avg_monthly_amount} over the specified months (excluding current)."""
    today = datetime.today()
    category_totals = {}
    months_with_data = {}

    for i in range(1, months + 1):   # Start from 1 to exclude current month
        target = today.replace(day=1) - timedelta(days=i * 28)
        m, y = target.month, target.year

        data = Transaction.objects.filter(
            user=user, t_type='Expense',
            date__month=m, date__year=y
        ).values('category').annotate(total=Sum('amount'))

        for item in data:
            cat = item['category']
            if cat not in category_totals:
                category_totals[cat] = 0
                months_with_data[cat] = 0
            category_totals[cat] += float(item['total'])
            months_with_data[cat] += 1

    averages = {}
    for cat, total in category_totals.items():
        divisor = max(months_with_data.get(cat, 1), 1)
        averages[cat] = round(total / divisor, 2)

    return averages


def _get_current_month_spending(user):
    """Returns {category: amount} for the current month."""
    today = datetime.today()
    m, y = today.month, today.year

    data = Transaction.objects.filter(
        user=user, t_type='Expense',
        date__month=m, date__year=y
    ).values('category').annotate(total=Sum('amount'))

    return {item['category']: float(item['total']) for item in data}


def detect_anomalies(user, threshold_pct=30):
    """
    Main entry point — compares current month spending per category
    against the 3-month average. Flags anything >threshold_pct% above average.

    Returns list of anomaly dicts.
    """
    averages = _get_category_monthly_averages(user)
    current = _get_current_month_spending(user)

    if not averages:
        return []

    today = datetime.today()
    month_year = f"{today.year}-{today.month:02d}"
    anomalies = []

    for cat, current_amt in current.items():
        avg = averages.get(cat, 0)
        if avg <= 0:
            continue

        deviation_pct = round(((current_amt - avg) / avg) * 100, 1)

        if deviation_pct > threshold_pct:
            anomaly_data = {
                'category': cat,
                'current_amount': current_amt,
                'average_amount': avg,
                'deviation_percent': deviation_pct,
                'month_year': month_year,
            }
            anomalies.append(anomaly_data)

            # Persist anomaly alert
            AnomalyAlert.objects.update_or_create(
                user=user,
                category=cat,
                month_year=month_year,
                defaults={
                    'current_amount': current_amt,
                    'average_amount': avg,
                    'deviation_percent': deviation_pct,
                }
            )

            # Create notification
            Notification.objects.get_or_create(
                user=user,
                title=f"Spending spike in {cat}",
                notification_type='spending_spike',
                defaults={
                    'message': (
                        f"Your {cat} spending this month (₹{current_amt:,.0f}) is "
                        f"{deviation_pct}% above your average of ₹{avg:,.0f}."
                    ),
                }
            )

    return anomalies
