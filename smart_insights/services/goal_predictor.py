"""
Smart Goal Predictor — for each savings goal, calculates months needed
to reach the target, expected completion date, and warnings.
"""

from datetime import datetime, timedelta
from django.db.models import Sum
from core.models import SavingsGoal, Income, Transaction


def _get_monthly_savings_rate(user, months=3):
    """Estimate average monthly savings over the last N months."""
    today = datetime.today()
    total_savings = 0
    months_counted = 0

    for i in range(months):
        target = today.replace(day=1) - timedelta(days=i * 28)
        m, y = target.month, target.year

        inc = Income.objects.filter(
            user=user, date__month=m, date__year=y
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        txn_inc = Transaction.objects.filter(
            user=user, t_type='Income',
            date__month=m, date__year=y
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        exp = Transaction.objects.filter(
            user=user, t_type='Expense',
            date__month=m, date__year=y
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        month_savings = float(inc) + float(txn_inc) - float(exp)
        if float(inc) + float(txn_inc) > 0 or float(exp) > 0:
            months_counted += 1
        total_savings += month_savings

    if months_counted == 0:
        return 0

    return round(total_savings / months_counted, 2)


def predict_goal_completion(user):
    """
    Main entry point — for each savings goal, predict completion.

    Returns list of goal prediction dicts.
    """
    goals = SavingsGoal.objects.filter(user=user)
    monthly_savings = _get_monthly_savings_rate(user)
    today = datetime.today().date()
    predictions = []

    for goal in goals:
        target = float(goal.target_amount)
        current = float(goal.current_savings)
        remaining = target - current

        if remaining <= 0:
            predictions.append({
                'goal_name': goal.goal_name,
                'target': target,
                'current': current,
                'remaining': 0,
                'status': 'completed',
                'months_needed': 0,
                'expected_date': None,
                'deadline': goal.deadline,
                'on_track': True,
                'warning': None,
            })
            continue

        # Calculate months needed
        if monthly_savings > 0:
            months_needed = remaining / monthly_savings
            months_needed_int = int(months_needed) + (1 if months_needed % 1 > 0 else 0)
            expected_date = today + timedelta(days=months_needed_int * 30)
        else:
            months_needed_int = None
            expected_date = None

        # Check if on track for deadline
        on_track = True
        warning = None
        days_left = (goal.deadline - today).days if goal.deadline else None

        if days_left is not None and days_left > 0:
            months_left = days_left / 30.0
            if months_needed_int is not None and months_needed_int > months_left:
                on_track = False
                warning = (
                    f"At your current savings rate (₹{monthly_savings:,.0f}/month), "
                    f"you need {months_needed_int} months but only have "
                    f"{int(months_left)} months left. Consider increasing monthly savings "
                    f"to ₹{remaining / months_left:,.0f}/month."
                )
            elif monthly_savings <= 0:
                on_track = False
                warning = (
                    f"Your average monthly savings is ₹0 or negative. "
                    f"You need to save ₹{remaining / months_left:,.0f}/month to meet this goal."
                )
        elif days_left is not None and days_left <= 0 and remaining > 0:
            on_track = False
            warning = f"Deadline has passed. You still need ₹{remaining:,.0f} to reach this goal."

        predictions.append({
            'goal_name': goal.goal_name,
            'target': target,
            'current': current,
            'remaining': round(remaining, 2),
            'status': 'in_progress',
            'months_needed': months_needed_int,
            'expected_date': expected_date.strftime('%d %b %Y') if expected_date else 'Unknown',
            'deadline': goal.deadline.strftime('%d %b %Y') if goal.deadline else None,
            'on_track': on_track,
            'warning': warning,
            'monthly_savings_rate': monthly_savings,
        })

    return predictions
