from django.utils import timezone
from datetime import timedelta
from .models import Task, Reminder, UserPreference


def task_counts(request):
    if not request.user.is_authenticated:
        return {}
    qs = Task.objects.filter(user=request.user)
    upcoming = Reminder.objects.filter(
        user=request.user,
        remind_at__gte=timezone.now(),
        remind_at__lte=timezone.now() + timedelta(days=30),
    )
    pref = UserPreference.objects.filter(user=request.user).first()
    theme = (pref.theme.lower() if pref else 'light')
    minimal = bool(pref and pref.minimal_dashboard)
    return {
        'nav_total_tasks': qs.count(),
        'nav_completed_tasks': qs.filter(is_completed=True).count(),
        'nav_pending_tasks': qs.filter(is_completed=False).count(),
        'nav_upcoming_reminders': upcoming.count(),
        'ui_theme': theme,
        'ui_minimal': minimal,
    }
