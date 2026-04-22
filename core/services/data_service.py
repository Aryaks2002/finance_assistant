from django.db.models import Sum, Avg
from django.db.models.functions import TruncMonth
from datetime import datetime, timedelta
from ..models import Income, Transaction, Budget, SavingsGoal


class DataService:
    # ─── EXISTING METHODS (unchanged) ───

    @staticmethod
    def get_ml_data(user):
        """Groups all past monthly expenses for ML training."""
        data = Transaction.objects.filter(user=user, t_type='Expense') \
            .annotate(month=TruncMonth('date')) \
            .values('month') \
            .annotate(total=Sum('amount')) \
            .order_by('month')
        return [float(item['total']) for item in data]

    @staticmethod
    def get_user_summary(user):
        """Fetches all metrics for the dashboard and Miya's report."""
        income = Income.objects.filter(user=user).aggregate(Sum('amount'))['amount__sum'] or 0
        expense = Transaction.objects.filter(user=user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0

        savings = float(income) - float(expense)
        savings_rate = (savings / float(income) * 100) if income > 0 else 0

        goals = SavingsGoal.objects.filter(user=user)

        top_cat = Transaction.objects.filter(user=user, t_type='Expense') \
            .values('category').annotate(total=Sum('amount')).order_by('-total').first()

        return {
            'income': float(income),
            'expense': float(expense),
            'savings_rate': round(savings_rate, 1),
            'top_category': top_cat['category'] if top_cat else "None",
            'goals': goals
        }

    @staticmethod
    def get_monthly_totals(user, target_date):
        """Used for the AI Assistant page comparison."""
        month = target_date.month
        year = target_date.year

        # Income from Transaction model
        inc_txn = Transaction.objects.filter(
            user=user,
            t_type='Income',
            date__month=month,
            date__year=year
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        # Income from Income model
        inc_model = Income.objects.filter(
            user=user,
            date__month=month,
            date__year=year
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        inc = float(inc_txn) + float(inc_model)

        exp = Transaction.objects.filter(
            user=user,
            t_type='Expense',
            date__month=month,
            date__year=year
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        return inc, float(exp)

    @staticmethod
    def get_category_breakdown(user):
        """Finds the percentage of spending per category."""
        total = Transaction.objects.filter(user=user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 1
        data = Transaction.objects.filter(user=user, t_type='Expense').values('category').annotate(sum=Sum('amount'))
        return {item['category']: (float(item['sum']) / float(total)) * 100 for item in data}

    # ─── NEW METHODS FOR AI ADVISOR ───

    @staticmethod
    def get_monthly_income_expense_trend(user, months=6):
        """Returns list of {month, income, expense, savings} for the last N months."""
        today = datetime.today()
        results = []

        for i in range(months - 1, -1, -1):
            # Calculate target month
            target = today.replace(day=1) - timedelta(days=i * 28)
            m, y = target.month, target.year

            inc = Transaction.objects.filter(
                user=user, t_type='Income', date__month=m, date__year=y
            ).aggregate(Sum('amount'))['amount__sum'] or 0

            # Also check Income model
            inc_model = Income.objects.filter(
                user=user, date__month=m, date__year=y
            ).aggregate(Sum('amount'))['amount__sum'] or 0

            total_inc = float(inc) + float(inc_model)

            exp = Transaction.objects.filter(
                user=user, t_type='Expense', date__month=m, date__year=y
            ).aggregate(Sum('amount'))['amount__sum'] or 0

            total_exp = float(exp)

            results.append({
                'month': f"{target.strftime('%b %Y')}",
                'month_num': m,
                'year': y,
                'income': total_inc,
                'expense': total_exp,
                'savings': total_inc - total_exp,
            })

        return results

    @staticmethod
    def get_budget_vs_actual(user, month_year=None):
        """Compares budget limits to actual spending per category for a given month."""
        budgets = Budget.objects.filter(user=user)
        if month_year:
            budgets = budgets.filter(month_year=month_year)

        results = []
        for budget in budgets:
            # Parse month_year to filter transactions
            try:
                parts = budget.month_year.split('-')
                if len(parts) == 2:
                    b_year, b_month = int(parts[0]), int(parts[1])
                else:
                    b_year, b_month = datetime.today().year, datetime.today().month
            except (ValueError, AttributeError):
                b_year, b_month = datetime.today().year, datetime.today().month

            actual = Transaction.objects.filter(
                user=user,
                t_type='Expense',
                category__icontains=budget.category_name,
                date__month=b_month,
                date__year=b_year
            ).aggregate(Sum('amount'))['amount__sum'] or 0

            limit = float(budget.limit_amount)
            actual_val = float(actual)
            over = actual_val > limit

            results.append({
                'category': budget.category_name,
                'limit': limit,
                'actual': actual_val,
                'remaining': limit - actual_val,
                'over_budget': over,
                'percent_used': round((actual_val / limit * 100), 1) if limit > 0 else 0,
                'month_year': budget.month_year,
            })

        return results

    @staticmethod
    def get_budget_miss_streak(user):
        """Finds categories where budget was exceeded for 2+ consecutive months."""
        budgets = Budget.objects.filter(user=user).order_by('category_name', 'month_year')

        # Group budgets by category
        category_budgets = {}
        for b in budgets:
            cat = b.category_name
            if cat not in category_budgets:
                category_budgets[cat] = []
            category_budgets[cat].append(b)

        warnings = []
        for cat, budget_list in category_budgets.items():
            consecutive_misses = 0
            miss_months = []

            for budget in budget_list:
                try:
                    parts = budget.month_year.split('-')
                    b_year, b_month = int(parts[0]), int(parts[1])
                except (ValueError, IndexError, AttributeError):
                    continue

                actual = Transaction.objects.filter(
                    user=user,
                    t_type='Expense',
                    category__icontains=cat,
                    date__month=b_month,
                    date__year=b_year
                ).aggregate(Sum('amount'))['amount__sum'] or 0

                if float(actual) > float(budget.limit_amount):
                    consecutive_misses += 1
                    miss_months.append(budget.month_year)
                else:
                    # Reset streak if budget was met
                    if consecutive_misses >= 2:
                        warnings.append({
                            'category': cat,
                            'streak': consecutive_misses,
                            'months': miss_months[:],
                        })
                    consecutive_misses = 0
                    miss_months = []

            # Check at end of loop
            if consecutive_misses >= 2:
                warnings.append({
                    'category': cat,
                    'streak': consecutive_misses,
                    'months': miss_months,
                })

        return warnings

    @staticmethod
    def get_savings_goal_progress(user):
        """Returns progress for each savings goal."""
        goals = SavingsGoal.objects.filter(user=user)
        results = []

        today = datetime.today().date()

        for goal in goals:
            target = float(goal.target_amount)
            current = float(goal.current_savings)
            remaining = target - current
            percent = round((current / target * 100), 1) if target > 0 else 0
            days_left = (goal.deadline - today).days if goal.deadline else None

            # Estimate if on track
            on_track = True
            daily_needed = None
            if days_left is not None and days_left > 0 and remaining > 0:
                daily_needed = round(remaining / days_left, 2)
                # If daily needed is very high relative to what's been saved, flag it
                if percent < 50 and days_left < 90:
                    on_track = False
            elif days_left is not None and days_left <= 0 and remaining > 0:
                on_track = False

            results.append({
                'name': goal.goal_name,
                'target': target,
                'current': current,
                'remaining': remaining,
                'percent': percent,
                'deadline': goal.deadline,
                'days_left': days_left,
                'on_track': on_track,
                'daily_needed': daily_needed,
            })

        return results

    @staticmethod
    def get_unusual_transactions(user, threshold=2.0):
        """Flags transactions that are more than threshold× the category average."""
        categories = Transaction.objects.filter(
            user=user, t_type='Expense'
        ).values('category').annotate(
            avg_amount=Avg('amount'),
            total=Sum('amount')
        )

        unusual = []
        for cat_data in categories:
            cat = cat_data['category']
            avg = float(cat_data['avg_amount'])
            cutoff = avg * threshold

            big_transactions = Transaction.objects.filter(
                user=user,
                t_type='Expense',
                category=cat,
                amount__gt=cutoff
            ).order_by('-date')[:5]

            for t in big_transactions:
                unusual.append({
                    'title': t.title,
                    'amount': float(t.amount),
                    'category': t.category,
                    'date': t.date.strftime('%d %b %Y'),
                    'avg_for_category': round(avg, 2),
                    'times_above_avg': round(float(t.amount) / avg, 1),
                })

        return unusual

    @staticmethod
    def get_net_worth_snapshot(user):
        """Total income − total expense (all-time running balance)."""
        total_income = Income.objects.filter(user=user).aggregate(Sum('amount'))['amount__sum'] or 0
        income_txn = Transaction.objects.filter(user=user, t_type='Income').aggregate(Sum('amount'))['amount__sum'] or 0
        total_expense = Transaction.objects.filter(user=user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0

        net = float(total_income) + float(income_txn) - float(total_expense)
        return {
            'total_income': float(total_income) + float(income_txn),
            'total_expense': float(total_expense),
            'net_worth': net,
        }

    @staticmethod
    def get_what_if_savings(user, category, reduction_pct):
        """Simulates monthly savings if a category's spending is reduced by X%."""
        today = datetime.today()
        m, y = today.month, today.year

        cat_spending = Transaction.objects.filter(
            user=user,
            t_type='Expense',
            category__icontains=category,
            date__month=m,
            date__year=y
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        cat_spending = float(cat_spending)

        # If no data this month, use overall average
        if cat_spending == 0:
            cat_data = Transaction.objects.filter(
                user=user, t_type='Expense', category__icontains=category
            ).annotate(month=TruncMonth('date')).values('month').annotate(
                total=Sum('amount')
            )
            if cat_data:
                cat_spending = sum(float(d['total']) for d in cat_data) / len(cat_data)

        saved = cat_spending * (reduction_pct / 100)
        return {
            'category': category,
            'current_spending': round(cat_spending, 2),
            'reduction_percent': reduction_pct,
            'monthly_savings': round(saved, 2),
            'yearly_savings': round(saved * 12, 2),
        }

    @staticmethod
    def get_spending_by_category(user, category=None, months=1):
        """Get spending for a specific category or all categories."""
        today = datetime.today()
        results = {}

        for i in range(months):
            target = today.replace(day=1) - timedelta(days=i * 28)
            m, y = target.month, target.year

            qs = Transaction.objects.filter(
                user=user, t_type='Expense',
                date__month=m, date__year=y
            )
            if category:
                qs = qs.filter(category__icontains=category)

            data = qs.values('category').annotate(total=Sum('amount'))
            for item in data:
                cat = item['category']
                if cat not in results:
                    results[cat] = 0
                results[cat] += float(item['total'])

        return results

    @staticmethod
    def get_top_expenses(user, limit=5):
        """Returns the top N largest individual expense transactions."""
        txns = Transaction.objects.filter(
            user=user, t_type='Expense'
        ).order_by('-amount')[:limit]

        return [{
            'title': t.title,
            'amount': float(t.amount),
            'category': t.category,
            'date': t.date.strftime('%d %b %Y'),
        } for t in txns]