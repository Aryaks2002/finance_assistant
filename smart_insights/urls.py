from django.urls import path
from . import views

app_name = 'smart_insights'

urlpatterns = [
    path('health-score/', views.health_score_view, name='health_score'),
    path('budget-suggestions/', views.budget_suggestions_view, name='budget_suggestions'),
    path('anomalies/', views.anomalies_view, name='anomalies'),
    path('goal-predictions/', views.goal_predictions_view, name='goal_predictions'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('report/', views.report_download_view, name='report_download'),
    path('refresh/', views.refresh_insights_view, name='refresh_insights'),
]
