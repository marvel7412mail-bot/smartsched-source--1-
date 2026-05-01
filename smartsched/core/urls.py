from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),

    path('dashboard/', views.dashboard, name='dashboard'),
    path('tasks/', views.tasks, name='tasks'),
    path('tasks/new/', views.task_create, name='task_create'),
    path('tasks/quick-add/', views.task_quick_add, name='task_quick_add'),
    path('tasks/<int:pk>/edit/', views.task_edit, name='task_edit'),
    path('tasks/<int:pk>/delete/', views.task_delete, name='task_delete'),
    path('tasks/<int:pk>/toggle/', views.task_toggle, name='task_toggle'),
    path('tasks/<int:pk>/duplicate/', views.task_duplicate, name='task_duplicate'),
    path('tasks/<int:pk>/snooze/', views.task_snooze, name='task_snooze'),
    path('tasks/<int:pk>/unsnooze/', views.task_unsnooze, name='task_unsnooze'),
    path('tasks/clear-completed/', views.clear_completed, name='clear_completed'),
    path('tasks/autoschedule/', views.autoschedule, name='autoschedule'),

    path('reminders/new/', views.reminder_create, name='reminder_create'),
    path('reminders/<int:pk>/delete/', views.reminder_delete, name='reminder_delete'),

    path('goals/', views.goals_view, name='goals'),
    path('goals/new/', views.goal_create, name='goal_create'),
    path('goals/<int:pk>/edit/', views.goal_edit, name='goal_edit'),
    path('goals/<int:pk>/delete/', views.goal_delete, name='goal_delete'),
    path('goals/<int:pk>/progress/', views.goal_progress, name='goal_progress'),

    path('meetings/', views.meetings_view, name='meetings'),
    path('meetings/new/', views.meeting_create, name='meeting_create'),
    path('meetings/<int:pk>/edit/', views.meeting_edit, name='meeting_edit'),
    path('meetings/<int:pk>/delete/', views.meeting_delete, name='meeting_delete'),

    path('projects/', views.projects_view, name='projects'),
    path('projects/<int:pk>/delete/', views.project_delete, name='project_delete'),

    path('pomodoro/', views.pomodoro_view, name='pomodoro'),
    path('pomodoro/log/', views.pomodoro_log, name='pomodoro_log'),

    path('weekly-review/', views.weekly_review, name='weekly_review'),

    path('calendar/', views.calendar_view, name='calendar'),
    path('calendar/reschedule/', views.calendar_reschedule, name='calendar_reschedule'),
    path('statistics/', views.statistics, name='statistics'),
    path('profile/', views.profile, name='profile'),
    path('profile/test-email/', views.send_test_email, name='send_test_email'),
    path('profile/toggle-theme/', views.toggle_theme, name='toggle_theme'),
    path('profile/toggle-minimal/', views.toggle_minimal, name='toggle_minimal'),
    path('help/', views.help_view, name='help'),

    # Real-time monitoring polling endpoint (JSON)
    path('api/live/', views.live_status, name='live_status'),

    # JSON API v1
    path('api/v1/tasks/', views.api_tasks, name='api_tasks'),
    path('api/v1/reminders/', views.api_reminders, name='api_reminders'),
    path('api/v1/summary/', views.api_summary, name='api_summary'),
]
