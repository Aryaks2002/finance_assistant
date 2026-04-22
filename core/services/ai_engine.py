import re
from .data_service import DataService


class FinancialAdvisor:
    """Used by the Dashboard — generates the 5-point report. UNCHANGED."""

    @staticmethod
    def generate_report(data, prediction):
        report = []
        rate = data.get('savings_rate', 0)

        report.append(f"Savings Rate: {rate}%")
        if data.get('expense', 0) > data.get('income', 0):
            report.append("⚠️ Alert: Expenses are higher than income!")

        if prediction:
            report.append(f"Predicted Next Month: ₹{prediction}")

        return report


class MiyaEngine:
    """
    Smart AI finance advisor with intent classification, data-driven responses,
    proactive risk alerts, what-if scenario support, and SmartInsights integration.
    """

    # ─── Intent Patterns ───
    INTENTS = {
        'spending_query': [
            r'how much.*(spend|spent|expense)',
            r'what.*(spend|spent|expense)',
            r'spending.*(on|for|in)',
            r'total.*expense',
            r'expense.*total',
        ],
        'income_query': [
            r'how much.*(earn|income|made|salary)',
            r'what.*income',
            r'total.*income',
            r'income.*total',
            r'my.*salary',
        ],
        'savings_check': [
            r'savings?\s*(goal|target|progress|rate)',
            r'am i.*on track',
            r'how.*saving',
            r'(goal|target).*progress',
            r'savings?\s*rate',
            r'how much.*saved',
        ],
        'budget_check': [
            r'budget',
            r'over.*budget',
            r'under.*budget',
            r'am i.*budget',
            r'budget.*limit',
        ],
        'what_if': [
            r'what if',
            r'what.*happen.*if',
            r'if i.*(cut|reduce|stop|save|spend less)',
            r'how much.*save.*if',
            r'simulate',
        ],
        'trend': [
            r'trend',
            r'over time',
            r'month.*over.*month',
            r'pattern',
            r'history',
            r'last.*months',
        ],
        'risk_check': [
            r'warn',
            r'risk',
            r'alert',
            r'problem',
            r'issue',
            r'concern',
            r'danger',
            r'flag',
        ],
        'net_worth': [
            r'net.*worth',
            r'total.*balance',
            r'overall.*finance',
            r'how.*doing.*overall',
            r'financial.*health',
        ],
        'top_expense': [
            r'biggest.*expense',
            r'largest.*expense',
            r'top.*expense',
            r'most.*spent',
            r'highest.*transaction',
        ],
        # ─── New SmartInsights Intents ───
        'health_score': [
            r'health.*score',
            r'financial.*score',
            r'my.*score',
            r'how.*health',
            r'score.*out.*of',
            r'rate.*my.*finance',
        ],
        'budget_suggestion': [
            r'suggest.*budget',
            r'budget.*suggest',
            r'recommend.*budget',
            r'how much.*should.*spend',
            r'50.*30.*20',
            r'smart.*budget',
            r'auto.*budget',
        ],
        'anomaly': [
            r'anomal',
            r'unusual.*spend',
            r'spend.*spike',
            r'abnormal',
            r'weird.*spend',
            r'overspend',
        ],
        'goal_prediction': [
            r'when.*reach.*goal',
            r'goal.*predict',
            r'how.*long.*goal',
            r'months.*needed',
            r'goal.*completion',
            r'will i.*reach',
        ],
        'report': [
            r'report',
            r'pdf',
            r'download.*report',
            r'generate.*report',
            r'export',
            r'summary.*report',
        ],
        'notification': [
            r'notification',
            r'notif',
            r'any.*alert',
            r'unread',
            r'what.*miss',
        ],
        'category_analysis': [
            r'category.*analysis',
            r'break.*down.*category',
            r'category.*wise',
            r'which.*category',
            r'category.*detail',
            r'analyse.*category',
            r'analyze.*category',
        ],
        'greeting': [
            r'^(hi|hello|hey|sup|yo|good morning|good evening)',
        ],
    }

    @staticmethod
    def classify_intent(message):
        """Classify user message into an intent using pattern matching."""
        msg = message.lower().strip()
        for intent, patterns in MiyaEngine.INTENTS.items():
            for pattern in patterns:
                if re.search(pattern, msg):
                    return intent
        return 'general'

    @staticmethod
    def extract_category(message):
        """Try to extract a category name from the message."""
        known_cats = ['food', 'travel', 'bills', 'entertainment', 'other',
                      'rent', 'shopping', 'transport', 'canteen', 'dining']
        msg = message.lower()
        for cat in known_cats:
            if cat in msg:
                return cat.capitalize()
        return None

    @staticmethod
    def extract_percentage(message):
        """Extract a percentage number from the message."""
        match = re.search(r'(\d+)\s*%', message)
        if match:
            return int(match.group(1))
        # Try words like "half" or "20 percent"
        match = re.search(r'(\d+)\s*percent', message.lower())
        if match:
            return int(match.group(1))
        if 'half' in message.lower():
            return 50
        return None

    @staticmethod
    def chat(user, message):
        """
        Main entry point — processes a user message and returns an AI response.
        Returns dict with 'response' (str) and 'alerts' (list of str).
        """
        intent = MiyaEngine.classify_intent(message)
        alerts = MiyaEngine._get_proactive_alerts(user)

        try:
            if intent == 'spending_query':
                response = MiyaEngine._handle_spending(user, message)
            elif intent == 'income_query':
                response = MiyaEngine._handle_income(user, message)
            elif intent == 'savings_check':
                response = MiyaEngine._handle_savings(user)
            elif intent == 'budget_check':
                response = MiyaEngine._handle_budget(user)
            elif intent == 'what_if':
                response = MiyaEngine._handle_what_if(user, message)
            elif intent == 'trend':
                response = MiyaEngine._handle_trend(user)
            elif intent == 'risk_check':
                response = MiyaEngine._handle_risks(user)
            elif intent == 'net_worth':
                response = MiyaEngine._handle_net_worth(user)
            elif intent == 'top_expense':
                response = MiyaEngine._handle_top_expenses(user)
            # ─── New SmartInsights Handlers ───
            elif intent == 'health_score':
                response = MiyaEngine._handle_health_score(user)
            elif intent == 'budget_suggestion':
                response = MiyaEngine._handle_budget_suggestion(user)
            elif intent == 'anomaly':
                response = MiyaEngine._handle_anomaly(user)
            elif intent == 'goal_prediction':
                response = MiyaEngine._handle_goal_prediction(user)
            elif intent == 'report':
                response = MiyaEngine._handle_report(user)
            elif intent == 'notification':
                response = MiyaEngine._handle_notification(user)
            elif intent == 'category_analysis':
                response = MiyaEngine._handle_category_analysis(user)
            elif intent == 'greeting':
                response = MiyaEngine._handle_greeting(user)
            else:
                response = MiyaEngine._handle_general(user)
        except Exception:
            response = "I ran into a hiccup pulling your data. Try asking in a slightly different way, or check back once you've logged some transactions!"

        return {
            'response': response,
            'alerts': alerts,
        }

    # ─── Legacy method for AI assistant page (backward-compatible) ───

    @staticmethod
    def get_persona(income, expense, prediction=None, food_percent=0, prev_exp=0):
        """Generates emotional status and detailed advice (used by AI assistant page)."""
        savings = income - expense
        rate = (savings / income * 100) if income > 0 else 0

        if expense > income:
            status, img, color = "Sad", "sad.png", "danger"
            msg = "Your expenses are higher than your income."
        elif rate < 10:
            status, img, color = "Warning", "warning.png", "warning"
            msg = "Your savings rate is a bit low this month."
        else:
            status, img, color = "Excellent", "happy.png", "success"
            msg = "Great job on your savings!"

        advice = []
        if food_percent > 30:
            advice.append("Your food expenses are over 30% of income. Consider meal-prepping to save more.")
        if prev_exp > 0:
            change = ((expense - prev_exp) / prev_exp) * 100
            if change > 20:
                advice.append(f"Spending jumped {int(change)}% from last month — review your recent transactions.")
            elif change < -10:
                advice.append(f"Nice! You spent {int(abs(change))}% less than last month.")
        if not advice:
            advice.append("Keep tracking your daily expenses to stay on top of your finances!")

        return {
            'status': status, 'image': img, 'color': color,
            'message': msg, 'rate': round(rate, 1),
            'advice': advice,
        }

    # ─── Original Intent Handlers ───

    @staticmethod
    def _handle_spending(user, message):
        category = MiyaEngine.extract_category(message)
        if category:
            data = DataService.get_spending_by_category(user, category, months=1)
            if data:
                total = sum(data.values())
                # Enhanced: add suggestion
                suggestion = MiyaEngine._get_category_suggestion(category, total, user)
                base = (
                    f"You've spent ₹{total:,.0f} on {category} this month. "
                    f"That's across {len(data)} sub-categories in your records."
                )
                return base + suggestion
            else:
                return f"I don't see any {category} expenses this month. Either you're being really disciplined, or the data hasn't been logged yet!"
        else:
            snapshot = DataService.get_net_worth_snapshot(user)
            cats = DataService.get_category_breakdown(user)
            top_cat = max(cats, key=cats.get) if cats else "N/A"
            top_pct = round(cats.get(top_cat, 0), 1) if cats else 0

            # Enhanced: add category deep analysis
            parts = [
                f"Your total expenses are ₹{snapshot['total_expense']:,.0f}. "
                f"Your biggest spending category is {top_cat} at {top_pct}% of total spending."
            ]

            if len(cats) > 1:
                parts.append("\n\n📊 **Category Breakdown:**")
                sorted_cats = sorted(cats.items(), key=lambda x: x[1], reverse=True)
                for cat_name, pct in sorted_cats[:5]:
                    parts.append(f"  • {cat_name}: {pct:.1f}%")

            return "\n".join(parts)

    @staticmethod
    def _get_category_suggestion(category, total, user):
        """Generate a contextual suggestion for category spending."""
        snapshot = DataService.get_net_worth_snapshot(user)
        income = snapshot['total_income']
        if income <= 0:
            return ""

        pct_of_income = (total / income) * 100
        if pct_of_income > 30:
            return f"\n\n💡 This is {pct_of_income:.1f}% of your total income — quite high. Consider setting a budget limit for {category}."
        elif pct_of_income > 15:
            return f"\n\n💡 This is {pct_of_income:.1f}% of your income — worth keeping an eye on."
        return ""

    @staticmethod
    def _handle_income(user, message):
        snapshot = DataService.get_net_worth_snapshot(user)
        trend = DataService.get_monthly_income_expense_trend(user, months=3)

        recent_incomes = [m['income'] for m in trend if m['income'] > 0]
        if recent_incomes:
            avg_inc = sum(recent_incomes) / len(recent_incomes)
            return f"Your total recorded income is ₹{snapshot['total_income']:,.0f}. " \
                   f"Over the last few months, you've averaged about ₹{avg_inc:,.0f}/month."
        else:
            return f"Your total recorded income is ₹{snapshot['total_income']:,.0f}. " \
                   f"I don't have enough monthly data yet to show a trend."

    @staticmethod
    def _handle_savings(user):
        goals = DataService.get_savings_goal_progress(user)
        if not goals:
            snapshot = DataService.get_net_worth_snapshot(user)
            rate = round((snapshot['net_worth'] / snapshot['total_income'] * 100), 1) if snapshot['total_income'] > 0 else 0
            return f"You don't have any savings goals set up yet. Your overall savings rate is {rate}%. " \
                   f"Head to the Savings page to set a goal and I'll track your progress!"

        parts = []
        for g in goals:
            status = "✅ on track" if g['on_track'] else "⚠️ falling behind"
            parts.append(
                f"**{g['name']}**: ₹{g['current']:,.0f} of ₹{g['target']:,.0f} "
                f"({g['percent']}% done, {g['days_left']} days left) — {status}"
            )
            if g['daily_needed'] and not g['on_track']:
                parts.append(
                    f"  → You'd need to save ₹{g['daily_needed']:,.0f}/day to hit this goal on time."
                )

        return "Here's your savings goal progress:\n" + "\n".join(parts)

    @staticmethod
    def _handle_budget(user):
        budget_data = DataService.get_budget_vs_actual(user)
        if not budget_data:
            return "You haven't set any budgets yet. Go to the Budget page to set spending limits — I'll let you know when you're close to breaking them!"

        over = [b for b in budget_data if b['over_budget']]
        under = [b for b in budget_data if not b['over_budget']]

        parts = []
        if over:
            for b in over:
                parts.append(
                    f"⚠️ **{b['category']}**: ₹{b['actual']:,.0f} spent vs ₹{b['limit']:,.0f} limit "
                    f"({b['percent_used']}% used — over by ₹{abs(b['remaining']):,.0f})"
                )
        if under:
            safe_count = len(under)
            parts.append(f"✅ {safe_count} budget{'s' if safe_count > 1 else ''} still within limits.")

        # Check for streaks
        streaks = DataService.get_budget_miss_streak(user)
        if streaks:
            for s in streaks:
                parts.append(
                    f"🚨 **{s['category']}** has been over budget for {s['streak']} consecutive months! "
                    f"This is a pattern worth addressing."
                )

        return "\n".join(parts)

    @staticmethod
    def _handle_what_if(user, message):
        category = MiyaEngine.extract_category(message)
        pct = MiyaEngine.extract_percentage(message)

        if not category:
            # Try using top spending category
            cats = DataService.get_category_breakdown(user)
            if cats:
                category = max(cats, key=cats.get)
            else:
                return "Tell me which category you'd like to cut and by how much — e.g., 'What if I cut Food by 30%?'"

        if not pct:
            pct = 20  # Default to 20% reduction

        result = DataService.get_what_if_savings(user, category, pct)

        if result['current_spending'] == 0:
            return f"I don't have enough {category} spending data to run this simulation. Log a few more transactions and try again!"

        return (
            f"If you reduce **{result['category']}** spending by {result['reduction_percent']}%, "
            f"you'd save ₹{result['monthly_savings']:,.0f}/month (₹{result['yearly_savings']:,.0f}/year). "
            f"Your current {result['category']} spending is ₹{result['current_spending']:,.0f}/month."
        )

    @staticmethod
    def _handle_trend(user):
        trend = DataService.get_monthly_income_expense_trend(user, months=6)
        active_months = [m for m in trend if m['income'] > 0 or m['expense'] > 0]

        if len(active_months) < 2:
            return "I need at least 2 months of data to show a trend. Keep logging your transactions!"

        parts = ["Here's your recent financial trend:"]
        for m in active_months:
            emoji = "📈" if m['savings'] >= 0 else "📉"
            parts.append(
                f"{emoji} **{m['month']}**: Income ₹{m['income']:,.0f} | "
                f"Expense ₹{m['expense']:,.0f} | Savings ₹{m['savings']:,.0f}"
            )

        # Add insight
        expenses = [m['expense'] for m in active_months if m['expense'] > 0]
        if len(expenses) >= 2:
            if expenses[-1] > expenses[-2]:
                pct = round(((expenses[-1] - expenses[-2]) / expenses[-2]) * 100, 1) if expenses[-2] > 0 else 0
                parts.append(f"\n⚠️ Your spending increased by {pct}% in the most recent month.")
            else:
                pct = round(((expenses[-2] - expenses[-1]) / expenses[-2]) * 100, 1) if expenses[-2] > 0 else 0
                parts.append(f"\n✅ Your spending decreased by {pct}% — nice work!")

        # Enhanced: Add monthly trend suggestions
        if len(expenses) >= 3:
            avg = sum(expenses) / len(expenses)
            latest = expenses[-1]
            if latest > avg * 1.2:
                parts.append(f"\n💡 **Suggestion:** Your latest spending is {((latest - avg) / avg * 100):.0f}% above your average. Consider reviewing discretionary spending.")
            elif latest < avg * 0.8:
                parts.append(f"\n🌟 **Great trend!** Your spending is {((avg - latest) / avg * 100):.0f}% below average. Keep up the good habits!")

        return "\n".join(parts)

    @staticmethod
    def _handle_risks(user):
        alerts = MiyaEngine._get_proactive_alerts(user)
        if not alerts:
            return "Looking good! 🎉 No major risks detected right now. Your finances appear stable. Keep it up!"

        return "Here are the risks I've flagged:\n" + "\n".join(f"• {a}" for a in alerts)

    @staticmethod
    def _handle_net_worth(user):
        snapshot = DataService.get_net_worth_snapshot(user)
        rate = round((snapshot['net_worth'] / snapshot['total_income'] * 100), 1) if snapshot['total_income'] > 0 else 0

        if snapshot['net_worth'] >= 0:
            return (
                f"Your net position is **₹{snapshot['net_worth']:,.0f}** "
                f"(₹{snapshot['total_income']:,.0f} earned − ₹{snapshot['total_expense']:,.0f} spent). "
                f"You've retained {rate}% of your total income. "
                f"{'Solid!' if rate > 20 else 'There is room to improve your savings rate.'}"
            )
        else:
            return (
                f"Heads up — your total expenses (₹{snapshot['total_expense']:,.0f}) "
                f"exceed your total income (₹{snapshot['total_income']:,.0f}) by "
                f"₹{abs(snapshot['net_worth']):,.0f}. Let's work on bringing this back to positive!"
            )

    @staticmethod
    def _handle_top_expenses(user):
        top = DataService.get_top_expenses(user, limit=5)
        if not top:
            return "No expenses recorded yet. Once you start logging, I'll highlight your biggest transactions!"

        parts = ["Here are your biggest expenses:"]
        for i, t in enumerate(top, 1):
            parts.append(f"{i}. **{t['title']}** — ₹{t['amount']:,.0f} ({t['category']}, {t['date']})")

        return "\n".join(parts)

    @staticmethod
    def _handle_greeting(user):
        name = user.first_name or user.username
        snapshot = DataService.get_net_worth_snapshot(user)
        if snapshot['total_income'] > 0:
            rate = round((snapshot['net_worth'] / snapshot['total_income'] * 100), 1)
            return (
                f"Hey {name}! 👋 Your current balance stands at ₹{snapshot['net_worth']:,.0f} "
                f"with a {rate}% savings rate. Ask me anything about your finances!"
            )
        return f"Hey {name}! 👋 I'm Miya, your finance buddy. Start by logging some income and expenses, and I'll help you make sense of it all!"

    @staticmethod
    def _handle_general(user):
        """Fallback — give a quick financial summary with any proactive alerts."""
        snapshot = DataService.get_net_worth_snapshot(user)
        cats = DataService.get_category_breakdown(user)

        if snapshot['total_income'] == 0 and snapshot['total_expense'] == 0:
            return "I don't have any financial data for you yet. Log some income and expenses, and I'll start giving you personalized insights!"

        top_cat = max(cats, key=cats.get) if cats else "N/A"
        rate = round((snapshot['net_worth'] / snapshot['total_income'] * 100), 1) if snapshot['total_income'] > 0 else 0

        tips = [
            f"Your net balance is ₹{snapshot['net_worth']:,.0f} with a savings rate of {rate}%.",
            f"Top spending category: {top_cat}.",
        ]

        return " ".join(tips) + " Ask me about your budget, savings goals, trends, health score, anomalies, or try a 'what if' scenario!"

    # ─── New SmartInsights Handlers ───

    @staticmethod
    def _handle_health_score(user):
        """Handle financial health score queries."""
        try:
            from smart_insights.services.health_score import calculate_health_score
            result = calculate_health_score(user)

            emoji = "🟢" if result['score'] >= 70 else "🟡" if result['score'] >= 40 else "🔴"

            parts = [
                f"{emoji} Your Financial Health Score is **{result['score']}/100** — {result['label']}!",
                "",
                "**Score Breakdown:**",
                f"  💰 Savings Rate: {result['savings_component']}/25",
                f"  📊 Expense Ratio: {result['expense_component']}/25",
                f"  🎯 Goal Progress: {result['goal_component']}/20",
                f"  📋 Budget Adherence: {result['budget_component']}/15",
                f"  🔍 Anomaly Score: {result['anomaly_component']}/15",
            ]

            # Add improvement suggestions
            min_component = min(
                ('Savings Rate', result['savings_component'], 25),
                ('Expense Ratio', result['expense_component'], 25),
                ('Goal Progress', result['goal_component'], 20),
                ('Budget Adherence', result['budget_component'], 15),
                key=lambda x: x[1] / x[2]
            )
            parts.append(f"\n💡 **Tip:** Focus on improving your {min_component[0]} to boost your score the most.")

            return "\n".join(parts)
        except Exception:
            return "I couldn't calculate your health score right now. Make sure you have some income and expense data logged."

    @staticmethod
    def _handle_budget_suggestion(user):
        """Handle budget suggestion queries."""
        try:
            from smart_insights.services.budget_engine import generate_budget_suggestions
            suggestions = generate_budget_suggestions(user)

            if not suggestions:
                return "I need at least some spending history to suggest budgets. Log a few months of expenses first!"

            parts = ["📋 **Smart Budget Suggestions** (based on 50/30/20 rule):\n"]

            needs = [s for s in suggestions if s['category_type'] == 'need']
            wants = [s for s in suggestions if s['category_type'] == 'want']

            if needs:
                parts.append("**Needs (50% of income):**")
                for s in needs:
                    diff = s['suggested_amount'] - s['avg_spending']
                    indicator = "✅" if diff >= 0 else "⚠️"
                    parts.append(f"  {indicator} {s['category']}: Budget ₹{s['suggested_amount']:,.0f} (Avg spending: ₹{s['avg_spending']:,.0f})")

            if wants:
                parts.append("\n**Wants (30% of income):**")
                for s in wants:
                    diff = s['suggested_amount'] - s['avg_spending']
                    indicator = "✅" if diff >= 0 else "⚠️"
                    parts.append(f"  {indicator} {s['category']}: Budget ₹{s['suggested_amount']:,.0f} (Avg spending: ₹{s['avg_spending']:,.0f})")

            parts.append("\n💡 Categories marked ⚠️ are currently exceeding the suggested budget.")

            return "\n".join(parts)
        except Exception:
            return "I couldn't generate budget suggestions right now. Try again after logging more transactions."

    @staticmethod
    def _handle_anomaly(user):
        """Handle anomaly detection queries."""
        try:
            from smart_insights.services.anomaly_detector import detect_anomalies
            anomalies = detect_anomalies(user)

            if not anomalies:
                return "✅ No spending anomalies detected! Your spending patterns look consistent across categories."

            parts = ["🔍 **Spending Anomalies Detected:**\n"]
            for a in anomalies:
                parts.append(
                    f"⚠️ **{a['category']}**: ₹{a['current_amount']:,.0f} this month "
                    f"(avg: ₹{a['average_amount']:,.0f}) — **{a['deviation_percent']}% above average**"
                )

            parts.append(f"\n💡 {len(anomalies)} categor{'y' if len(anomalies) == 1 else 'ies'} show unusual spending. Review your recent transactions in these areas.")

            return "\n".join(parts)
        except Exception:
            return "I couldn't check for anomalies right now. Make sure you have at least 2 months of spending data."

    @staticmethod
    def _handle_goal_prediction(user):
        """Handle goal prediction queries."""
        try:
            from smart_insights.services.goal_predictor import predict_goal_completion
            predictions = predict_goal_completion(user)

            if not predictions:
                return "You don't have any savings goals set. Visit the Savings page to create one, and I'll predict when you'll reach it!"

            parts = ["🎯 **Goal Completion Predictions:**\n"]
            for p in predictions:
                if p['status'] == 'completed':
                    parts.append(f"✅ **{p['goal_name']}** — Goal reached! 🎉")
                else:
                    status_icon = "✅" if p['on_track'] else "⚠️"
                    parts.append(
                        f"{status_icon} **{p['goal_name']}**: ₹{p['current']:,.0f} / ₹{p['target']:,.0f}"
                    )
                    if p['months_needed']:
                        parts.append(f"  📅 Expected completion: {p['expected_date']} ({p['months_needed']} months)")
                    if p.get('deadline'):
                        parts.append(f"  ⏰ Deadline: {p['deadline']}")
                    if p.get('warning'):
                        parts.append(f"  ⚠️ {p['warning']}")

            return "\n".join(parts)
        except Exception:
            return "I couldn't calculate goal predictions right now. Try again later."

    @staticmethod
    def _handle_report(user):
        """Handle report generation queries."""
        return (
            "📄 I can generate a detailed PDF financial report for you!\n\n"
            "To download your report, click this link or visit:\n"
            "**`/api/smart-insights/report/`**\n\n"
            "The report includes:\n"
            "  • Income & expense summary\n"
            "  • Category-wise breakdown\n"
            "  • Financial health score\n"
            "  • Savings goals progress\n"
            "  • Anomaly alerts"
        )

    @staticmethod
    def _handle_notification(user):
        """Handle notification queries."""
        try:
            from smart_insights.services.notifications import generate_notifications, get_unread_notifications
            generate_notifications(user)
            notifs = get_unread_notifications(user)

            if not notifs:
                return "🔔 All caught up! No unread notifications."

            parts = [f"🔔 **You have {len(notifs)} unread notification{'s' if len(notifs) > 1 else ''}:**\n"]
            for n in notifs:
                type_emoji = {
                    'spending_spike': '📈',
                    'low_savings': '💰',
                    'goal_delay': '⏰',
                    'budget_exceeded': '📋',
                    'anomaly': '🔍',
                    'info': 'ℹ️',
                }.get(n['notification_type'], '📌')
                parts.append(f"{type_emoji} **{n['title']}**\n   {n['message']}")

            return "\n".join(parts)
        except Exception:
            return "I couldn't fetch your notifications right now. Try again later."

    @staticmethod
    def _handle_category_analysis(user):
        """Handle deep category analysis queries."""
        cats = DataService.get_category_breakdown(user)
        if not cats:
            return "No expense data available for category analysis. Start logging expenses to get insights!"

        snapshot = DataService.get_net_worth_snapshot(user)
        total_expense = snapshot['total_expense']

        parts = ["📊 **Category-Level Deep Analysis:**\n"]
        sorted_cats = sorted(cats.items(), key=lambda x: x[1], reverse=True)

        for cat_name, pct in sorted_cats:
            amount = total_expense * (pct / 100)
            emoji = "🔴" if pct > 30 else "🟡" if pct > 15 else "🟢"
            parts.append(f"{emoji} **{cat_name}**: {pct:.1f}% (₹{amount:,.0f})")

        # Add suggestions
        top_cat = sorted_cats[0]
        if top_cat[1] > 30:
            parts.append(f"\n💡 **{top_cat[0]}** accounts for over 30% of your spending. Consider setting a strict budget for this category.")

        if len(sorted_cats) <= 2:
            parts.append("\n💡 Your spending is concentrated in very few categories. Diversifying can help balance your finances.")

        return "\n".join(parts)

    # ─── Proactive Alerts Engine ───

    @staticmethod
    def _get_proactive_alerts(user):
        """Generates proactive alert messages based on the user's financial data."""
        alerts = []

        try:
            # 1. Budget Miss Streak (2+ months)
            streaks = DataService.get_budget_miss_streak(user)
            for s in streaks:
                alerts.append(
                    f"🚨 You've exceeded your **{s['category']}** budget for "
                    f"{s['streak']} consecutive months. Time to revisit this limit or adjust spending."
                )

            # 2. Expenses > Income
            snapshot = DataService.get_net_worth_snapshot(user)
            trend = DataService.get_monthly_income_expense_trend(user, months=2)
            recent = [m for m in trend if m['expense'] > 0]
            if recent:
                latest = recent[-1]
                if latest['expense'] > latest['income'] and latest['income'] > 0:
                    alerts.append(
                        f"⚠️ Last month you spent ₹{latest['expense']:,.0f} against "
                        f"₹{latest['income']:,.0f} income — you're in the red!"
                    )

            # 3. Savings Goals at Risk
            goals = DataService.get_savings_goal_progress(user)
            for g in goals:
                if not g['on_track'] and g['days_left'] is not None and g['days_left'] > 0:
                    alerts.append(
                        f"⏰ Your **{g['name']}** goal is behind schedule — "
                        f"you need ₹{g['remaining']:,.0f} more in {g['days_left']} days."
                    )
                elif g['days_left'] is not None and g['days_left'] <= 0 and g['remaining'] > 0:
                    alerts.append(
                        f"❌ Your **{g['name']}** goal deadline has passed and you're "
                        f"₹{g['remaining']:,.0f} short of the target."
                    )

            # 4. Unusual Transactions
            unusual = DataService.get_unusual_transactions(user, threshold=2.5)
            if unusual:
                top = unusual[0]
                alerts.append(
                    f"👀 Unusual transaction detected: **{top['title']}** for ₹{top['amount']:,.0f} "
                    f"({top['category']}) — that's {top['times_above_avg']}× your average for this category."
                )

            # 5. NEW: Anomaly alerts from SmartInsights
            try:
                from smart_insights.services.anomaly_detector import detect_anomalies
                anomalies = detect_anomalies(user)
                for a in anomalies[:2]:  # Limit to 2 anomaly alerts
                    alerts.append(
                        f"📈 Spending spike in **{a['category']}**: ₹{a['current_amount']:,.0f} "
                        f"this month ({a['deviation_percent']}% above average)."
                    )
            except Exception:
                pass

        except Exception:
            pass  # Alerts should never crash the system

        return alerts