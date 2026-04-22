"""
URL configuration for finance_config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from core import views # Import your local core views folder

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('income/', views.income_view, name='income'),
    path('expense/', views.expense_view, name='expense'), 
    path('budget/', views.budget_view, name='budget'),
    path('savings/', views.savings_view, name='savings'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('ai-buddy/', views.ai_assistant_view, name='ai_assistant'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('health-report/', views.health_report_view, name='health_report'),
    path('contact/', views.contact_view, name='contact'),
    path('reset-password/', views.manual_password_reset, name='password_reset_simple'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
    path('admin-dashboard/user/<int:user_id>/', views.admin_user_detail, name='admin_user_detail'),
    path('api/chat/', views.chat_api, name='chat_api'),
    path('api/smart-insights/', include('smart_insights.urls')),
]