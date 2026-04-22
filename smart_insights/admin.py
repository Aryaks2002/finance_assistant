from django.contrib import admin
from .models import SuggestedBudget, AnomalyAlert, FinancialHealthScore, Notification


@admin.register(SuggestedBudget)
class SuggestedBudgetAdmin(admin.ModelAdmin):
    list_display = ('user', 'category', 'category_type', 'suggested_amount', 'avg_spending', 'month_year')
    list_filter = ('category_type', 'method', 'month_year')
    search_fields = ('category', 'user__username')


@admin.register(AnomalyAlert)
class AnomalyAlertAdmin(admin.ModelAdmin):
    list_display = ('user', 'category', 'current_amount', 'average_amount', 'deviation_percent', 'is_read', 'month_year')
    list_filter = ('is_read', 'month_year')
    search_fields = ('category', 'user__username')


@admin.register(FinancialHealthScore)
class FinancialHealthScoreAdmin(admin.ModelAdmin):
    list_display = ('user', 'score', 'savings_component', 'expense_component', 'goal_component', 'budget_component', 'anomaly_component', 'month_year')
    list_filter = ('month_year',)
    search_fields = ('user__username',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'notification_type', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read')
    search_fields = ('title', 'message', 'user__username')
