"""
Notification System — generates alerts for spending spikes, low savings,
goal delays, and budget exceeded situations.
"""

from datetime import datetime
from django.db.models import Sum
from core.models import Income, Transaction, Budget, SavingsGoal
from smart_insights.models import Notification


def generate_notifications(user):
    """
    Main entry point — checks all conditions and creates Notification records.
    Returns list of new notification dicts.
    """
    notifications = []
    today = datetime.today()
    m, y = today.month, today.year

    # 1. Spending Spike (current month expense > prev month by 30%+)
    notifications.extend(_check_spending_spike(user, m, y))

    # 2. Low Savings
    notifications.extend(_check_low_savings(user))

    # 3. Goal Delay
    notifications.extend(_check_goal_delays(user))

    # 4. Budget Exceeded
    notifications.extend(_check_budget_exceeded(user, m, y))

    return notifications


def _check_spending_spike(user, month, year):
    """Check if current month spending is >30% above previous month."""
    results = []

    curr_exp = Transaction.objects.filter(
        user=user, t_type='Expense',
        date__month=month, date__year=year
    ).aggregate(Sum('amount'))['amount__sum'] or 0

    # Previous month
    if month == 1:
        prev_m, prev_y = 12, year - 1
    else:
        prev_m, prev_y = month - 1, year

    prev_exp = Transaction.objects.filter(
        user=user, t_type='Expense',
        date__month=prev_m, date__year=prev_y
    ).aggregate(Sum('amount'))['amount__sum'] or 0

    curr_exp = float(curr_exp)
    prev_exp = float(prev_exp)

    if prev_exp > 0 and curr_exp > prev_exp * 1.3:
        increase_pct = round(((curr_exp - prev_exp) / prev_exp) * 100, 1)
        notif, created = Notification.objects.get_or_create(
            user=user,
            title=f"Spending spike: {increase_pct}% increase",
            notification_type='spending_spike',
            defaults={
                'message': (
                    f"Your spending this month (₹{curr_exp:,.0f}) is {increase_pct}% higher "
                    f"than last month (₹{prev_exp:,.0f}). Review your recent transactions."
                ),
            }
        )
        if created:
            results.append({
                'title': notif.title,
                'message': notif.message,
                'type': 'spending_spike',
            })

    return results


def _check_low_savings(user):
    """Check if overall savings rate is below 10%."""
    results = []

    income = Income.objects.filter(user=user).aggregate(Sum('amount'))['amount__sum'] or 0
    txn_inc = Transaction.objects.filter(user=user, t_type='Income').aggregate(Sum('amount'))['amount__sum'] or 0
    total_income = float(income) + float(txn_inc)

    expense = Transaction.objects.filter(user=user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0
    total_expense = float(expense)

    if total_income <= 0:
        return results

    savings_rate = ((total_income - total_expense) / total_income) * 100

    if savings_rate < 10:
        notif, created = Notification.objects.get_or_create(
            user=user,
            title="Low savings alert",
            notification_type='low_savings',
            defaults={
                'message': (
                    f"Your savings rate is only {savings_rate:.1f}%. "
                    f"Financial experts recommend saving at least 20% of your income."
                ),
            }
        )
        if created:
            results.append({
                'title': notif.title,
                'message': notif.message,
                'type': 'low_savings',
            })

    return results


def _check_goal_delays(user):
    """Check for savings goals that are behind schedule."""
    results = []
    today = datetime.today().date()

    goals = SavingsGoal.objects.filter(user=user)
    for goal in goals:
        if not goal.deadline:
            continue

        target = float(goal.target_amount)
        current = float(goal.current_savings)
        remaining = target - current
        days_left = (goal.deadline - today).days

        if remaining <= 0:
            continue

        if days_left <= 0:
            notif, created = Notification.objects.get_or_create(
                user=user,
                title=f"Goal '{goal.goal_name}' deadline passed",
                notification_type='goal_delay',
                defaults={
                    'message': (
                        f"Your goal '{goal.goal_name}' deadline has passed. "
                        f"You still need ₹{remaining:,.0f} to reach ₹{target:,.0f}."
                    ),
                }
            )
            if created:
                results.append({
                    'title': notif.title,
                    'message': notif.message,
                    'type': 'goal_delay',
                })
        elif days_left < 30 and (current / target) < 0.8:
            notif, created = Notification.objects.get_or_create(
                user=user,
                title=f"Goal '{goal.goal_name}' at risk",
                notification_type='goal_delay',
                defaults={
                    'message': (
                        f"Only {days_left} days left for '{goal.goal_name}' "
                        f"but you're only at {current / target * 100:.0f}% completion."
                    ),
                }
            )
            if created:
                results.append({
                    'title': notif.title,
                    'message': notif.message,
                    'type': 'goal_delay',
                })

    return results


def _check_budget_exceeded(user, month, year):
    """Check if any budget limits have been exceeded this month."""
    results = []
    month_year = f"{year}-{month:02d}"

    budgets = Budget.objects.filter(user=user, month_year=month_year)
    for budget in budgets:
        actual = Transaction.objects.filter(
            user=user,
            t_type='Expense',
            category__icontains=budget.category_name,
            date__month=month,
            date__year=year
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        actual_val = float(actual)
        limit_val = float(budget.limit_amount)

        if actual_val > limit_val:
            over_by = actual_val - limit_val
            notif, created = Notification.objects.get_or_create(
                user=user,
                title=f"Budget exceeded: {budget.category_name}",
                notification_type='budget_exceeded',
                defaults={
                    'message': (
                        f"Your {budget.category_name} spending (₹{actual_val:,.0f}) "
                        f"exceeds your budget of ₹{limit_val:,.0f} by ₹{over_by:,.0f}."
                    ),
                }
            )
            if created:
                results.append({
                    'title': notif.title,
                    'message': notif.message,
                    'type': 'budget_exceeded',
                })

    return results


def get_unread_notifications(user):
    """Returns all unread notifications for the user."""
    return list(
        Notification.objects.filter(user=user, is_read=False)
        .values('id', 'title', 'message', 'notification_type', 'created_at')
        .order_by('-created_at')[:20]
    )


def mark_notification_read(notification_id):
    """Mark a single notification as read."""
    Notification.objects.filter(id=notification_id).update(is_read=True)
