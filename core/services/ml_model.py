import numpy as np
from sklearn.linear_model import LinearRegression
from django.db.models import Sum
from django.db.models.functions import TruncMonth


class FinancialPredictor:  # Must be exactly this name
    def __init__(self, historical_totals):
        self.data = historical_totals
        self.model = LinearRegression()

    def predict_next_month(self):
        """Predicts the next month's spending based on history."""
        if len(self.data) < 3:
            return None 

        X = np.array(range(len(self.data))).reshape(-1, 1)
        y = np.array(self.data)

        self.model.fit(X, y)
        
        next_month_index = np.array([[len(self.data)]])
        prediction = self.model.predict(next_month_index)
        
        return round(float(prediction[0]), 2)

    # ─── New: Per-Category Prediction ───

    @staticmethod
    def predict_by_category(user):
        """
        Predicts next month's expense per category using Linear Regression.
        Returns dict: {
            'predictions': {category: predicted_amount},
            'increasing': [list of categories expected to increase],
            'decreasing': [list of categories expected to decrease],
        }
        """
        from core.models import Transaction  # Avoid circular imports

        # Get monthly totals per category
        category_data = (
            Transaction.objects.filter(user=user, t_type='Expense')
            .annotate(month=TruncMonth('date'))
            .values('month', 'category')
            .annotate(total=Sum('amount'))
            .order_by('category', 'month')
        )

        # Group by category
        categories = {}
        for item in category_data:
            cat = item['category']
            if cat not in categories:
                categories[cat] = []
            categories[cat].append({
                'month': item['month'],
                'total': float(item['total']),
            })

        predictions = {}
        increasing = []
        decreasing = []

        for cat, monthly_data in categories.items():
            if len(monthly_data) < 2:
                # Not enough data — use last known value
                predictions[cat] = round(monthly_data[-1]['total'], 2)
                continue

            X = np.array(range(len(monthly_data))).reshape(-1, 1)
            y = np.array([m['total'] for m in monthly_data])

            model = LinearRegression()
            model.fit(X, y)

            next_idx = np.array([[len(monthly_data)]])
            pred = float(model.predict(next_idx)[0])
            pred = max(pred, 0)  # No negative predictions
            predictions[cat] = round(pred, 2)

            # Compare prediction to last month's actual
            last_actual = monthly_data[-1]['total']
            if pred > last_actual * 1.05:  # >5% increase
                increasing.append(cat)
            elif pred < last_actual * 0.95:  # >5% decrease
                decreasing.append(cat)

        return {
            'predictions': predictions,
            'increasing': increasing,
            'decreasing': decreasing,
        }