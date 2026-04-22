from django.db import models
from django.contrib.auth.models import User


class SuggestedBudget(models.Model):
    """Auto-generated budget suggestion per category using 50/30/20 rule."""
    METHOD_CHOICES = [
        ('50/30/20', '50/30/20 Rule'),
        ('average', 'Historical Average'),
    ]
    CATEGORY_TYPE_CHOICES = [
        ('need', 'Need'),
        ('want', 'Want'),
        ('saving', 'Saving'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.CharField(max_length=100)
    category_type = models.CharField(max_length=10, choices=CATEGORY_TYPE_CHOICES, default='want')
    suggested_amount = models.DecimalField(max_digits=10, decimal_places=2)
    avg_spending = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='50/30/20')
    month_year = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'category', 'month_year')

    def __str__(self):
        return f"{self.category} — ₹{self.suggested_amount} ({self.month_year})"


class AnomalyAlert(models.Model):
    """Detected spending anomaly when category expense >30% above average."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.CharField(max_length=100)
    current_amount = models.DecimalField(max_digits=10, decimal_places=2)
    average_amount = models.DecimalField(max_digits=10, decimal_places=2)
    deviation_percent = models.DecimalField(max_digits=6, decimal_places=1)
    month_year = models.CharField(max_length=20)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"⚠️ {self.category}: {self.deviation_percent}% above average"


class FinancialHealthScore(models.Model):
    """Composite financial health score 0–100."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    score = models.IntegerField()
    savings_component = models.DecimalField(max_digits=5, decimal_places=1)
    expense_component = models.DecimalField(max_digits=5, decimal_places=1)
    goal_component = models.DecimalField(max_digits=5, decimal_places=1)
    budget_component = models.DecimalField(max_digits=5, decimal_places=1)
    anomaly_component = models.DecimalField(max_digits=5, decimal_places=1)
    month_year = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'month_year')

    def __str__(self):
        return f"Health Score: {self.score}/100 ({self.month_year})"


class Notification(models.Model):
    """General notification/alert for the user."""
    TYPE_CHOICES = [
        ('spending_spike', 'Spending Spike'),
        ('low_savings', 'Low Savings'),
        ('goal_delay', 'Goal Delay'),
        ('budget_exceeded', 'Budget Exceeded'),
        ('anomaly', 'Anomaly Detected'),
        ('info', 'Information'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='info')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.notification_type}] {self.title}"
