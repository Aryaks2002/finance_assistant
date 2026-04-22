import datetime
import json
import math
from decimal import Decimal
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from datetime import datetime, timedelta, date
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

# Import your Models
from core.models import Income, Budget, SavingsGoal, Transaction, Expense, ChatMessage

# Import your AI Services
from .services.data_service import DataService
from .services.ml_model import FinancialPredictor
from .services.ai_engine import FinancialAdvisor, MiyaEngine


# ─── HOME ───
def home(request):
    context = {"year": datetime.now().year}
    return render(request, "home.html", context)


# ─── AUTH ───
def signup_view(request):
    if request.method == 'POST':
        u_name = request.POST.get('username')
        u_email = request.POST.get('email')
        u_pass = request.POST.get('password')

        if User.objects.filter(username=u_name).exists():
            messages.error(request, "This username is already taken.")
            return redirect('signup')

        new_user = User.objects.create_user(username=u_name, email=u_email, password=u_pass)
        login(request, new_user)
        messages.success(request, f"Welcome to MoneyMate, {u_name}!")
        return redirect('home')

    return render(request, 'signup.html')


def login_view(request):
    if request.method == 'POST':
        u_email = request.POST.get('email')
        u_pass = request.POST.get('password')

        try:
            user_obj = User.objects.get(email=u_email)
        except User.DoesNotExist:
            return render(request, 'login.html', {'error': 'Invalid email or password'})

        user = authenticate(username=user_obj.username, password=u_pass)

        if user is not None:
            login(request, user)
            if user.is_superuser:
                return redirect('admin_dashboard')
            return redirect('home')
        else:
            return render(request, 'login.html', {'error': 'Invalid email or password'})

    return render(request, 'login.html')


def manual_password_reset(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        new_pass = request.POST.get('new_password')
        confirm_pass = request.POST.get('confirm_password')

        if new_pass == confirm_pass:
            try:
                user = User.objects.get(username=username)
                user.set_password(new_pass)
                user.save()
                messages.success(request, "Password updated! You can now login.")
                return redirect('login')
            except User.DoesNotExist:
                messages.error(request, "User not found.")
        else:
            messages.error(request, "Passwords do not match.")

    return render(request, 'password_reset_simple.html')


def contact_view(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        messages.success(request, f"Thank you {name}, your message was sent! Redirecting you now...")
        return redirect('home')

    return render(request, 'contact.html')


def logout_view(request):
    logout(request)
    return redirect('login')


# ─── INCOME / EXPENSE / BUDGET / SAVINGS ───
def income_view(request):
    if request.method == 'POST':
        Income.objects.create(
            user=request.user,
            title=request.POST.get('title'),
            amount=request.POST.get('amount'),
            category=request.POST.get('category'),
            date=request.POST.get('date')
        )
        messages.success(request, "Income added successfully!")
        return redirect('income')

    total_income = Income.objects.filter(user=request.user).aggregate(Sum('amount'))['amount__sum'] or 0
    return render(request, 'income.html', {'total_income': total_income})


@login_required
def expense_view(request):
    if request.method == 'POST':
        Transaction.objects.create(
            user=request.user,
            title=request.POST.get('title'),
            amount=request.POST.get('amount'),
            category=request.POST.get('category'),
            t_type='Expense',
            date=request.POST.get('date')
        )
        messages.success(request, "Expense recorded successfully!")
        return redirect('expense')

    t_inc = Income.objects.filter(user=request.user).aggregate(Sum('amount'))['amount__sum'] or 0
    t_exp = Transaction.objects.filter(user=request.user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0

    context = {
        't_inc': t_inc,
        't_exp': t_exp,
        'balance': t_inc - t_exp
    }
    return render(request, 'expense.html', context)


@login_required
def budget_view(request):
    user = request.user
    if request.method == 'POST':
        Budget.objects.create(
            user=user,
            category_name=request.POST.get('title'),
            limit_amount=request.POST.get('amount'),
            used_amount=request.POST.get('used_amount', 0),
            month_year=request.POST.get('budget_month')
        )
        messages.success(request, "Budget limit set successfully!")
        return redirect('budget')

    # ─── Compute per-budget usage ───
    budgets = Budget.objects.filter(user=user)
    total_budget = Decimal('0')
    budget_list = []

    for b in budgets:
        limit = float(b.limit_amount)
        used = float(b.used_amount)
        total_budget += b.limit_amount

        remaining = limit - used
        over_budget = used > limit
        usage_pct = round((used / limit) * 100, 1) if limit > 0 else 0

        budget_list.append({
            'id': b.id,
            'category_name': b.category_name,
            'limit_amount': limit,
            'used_amount': used,
            'remaining': remaining,
            'over_budget': over_budget,
            'usage_percent': min(usage_pct, 100),
            'month_year': b.month_year,
        })

    context = {
        'total_budget': float(total_budget),
        'budget_list': budget_list,
    }
    return render(request, 'budget.html', context)


@login_required
def savings_view(request):
    user = request.user

    if request.method == 'POST':
        action = request.POST.get('action', 'create')

        if action == 'update_savings':
            # ─── Update saved amount on existing goal ───
            goal_id = request.POST.get('goal_id')
            new_saved = request.POST.get('saved_amount', 0)
            try:
                goal = SavingsGoal.objects.get(id=goal_id, user=user)
                goal.current_savings = Decimal(str(new_saved))
                goal.save()
                messages.success(request, f"Saved amount updated for '{goal.goal_name}'!")
            except SavingsGoal.DoesNotExist:
                messages.error(request, "Goal not found.")
            return redirect('savings')
        else:
            # ─── Create new goal ───
            SavingsGoal.objects.create(
                user=user,
                goal_name=request.POST.get('title'),
                target_amount=request.POST.get('target'),
                current_savings=request.POST.get('saved_amount', 0),
                deadline=request.POST.get('deadline')
            )
            messages.success(request, "New savings goal added! Time to start saving.")
            return redirect('savings')

    # ─── Compute goal progress for each goal ───
    goals_qs = SavingsGoal.objects.filter(user=user)
    total_goal_amount = goals_qs.aggregate(Sum('target_amount'))['target_amount__sum'] or 0
    today = date.today()

    goal_list = []
    for g in goals_qs:
        target = float(g.target_amount)
        saved = float(g.current_savings)
        remaining = max(target - saved, 0)
        progress_pct = round((saved / target) * 100, 1) if target > 0 else 0

        # Months remaining to deadline
        days_left = (g.deadline - today).days if g.deadline else None
        months_left = max(math.ceil(days_left / 30), 1) if days_left and days_left > 0 else None
        monthly_required = round(remaining / months_left, 2) if months_left and months_left > 0 else None

        # Expected completion month (based on average monthly savings)
        total_income = float(Income.objects.filter(user=user).aggregate(Sum('amount'))['amount__sum'] or 0)
        total_expense = float(Transaction.objects.filter(user=user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0)
        net_savings = total_income - total_expense
        # Estimate months of data for monthly average
        first_income = Income.objects.filter(user=user).order_by('date').first()
        if first_income and first_income.date:
            data_months = max((today - first_income.date).days / 30, 1)
        else:
            data_months = 1
        avg_monthly_savings = net_savings / data_months if data_months > 0 else 0

        if avg_monthly_savings > 0 and remaining > 0:
            months_needed = math.ceil(remaining / avg_monthly_savings)
            expected_date = today + timedelta(days=months_needed * 30)
            expected_month = expected_date.strftime('%b %Y')
        elif remaining <= 0:
            months_needed = 0
            expected_month = 'Completed! 🎉'
        else:
            months_needed = None
            expected_month = 'Need more savings data'

        goal_list.append({
            'id': g.id,
            'goal_name': g.goal_name,
            'target_amount': target,
            'current_savings': saved,
            'remaining_amount': remaining,
            'progress_percent': min(progress_pct, 100),
            'deadline': g.deadline,
            'days_left': days_left,
            'monthly_required': monthly_required,
            'expected_month': expected_month,
        })

    context = {
        'total_goal_amount': float(total_goal_amount),
        'goal_list': goal_list,
    }
    return render(request, 'savings.html', context)


# ─── ANALYTICS ───
@login_required
def analytics_view(request):
    user = request.user

    total_income = Income.objects.filter(user=user).aggregate(Sum('amount'))['amount__sum'] or 0
    total_expense = Transaction.objects.filter(user=user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0

    category_data = Transaction.objects.filter(user=user, t_type='Expense').values('category').annotate(total=Sum('amount'))
    labels = [item['category'] for item in category_data]
    values = [float(item['total']) for item in category_data]

    context = {
        'total_income': total_income,
        'total_expense': total_expense,
        'balance': total_income - total_expense,
        'labels': json.dumps(labels),
        'values': json.dumps(values),
    }
    return render(request, 'analytics.html', context)


# ─── AI ASSISTANT (Page + Chat API) ───
@login_required
def ai_assistant_view(request):
    user = request.user

    # 1. Get current month data
    latest_trans = Transaction.objects.filter(
        user=user, t_type='Expense'
    ).order_by('-date').first()

    if latest_trans:
        active_date = latest_trans.date
    else:
        active_date = timezone.now()

    curr_inc, curr_exp = DataService.get_monthly_totals(user, active_date)

    # 2. Previous month comparison
    last_month_date = active_date.replace(day=1) - timedelta(days=1)
    prev_inc, prev_exp = DataService.get_monthly_totals(user, last_month_date)

    # 3. ML Prediction
    ml_data = DataService.get_ml_data(user)
    prediction = FinancialPredictor(ml_data).predict_next_month()

    # 4. Category breakdown & persona
    cats = DataService.get_category_breakdown(user)
    food_total = sum(amount for cat, amount in cats.items() if "Food" in cat)
    miya_data = MiyaEngine.get_persona(curr_inc, curr_exp, prediction, food_total, prev_exp)

    # 5. Chat history
    chat_history = ChatMessage.objects.filter(user=user).order_by('-timestamp')[:50]
    chat_history = reversed(list(chat_history))  # Oldest first

    # 6. Proactive alerts
    alerts = MiyaEngine._get_proactive_alerts(user)

    # 7. Financial snapshot for sidebar
    snapshot = DataService.get_net_worth_snapshot(user)
    goals = DataService.get_savings_goal_progress(user)

    # 8. Budget status for sidebar
    budget_status = DataService.get_budget_vs_actual(user)

    context = {
        'miya': miya_data,
        'curr_inc': curr_inc,
        'curr_exp': curr_exp,
        'net_savings': curr_inc - curr_exp,
        'prev_inc': prev_inc,
        'prev_exp': prev_exp,
        'prediction': prediction,
        'savings_rate': int(((curr_inc - curr_exp) / curr_inc * 100)) if curr_inc > 0 else 0,
        'chat_history': chat_history,
        'alerts': alerts,
        'snapshot': snapshot,
        'goals': goals,
        'budget_status': budget_status,
    }
    return render(request, 'ai_assistant.html', context)


@login_required
def chat_api(request):
    """AJAX endpoint for the AI chat — processes messages and returns AI response."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    try:
        body = json.loads(request.body)
        user_message = body.get('message', '').strip()
    except (json.JSONDecodeError, AttributeError):
        user_message = request.POST.get('message', '').strip()

    if not user_message:
        return JsonResponse({'error': 'Empty message'}, status=400)

    # Get AI response
    result = MiyaEngine.chat(request.user, user_message)

    # Save to chat history
    ChatMessage.objects.create(
        user=request.user,
        message=user_message,
        response=result['response']
    )

    return JsonResponse({
        'response': result['response'],
        'alerts': result['alerts'],
    })


# ─── DASHBOARD ───
@login_required
def dashboard_view(request):
    user = request.user
    today = date.today()

    hist_expenses = DataService.get_ml_data(user)
    stats = DataService.get_user_summary(user)

    predictor = FinancialPredictor(hist_expenses)
    prediction = predictor.predict_next_month()

    ai_report = FinancialAdvisor.generate_report(stats, prediction)

    # ─── Compute goal progress for dashboard ───
    goals_qs = SavingsGoal.objects.filter(user=user)
    computed_goals = []
    for g in goals_qs:
        target = float(g.target_amount)
        saved = float(g.current_savings)
        remaining = max(target - saved, 0)
        progress_pct = round((saved / target) * 100, 1) if target > 0 else 0
        days_left = (g.deadline - today).days if g.deadline else None
        months_left = max(math.ceil(days_left / 30), 1) if days_left and days_left > 0 else None
        monthly_required = round(remaining / months_left, 2) if months_left and months_left > 0 else None

        computed_goals.append({
            'goal_name': g.goal_name,
            'target_amount': target,
            'current_savings': saved,
            'remaining_amount': remaining,
            'progress_percent': min(progress_pct, 100),
            'days_left': days_left,
            'monthly_required': monthly_required,
        })

    # ─── Compute budget usage for dashboard ───
    budgets = Budget.objects.filter(user=user)
    budget_list = []
    for b in budgets:
        limit = float(b.limit_amount)
        used = float(b.used_amount)

        remaining = limit - used
        over_budget = used > limit
        usage_pct = round((used / limit) * 100, 1) if limit > 0 else 0

        budget_list.append({
            'category_name': b.category_name,
            'limit_amount': limit,
            'used_amount': used,
            'remaining': remaining,
            'over_budget': over_budget,
            'usage_percent': min(usage_pct, 100),
            'month_year': b.month_year,
        })

    # ─── Proactive alert messages ───
    alert_messages = []
    for bg in budget_list:
        if bg['over_budget']:
            alert_messages.append(f"⚠️ {bg['category_name']} budget exceeded by ₹{abs(bg['remaining']):,.0f}!")
    for gl in computed_goals:
        if gl['days_left'] is not None and gl['days_left'] < 0 and gl['remaining_amount'] > 0:
            alert_messages.append(f"❌ Goal '{gl['goal_name']}' deadline has passed — ₹{gl['remaining_amount']:,.0f} short.")
        elif gl['days_left'] is not None and gl['days_left'] < 30 and gl['progress_percent'] < 80:
            alert_messages.append(f"⏰ Goal '{gl['goal_name']}' due in {gl['days_left']} days — only {gl['progress_percent']}% done.")

    # ─── SmartInsights integration (category predictions for Miya) ───
    category_predictions = None
    try:
        category_predictions = FinancialPredictor.predict_by_category(user)
    except Exception:
        pass

    context = {
        'total_income': stats['income'],
        'total_expense': stats['expense'],
        'balance': stats['income'] - stats['expense'],
        'savings_rate': stats['savings_rate'],
        'prediction': prediction,
        'ai_advice': ai_report,
        # Computed modules data
        'goals': computed_goals,
        'budget_list': budget_list,
        'alerts': alert_messages,
        'category_predictions': category_predictions,
    }
    return render(request, 'dashboard.html', context)


# ─── HEALTH REPORT ───
@login_required
def health_report_view(request):
    user = request.user

    health_score_data = None
    anomaly_alerts = []
    notification_count = 0

    try:
        from smart_insights.services.health_score import calculate_health_score
        health_score_data = calculate_health_score(user)
    except Exception:
        pass

    try:
        from smart_insights.services.anomaly_detector import detect_anomalies
        anomaly_alerts = detect_anomalies(user)
    except Exception:
        pass

    try:
        from smart_insights.services.notifications import generate_notifications, get_unread_notifications
        generate_notifications(user)
        notifs = get_unread_notifications(user)
        notification_count = len(notifs)
    except Exception:
        pass

    context = {
        'health_score': health_score_data,
        'anomaly_alerts': anomaly_alerts,
        'notification_count': notification_count,
    }
    return render(request, 'health_report.html', context)


# ─── ADMIN ───
@user_passes_test(lambda u: u.is_superuser, login_url='login')
def admin_dashboard(request):
    total_users = User.objects.count()
    t_inc = Income.objects.aggregate(Sum('amount'))['amount__sum'] or 0
    t_exp = Transaction.objects.filter(t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0
    total_goals = SavingsGoal.objects.count()
    total_budgets = Budget.objects.count()
    total_transactions = Transaction.objects.count()

    users_list = User.objects.all().order_by('-date_joined')

    # ─── Real category data for pie chart ───
    category_data = Transaction.objects.filter(t_type='Expense') \
        .values('category').annotate(total=Sum('amount')).order_by('-total')

    if category_data:
        labels = [item['category'] for item in category_data]
        values = [float(item['total']) for item in category_data]
    else:
        labels = ['No Data']
        values = [1]

    # All goals and budgets for admin view
    all_goals = SavingsGoal.objects.select_related('user').all()
    all_budgets = Budget.objects.select_related('user').all()

    recent_incomes = Income.objects.select_related('user').order_by('-id')[:10]
    recent_expenses = Transaction.objects.filter(t_type='Expense').select_related('user').order_by('-id')[:10]

    context = {
        'total_users': total_users,
        'total_income': t_inc,
        'total_expense': t_exp,
        't_inc': t_inc,
        't_exp': t_exp,
        'total_goals': total_goals,
        'total_budgets': total_budgets,
        'total_transactions': total_transactions,
        'users_list': users_list,
        'labels': json.dumps(labels),
        'values': json.dumps(values),
        'all_goals': all_goals,
        'all_budgets': all_budgets,
        'recent_incomes': recent_incomes,
        'recent_expenses': recent_expenses,
    }
    return render(request, 'admin_dashboard.html', context)


@user_passes_test(lambda u: u.is_superuser)
def delete_user(request, user_id):
    user_to_delete = get_object_or_404(User, id=user_id)
    if not user_to_delete.is_superuser:
        user_to_delete.delete()
    return redirect('admin_dashboard')


@user_passes_test(lambda u: u.is_superuser)
def admin_user_detail(request, user_id):
    target_user = get_object_or_404(User, id=user_id)

    user_income = Income.objects.filter(user=target_user).aggregate(Sum('amount'))['amount__sum'] or 0
    user_expense = Transaction.objects.filter(user=target_user, t_type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0
    balance = user_income - user_expense

    goals = SavingsGoal.objects.filter(user=target_user)

    category_data = Transaction.objects.filter(user=target_user, t_type='Expense') \
        .values('category').annotate(total=Sum('amount'))

    labels = [item['category'] for item in category_data]
    values = [float(item['total']) for item in category_data]

    context = {
        'target_user': target_user,
        'u_inc': user_income,
        'u_exp': user_expense,
        'balance': balance,
        'goals': goals,
        'labels': labels,
        'values': values,
    }
    return render(request, 'admin_user_detail.html', context)
