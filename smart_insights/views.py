from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from .services.budget_engine import generate_budget_suggestions
from .services.anomaly_detector import detect_anomalies
from .services.health_score import calculate_health_score
from .services.goal_predictor import predict_goal_completion
from .services.notifications import generate_notifications, get_unread_notifications
from .services.report_generator import generate_report_pdf


@login_required
def health_score_view(request):
    """GET — returns current financial health score."""
    try:
        result = calculate_health_score(request.user)
        return JsonResponse({'status': 'ok', 'data': result})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@login_required
def budget_suggestions_view(request):
    """GET — returns auto-generated budget suggestions."""
    try:
        suggestions = generate_budget_suggestions(request.user)
        return JsonResponse({'status': 'ok', 'data': suggestions})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@login_required
def anomalies_view(request):
    """GET — returns detected anomalies."""
    try:
        anomalies = detect_anomalies(request.user)
        return JsonResponse({'status': 'ok', 'data': anomalies})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@login_required
def goal_predictions_view(request):
    """GET — returns goal completion predictions."""
    try:
        predictions = predict_goal_completion(request.user)
        return JsonResponse({'status': 'ok', 'data': predictions})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@login_required
def notifications_view(request):
    """GET — returns unread notifications."""
    try:
        # Also generate fresh notifications on each fetch
        generate_notifications(request.user)
        notifs = get_unread_notifications(request.user)
        # Convert datetime objects to strings for JSON serialization
        for n in notifs:
            if n.get('created_at'):
                n['created_at'] = n['created_at'].strftime('%d %b %Y, %I:%M %p')
        return JsonResponse({'status': 'ok', 'data': notifs})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@login_required
def report_download_view(request):
    """GET — generates and returns the monthly PDF report."""
    try:
        return generate_report_pdf(request.user)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@login_required
def refresh_insights_view(request):
    """POST — recalculates all SmartInsights data."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    try:
        user = request.user
        health = calculate_health_score(user)
        budget = generate_budget_suggestions(user)
        anomalies = detect_anomalies(user)
        goals = predict_goal_completion(user)
        notifications = generate_notifications(user)

        return JsonResponse({
            'status': 'ok',
            'data': {
                'health_score': health,
                'budget_suggestions_count': len(budget),
                'anomalies_count': len(anomalies),
                'goal_predictions_count': len(goals),
                'new_notifications_count': len(notifications),
            }
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
