"""
Smart Budget Engine — analyzes last 3 months of spending and suggests
monthly budgets per category using the 50/30/20 framework.

50% → Needs (rent, bills, groceries)
30% → Wants (entertainment, dining, shopping)
20% → Savings / debt repayment
"""

from datetime import datetime, timedelta
from django.db.models import Sum
from core.models import Income, Transaction
from smart_insights.models import SuggestedBudget

# Map category names to need / want / saving
NEEDS_KEYWORDS = ['rent', 'bills', 'utilities', 'groceries', 'insurance',
                  'medical', 'health', 'transport', 'education', 'emi']
WANTS_KEYWORDS = ['entertainment', 'dining', 'shopping', 'travel', 'food',
                  'canteen', 'subscription', 'hobby', 'other']


def _classify_category(category_name):
    """Classify a spending category as need, want, or saving."""
    lower = category_name.lower()
    for kw in NEEDS_KEYWORDS:
        if kw in lower:
            return 'need'
    for kw in WANTS_KEYWORDS:
        if kw in lower:
            return 'want'
    return 'want'  # Default to want


def _get_last_3_months_spending(user):
    """Returns {category: avg_monthly_amount} over the last 3 months."""
    today = datetime.today()
    category_totals = {}
    months_counted = 0

    for i in range(3):
        target = today.replace(day=1) - timedelta(days=i * 28)
        m, y = target.month, target.year

        data = Transaction.objects.filter(
            user=user, t_type='Expense',
            date__month=m, date__year=y
        ).values('category').annotate(total=Sum('amount'))

        if data.exists():
            months_counted += 1

        for item in data:
            cat = item['category']
            if cat not in category_totals:
                category_totals[cat] = 0
            category_totals[cat] += float(item['total'])

    # Average over months that actually had data
    divisor = max(months_counted, 1)
    return {cat: round(total / divisor, 2) for cat, total in category_totals.items()}


def _get_average_monthly_income(user):
    """Returns average monthly income over the last 3 months."""
    today = datetime.today()
    total_income = 0
    months_counted = 0

    for i in range(3):
        target = today.replace(day=1) - timedelta(days=i * 28)
        m, y = target.month, target.year

        inc = Income.objects.filter(
            user=user, date__month=m, date__year=y
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        txn_inc = Transaction.objects.filter(
            user=user, t_type='Income',
            date__month=m, date__year=y
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        month_total = float(inc) + float(txn_inc)
        if month_total > 0:
            months_counted += 1
        total_income += month_total

    return round(total_income / max(months_counted, 1), 2)


def generate_budget_suggestions(user):
    """
    Main entry point — analyzes spending history and generates budget
    suggestions using the 50/30/20 rule.

    Returns list of suggestion dicts.
    """
    avg_spending = _get_last_3_months_spending(user)
    avg_income = _get_average_monthly_income(user)

    if avg_income <= 0 or not avg_spending:
        return []

    # 50/30/20 allocations
    needs_budget = avg_income * 0.50
    wants_budget = avg_income * 0.30
    # savings_target = avg_income * 0.20  (implicit)

    # Group categories
    needs_cats = {}
    wants_cats = {}
    for cat, avg_amt in avg_spending.items():
        cat_type = _classify_category(cat)
        if cat_type == 'need':
            needs_cats[cat] = avg_amt
        else:
            wants_cats[cat] = avg_amt

    suggestions = []
    today = datetime.today()
    month_year = f"{today.year}-{today.month:02d}"

    # Distribute needs budget proportionally
    total_needs_spent = sum(needs_cats.values()) or 1
    for cat, avg_amt in needs_cats.items():
        proportion = avg_amt / total_needs_spent
        suggested = round(needs_budget * proportion, 2)
        suggestions.append({
            'category': cat,
            'category_type': 'need',
            'suggested_amount': suggested,
            'avg_spending': avg_amt,
            'method': '50/30/20',
            'month_year': month_year,
        })

    # Distribute wants budget proportionally
    total_wants_spent = sum(wants_cats.values()) or 1
    for cat, avg_amt in wants_cats.items():
        proportion = avg_amt / total_wants_spent
        suggested = round(wants_budget * proportion, 2)
        suggestions.append({
            'category': cat,
            'category_type': 'want',
            'suggested_amount': suggested,
            'avg_spending': avg_amt,
            'method': '50/30/20',
            'month_year': month_year,
        })

    # Persist to database
    for s in suggestions:
        SuggestedBudget.objects.update_or_create(
            user=user,
            category=s['category'],
            month_year=s['month_year'],
            defaults={
                'category_type': s['category_type'],
                'suggested_amount': s['suggested_amount'],
                'avg_spending': s['avg_spending'],
                'method': s['method'],
            }
        )

    return suggestions
