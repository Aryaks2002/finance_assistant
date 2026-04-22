"""
Financial Health Score Calculator — composite score 0–100.

Components (weights):
  - Savings rate:        25 pts
  - Expense/income ratio: 25 pts
  - Goal progress:       20 pts
  - Budget adherence:    15 pts
  - Anomaly penalty:     15 pts
"""

from datetime import datetime
from django.db.models import Sum
from core.models import Income, Transaction, SavingsGoal, Budget
from smart_insights.models import FinancialHealthScore, AnomalyAlert


def _savings_rate_score(user, max_points=25):
    """Score based on (income - expense) / income ratio."""
    income = Income.objects.filter(user=user).aggregate(Sum('amount'))['amount__sum'] or 0
    txn_inc = Transaction.objects.filter(user=user, t_type='Income').aggregate(Sum('amount'))['amount__sum'] or 0
    total_income = float(income) + float(txn_inc)

    expense = Transaction.objects.filter(user=user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0
    total_expense = float(expense)

    if total_income <= 0:
        return 0

    rate = (total_income - total_expense) / total_income
    # rate of 0.20 (20%) = full score; negative = 0
    score = min(max(rate / 0.20, 0), 1) * max_points
    return round(score, 1)


def _expense_ratio_score(user, max_points=25):
    """Score based on expense/income ratio — lower is better."""
    income = Income.objects.filter(user=user).aggregate(Sum('amount'))['amount__sum'] or 0
    txn_inc = Transaction.objects.filter(user=user, t_type='Income').aggregate(Sum('amount'))['amount__sum'] or 0
    total_income = float(income) + float(txn_inc)

    expense = Transaction.objects.filter(user=user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0
    total_expense = float(expense)

    if total_income <= 0:
        return 0

    ratio = total_expense / total_income
    # ratio of 0.80 or less = full score; 1.0+ = 0
    score = max(1 - max(ratio - 0.80, 0) / 0.20, 0) * max_points
    return round(score, 1)


def _goal_progress_score(user, max_points=20):
    """Score based on average progress across all savings goals."""
    goals = SavingsGoal.objects.filter(user=user)
    if not goals.exists():
        return round(max_points * 0.5, 1)  # Neutral if no goals set

    total_pct = 0
    for goal in goals:
        target = float(goal.target_amount)
        current = float(goal.current_savings)
        if target > 0:
            total_pct += min(current / target, 1.0)

    avg_pct = total_pct / goals.count()
    return round(avg_pct * max_points, 1)


def _budget_adherence_score(user, max_points=15):
    """Score based on how many budgets are within limits."""
    today = datetime.today()
    month_year = f"{today.year}-{today.month:02d}"

    budgets = Budget.objects.filter(user=user, month_year=month_year)
    if not budgets.exists():
        return round(max_points * 0.5, 1)  # Neutral if no budgets set

    within_count = 0
    for budget in budgets:
        actual = Transaction.objects.filter(
            user=user,
            t_type='Expense',
            category__icontains=budget.category_name,
            date__month=today.month,
            date__year=today.year
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        if float(actual) <= float(budget.limit_amount):
            within_count += 1

    adherence_rate = within_count / budgets.count()
    return round(adherence_rate * max_points, 1)


def _anomaly_penalty_score(user, max_points=15):
    """Deducts points for anomalies detected this month."""
    today = datetime.today()
    month_year = f"{today.year}-{today.month:02d}"

    anomaly_count = AnomalyAlert.objects.filter(
        user=user, month_year=month_year
    ).count()

    # Each anomaly deducts 5 points from max
    penalty = min(anomaly_count * 5, max_points)
    return round(max_points - penalty, 1)


def calculate_health_score(user):
    """
    Main entry point — calculates and persists the financial health score.

    Returns dict with score and component breakdown.
    """
    savings = _savings_rate_score(user)
    expense = _expense_ratio_score(user)
    goal = _goal_progress_score(user)
    budget = _budget_adherence_score(user)
    anomaly = _anomaly_penalty_score(user)

    total = int(round(savings + expense + goal + budget + anomaly))
    total = max(0, min(100, total))

    today = datetime.today()
    month_year = f"{today.year}-{today.month:02d}"

    # Persist
    FinancialHealthScore.objects.update_or_create(
        user=user,
        month_year=month_year,
        defaults={
            'score': total,
            'savings_component': savings,
            'expense_component': expense,
            'goal_component': goal,
            'budget_component': budget,
            'anomaly_component': anomaly,
        }
    )

    return {
        'score': total,
        'savings_component': savings,
        'expense_component': expense,
        'goal_component': goal,
        'budget_component': budget,
        'anomaly_component': anomaly,
        'month_year': month_year,
        'label': _score_label(total),
    }


def _score_label(score):
    """Human-readable label for the score."""
    if score >= 80:
        return 'Excellent'
    elif score >= 60:
        return 'Good'
    elif score >= 40:
        return 'Fair'
    elif score >= 20:
        return 'Needs Improvement'
    else:
        return 'Critical'
