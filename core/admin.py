from django.contrib import admin
from .models import Income, Transaction, Budget, SavingsGoal, ChatMessage, Expense


@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'amount', 'category', 'date')
    list_filter = ('category', 'date')
    search_fields = ('title', 'user__username')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'amount', 'category', 't_type', 'date')
    list_filter = ('t_type', 'category', 'date')
    search_fields = ('title', 'user__username')


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ('user', 'category_name', 'limit_amount', 'month_year')
    list_filter = ('month_year',)
    search_fields = ('category_name', 'user__username')


@admin.register(SavingsGoal)
class SavingsGoalAdmin(admin.ModelAdmin):
    list_display = ('user', 'goal_name', 'target_amount', 'current_savings', 'deadline')
    search_fields = ('goal_name', 'user__username')


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('user', 'message', 'timestamp')
    list_filter = ('timestamp',)
    search_fields = ('user__username', 'message')


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'amount', 'category', 'date')
    list_filter = ('category', 'date')
    search_fields = ('title', 'user__username')
