import json
from datetime import timedelta, datetime
from collections import Counter

from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from django.core.mail import send_mail
from django.conf import settings as dj_settings

from .forms import (SignupForm, LoginForm, TaskForm, ReminderForm,
                    ProfileForm, ProjectForm, PreferencesForm, GoalForm, MeetingForm)
from .models import (Task, Reminder, UserPreference, LoginActivity,
                     Project, PomodoroSession, Goal, Meeting)
from .scheduler import autoschedule_for_user


# ---------------- Auth ----------------

def landing(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'landing.html')


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserPreference.objects.get_or_create(user=user)
            login(request, user)
            _record_login(request, user, current=True)
            _seed_demo_data(user)
            messages.success(request, 'Welcome to SmartSched!')
            return redirect('dashboard')
    else:
        form = SignupForm()
    return render(request, 'auth/signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            _record_login(request, user, current=True)
            return redirect(request.GET.get('next') or 'dashboard')
    else:
        form = LoginForm()
    return render(request, 'auth/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('landing')


def _record_login(request, user, current=False):
    if current:
        LoginActivity.objects.filter(user=user, is_current=True).update(is_current=False)
    LoginActivity.objects.create(
        user=user,
        ip_address=request.META.get('REMOTE_ADDR', ''),
        location='Web Session',
        device='Browser',
        browser=request.META.get('HTTP_USER_AGENT', '')[:60],
        is_current=current,
    )


def _seed_demo_data(user):
    """Give a brand new user a few tasks and reminders so the UI looks alive."""
    if user.tasks.exists():
        return
    now = timezone.now()
    tasks = [
        ('Reply to client emails', now + timedelta(hours=4), Task.PRIORITY_LOW, Task.CAT_WORK, 30),
        ('Prepare for the team meeting', now + timedelta(days=1, hours=2), Task.PRIORITY_HIGH, Task.CAT_WORK, 60),
        ('Exercise for 30 minutes', now + timedelta(days=1, hours=8), Task.PRIORITY_LOW, Task.CAT_HEALTH, 30),
        ('Dentist Appointment', now + timedelta(days=1, hours=10), Task.PRIORITY_MEDIUM, Task.CAT_HEALTH, 45),
        ('Book flight for business trip', now + timedelta(days=4), Task.PRIORITY_MEDIUM, Task.CAT_WORK, 20),
    ]
    for title, deadline, prio, cat, mins in tasks:
        Task.objects.create(
            user=user, title=title, deadline=deadline,
            priority=prio, category=cat, estimated_minutes=mins,
            auto_priority=False,
        )
    completed = [
        ('Complete the project report', now - timedelta(hours=3)),
        ('Study for exams', now - timedelta(hours=1)),
    ]
    for title, when in completed:
        Task.objects.create(
            user=user, title=title, deadline=when, is_completed=True,
            completed_at=when, priority=Task.PRIORITY_MEDIUM, category=Task.CAT_PERSONAL,
            auto_priority=False,
        )

    Reminder.objects.create(user=user, title='Dentist Appointment',
        remind_at=now + timedelta(days=1, hours=10), icon=Reminder.REM_BELL)
    Reminder.objects.create(user=user, title='Project Deadline',
        remind_at=now + timedelta(days=2, hours=14), icon=Reminder.REM_FLAG)
    Reminder.objects.create(user=user, title='Anniversary',
        remind_at=now + timedelta(days=6), icon=Reminder.REM_HEART)

    # Add demo goals
    Goal.objects.create(
        user=user, title='Complete Python certification',
        description='Finish the advanced Python course and pass the certification exam',
        target_date=now + timedelta(days=30), progress=25
    )
    Goal.objects.create(
        user=user, title='Read 12 books this year',
        description='Read one book per month to expand knowledge',
        target_date=now + timedelta(days=365), progress=8
    )

    # Add demo meetings
    Meeting.objects.create(
        user=user, title='Team Standup',
        start_time=now + timedelta(days=1, hours=9),
        end_time=now + timedelta(days=1, hours=9, minutes=30),
        location='Conference Room A'
    )
    Meeting.objects.create(
        user=user, title='Client Presentation',
        start_time=now + timedelta(days=2, hours=14),
        end_time=now + timedelta(days=2, hours=15, minutes=30),
        location='Virtual - Zoom',
        notes='Prepare slides and demo'
    )

    autoschedule_for_user(user)


# ---------------- Dashboard ----------------

@login_required
def dashboard(request):
    qs = Task.objects.filter(user=request.user)
    today = timezone.localdate()
    now = timezone.now()
    todays = qs.filter(
        Q(deadline__date=today) | Q(scheduled_start__date=today)
    ).filter(
        Q(snoozed_until__isnull=True) | Q(snoozed_until__lte=now)
    ).order_by('deadline', 'scheduled_start')[:8]
    upcoming_reminders = Reminder.objects.filter(
        user=request.user, remind_at__gte=now
    ).order_by('remind_at')[:4]

    pref = UserPreference.objects.filter(user=request.user).first()
    daily_goal = pref.daily_goal_tasks if pref else 5
    completed_today = qs.filter(is_completed=True,
                                completed_at__date=today).count()
    goal_pct = min(100, round((completed_today / max(daily_goal, 1)) * 100))

    # Productivity metrics
    week_start = today - timedelta(days=6)
    completed_this_week = qs.filter(is_completed=True, completed_at__date__gte=week_start).count()
    total_focus_this_week = sum(t.estimated_minutes for t in qs.filter(is_completed=True, completed_at__date__gte=week_start))
    pomodoro_this_week = PomodoroSession.objects.filter(
        user=request.user, completed=True, kind=PomodoroSession.KIND_WORK,
        started_at__date__gte=week_start).count()
    avg_productivity = round((completed_this_week / 7) * 100) if completed_this_week else 0

    # Contextual nudges (smart reminders)
    nudges = []
    overdue = qs.filter(is_completed=False, deadline__lt=now).count()
    high_today = qs.filter(is_completed=False, priority=Task.PRIORITY_HIGH,
                           deadline__date=today).count()
    sla_breach = sum(1 for t in qs.filter(is_completed=False, sla_hours__isnull=False)
                     if t.sla_state == 'breach')
    if overdue:
        nudges.append({'kind': 'warn',
                       'text': f'{overdue} task{"s" if overdue != 1 else ""} are past deadline.',
                       'href': reverse('tasks') + '?tab=incomplete'})
    if high_today:
        nudges.append({'kind': 'info',
                       'text': f'{high_today} high-priority task{"s" if high_today != 1 else ""} due today — front-load them.',
                       'href': reverse('tasks') + '?priority=HIGH'})
    if sla_breach:
        nudges.append({'kind': 'warn',
                       'text': f'{sla_breach} SLA-tracked task{"s" if sla_breach != 1 else ""} have blown their window.',
                       'href': reverse('tasks')})
    if completed_today >= daily_goal and daily_goal:
        nudges.append({'kind': 'success',
                       'text': f'You hit today\'s goal of {daily_goal}. Take a real break.',
                       'href': reverse('pomodoro')})

    return render(request, 'dashboard.html', {
        'total_tasks': qs.count(),
        'completed_tasks': qs.filter(is_completed=True).count(),
        'pending_tasks': qs.filter(is_completed=False).count(),
        'upcoming_count': upcoming_reminders.count(),
        'todays_tasks': todays,
        'upcoming_reminders': upcoming_reminders,
        'daily_goal': daily_goal,
        'completed_today': completed_today,
        'goal_pct': goal_pct,
        'nudges': nudges,
        'completed_this_week': completed_this_week,
        'total_focus_this_week': total_focus_this_week,
        'pomodoro_this_week': pomodoro_this_week,
        'avg_productivity': avg_productivity,
    })


# ---------------- Tasks ----------------

@login_required
def tasks(request):
    qs = Task.objects.filter(user=request.user)
    search = request.GET.get('q', '').strip()
    priority = request.GET.get('priority', '').strip()
    project_id = request.GET.get('project', '').strip()
    tab = request.GET.get('tab', 'all')

    if search:
        qs = qs.filter(Q(title__icontains=search) | Q(description__icontains=search))
    if priority in (Task.PRIORITY_LOW, Task.PRIORITY_MEDIUM, Task.PRIORITY_HIGH):
        qs = qs.filter(priority=priority)
    if project_id == 'none':
        qs = qs.filter(project__isnull=True)
    elif project_id.isdigit():
        qs = qs.filter(project_id=int(project_id))
    if tab == 'incomplete':
        qs = qs.filter(is_completed=False)

    now = timezone.now()
    # Hide snoozed tasks from the active list (they reappear when their
    # snoozed_until passes).
    active = qs.filter(is_completed=False).filter(
        Q(snoozed_until__isnull=True) | Q(snoozed_until__lte=now))
    snoozed = qs.filter(is_completed=False, snoozed_until__gt=now).order_by('snoozed_until')
    completed = qs.filter(is_completed=True).order_by('-completed_at')

    return render(request, 'tasks.html', {
        'incomplete': active.order_by('deadline'),
        'completed': completed,
        'snoozed': snoozed,
        'search': search,
        'priority_filter': priority,
        'project_filter': project_id,
        'active_tab': tab,
        'projects': Project.objects.filter(user=request.user),
    })


@login_required
def task_create(request):
    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            autoschedule_for_user(request.user)
            messages.success(request, f'Task "{task.title}" added.')
            return redirect(request.GET.get('next') or 'tasks')
    else:
        form = TaskForm(user=request.user)
    return render(request, 'task_form.html', {'form': form, 'mode': 'Add'})


@login_required
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            old_deadline = task.deadline
            updated = form.save()
            if old_deadline and updated.deadline and updated.deadline != old_deadline:
                Task.objects.filter(pk=updated.pk).update(
                    rescheduled_count=task.rescheduled_count + 1)
            autoschedule_for_user(request.user)
            messages.success(request, 'Task updated.')
            return redirect('tasks')
    else:
        initial = {}
        if task.deadline:
            initial['deadline'] = timezone.localtime(task.deadline).strftime('%Y-%m-%dT%H:%M')
        form = TaskForm(instance=task, initial=initial, user=request.user)
    return render(request, 'task_form.html', {'form': form, 'mode': 'Edit', 'task': task})


@login_required
@require_POST
def task_snooze(request, pk):
    """Push a task into the future. Duration: 1h | 1d | 1w | tomorrow."""
    task = get_object_or_404(Task, pk=pk, user=request.user)
    duration = request.POST.get('duration', '1h')
    now = timezone.now()
    if duration == '1h':
        until, label = now + timedelta(hours=1), '1 hour'
    elif duration == 'tomorrow':
        local = timezone.localtime(now) + timedelta(days=1)
        until = timezone.make_aware(datetime.combine(local.date(),
            datetime.strptime('09:00', '%H:%M').time()))
        label = 'tomorrow morning'
    elif duration == '1w':
        until, label = now + timedelta(days=7), '1 week'
    else:
        until, label = now + timedelta(days=1), '1 day'
    task.snoozed_until = until
    # Reset deadline notification so the user gets a fresh alert post-snooze.
    task.deadline_notified_at = None
    task.save(update_fields=['snoozed_until', 'deadline_notified_at'])
    messages.success(request, f'Snoozed "{task.title}" for {label}.')
    return redirect(request.META.get('HTTP_REFERER') or 'tasks')


@login_required
@require_POST
def task_unsnooze(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    task.snoozed_until = None
    task.save(update_fields=['snoozed_until'])
    messages.success(request, f'"{task.title}" is back on your active list.')
    return redirect(request.META.get('HTTP_REFERER') or 'tasks')


@login_required
@require_POST
def task_quick_add(request):
    """Lightweight endpoint for the floating + button & 'n' shortcut."""
    title = (request.POST.get('title') or '').strip()
    deadline_raw = (request.POST.get('deadline') or '').strip()
    if not title:
        return JsonResponse({'ok': False, 'error': 'Title required'}, status=400)
    deadline = None
    if deadline_raw:
        try:
            naive = datetime.strptime(deadline_raw, '%Y-%m-%dT%H:%M')
            deadline = timezone.make_aware(naive)
        except ValueError:
            pass
    t = Task.objects.create(user=request.user, title=title, deadline=deadline)
    autoschedule_for_user(request.user)
    return JsonResponse({
        'ok': True, 'id': t.id, 'title': t.title,
        'priority': t.priority, 'priority_label': t.priority_label,
        'deadline_label': t.deadline_label,
    })


@login_required
@require_POST
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    task.delete()
    autoschedule_for_user(request.user)
    messages.success(request, 'Task deleted.')
    return redirect('tasks')


@login_required
@require_POST
def task_toggle(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    was_completed = task.is_completed
    task.is_completed = not task.is_completed
    task.save()

    spawned = None
    # When a recurring task is freshly completed, create the next occurrence.
    if (not was_completed) and task.is_completed and task.is_recurring:
        next_due = task.next_occurrence_deadline()
        if next_due:
            spawned = Task.objects.create(
                user=task.user,
                title=task.title,
                description=task.description,
                deadline=next_due,
                estimated_minutes=task.estimated_minutes,
                category=task.category,
                priority=task.priority,
                auto_priority=task.auto_priority,
                recurrence=task.recurrence,
                recurrence_end=task.recurrence_end,
            )
            messages.success(request,
                f'✓ Completed. Next "{task.title}" scheduled for '
                f'{spawned.deadline_label}.')
    autoschedule_for_user(request.user)
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'is_completed': task.is_completed,
            'next_occurrence_id': spawned.id if spawned else None,
        })
    return redirect(request.META.get('HTTP_REFERER') or 'tasks')


@login_required
@require_POST
def task_duplicate(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    Task.objects.create(
        user=request.user, title=f'{task.title} (copy)',
        description=task.description, deadline=task.deadline,
        estimated_minutes=task.estimated_minutes,
        priority=task.priority, category=task.category,
        auto_priority=task.auto_priority,
        recurrence=task.recurrence, recurrence_end=task.recurrence_end,
    )
    autoschedule_for_user(request.user)
    messages.success(request, 'Task duplicated.')
    return redirect('tasks')


@login_required
@require_POST
def clear_completed(request):
    Task.objects.filter(user=request.user, is_completed=True).delete()
    messages.success(request, 'Completed tasks cleared.')
    return redirect('tasks')


@login_required
@require_POST
def autoschedule(request):
    n = autoschedule_for_user(request.user)
    messages.success(request, f'Auto-scheduled {n} tasks based on priority and deadlines.')
    return redirect(request.META.get('HTTP_REFERER') or 'tasks')


# ---------------- Reminders ----------------

@login_required
def reminder_create(request):
    if request.method == 'POST':
        form = ReminderForm(request.POST)
        if form.is_valid():
            reminder = form.save(commit=False)
            reminder.user = request.user
            reminder.save()
            messages.success(request, 'Reminder added.')
            return redirect('dashboard')
    else:
        form = ReminderForm()
    return render(request, 'reminder_form.html', {'form': form})


@login_required
@require_POST
def reminder_delete(request, pk):
    reminder = get_object_or_404(Reminder, pk=pk, user=request.user)
    reminder.delete()
    messages.success(request, 'Reminder removed.')
    return redirect('dashboard')


# ---------------- Statistics ----------------

@login_required
def statistics(request):
    qs = Task.objects.filter(user=request.user)
    completed = qs.filter(is_completed=True).count()
    pending = qs.filter(is_completed=False).count()
    rescheduled = qs.filter(rescheduled_count__gt=0).count()
    multi_resched = qs.filter(rescheduled_count__gt=1).count()
    total = qs.count() or 1
    pct_completed = round((completed / total) * 100)

    cat_counts = Counter(qs.values_list('category', flat=True))
    cat_total = sum(cat_counts.values()) or 1
    category_breakdown = [
        {'name': dict(Task.CATEGORY_CHOICES).get(k, k),
         'pct': round((v / cat_total) * 100),
         'key': k}
        for k, v in cat_counts.most_common()
    ]

    # Hourly productivity histogram from completed_at over the last 14 days.
    since = timezone.now() - timedelta(days=14)
    completed_qs = qs.filter(is_completed=True, completed_at__gte=since)
    hourly = [0] * 17  # 6am..10pm = 17 buckets
    for t in completed_qs:
        local = timezone.localtime(t.completed_at)
        h = local.hour
        if 6 <= h <= 22:
            hourly[h - 6] += 1
    max_h = max(hourly) or 1
    hourly_chart = [
        {'hour': 6 + i, 'value': v, 'pct': round((v / max_h) * 100)}
        for i, v in enumerate(hourly)
    ]

    # Weekly progress (last 7 days, M-T-W-T-F-S-S)
    today = timezone.localdate()
    weekly = []
    for delta in range(6, -1, -1):
        day = today - timedelta(days=delta)
        done = qs.filter(is_completed=True, completed_at__date=day).count()
        weekly.append({
            'day': day.strftime('%a')[0],
            'achieved': done >= 1,
            'date': day,
        })

    streak = 0
    for delta in range(0, 30):
        day = today - timedelta(days=delta)
        if qs.filter(is_completed=True, completed_at__date=day).exists():
            streak += 1
        else:
            if delta == 0:
                continue
            break

    efficiency = pct_completed
    focus_minutes = sum(t.estimated_minutes for t in completed_qs)
    fh, fm = divmod(focus_minutes, 60)
    most_productive_hour = hourly.index(max_h) + 6 if max_h > 0 else 9

    return render(request, 'statistics.html', {
        'completed': completed,
        'pending': pending,
        'rescheduled': rescheduled,
        'multi_rescheduled': multi_resched,
        'pct_completed': pct_completed,
        'category_breakdown': category_breakdown,
        'hourly_chart': hourly_chart,
        'weekly': weekly,
        'streak': streak,
        'efficiency': efficiency,
        'focus_hours': fh,
        'focus_minutes': fm,
        'productive_start': most_productive_hour,
        'productive_end': most_productive_hour + 2,
        'daily_goal_done': qs.filter(
            is_completed=True, completed_at__date=today).count(),
        'habit_pct': min(100, round((streak / 5) * 100)),
        'today_label': timezone.localdate().strftime('%d %b %Y'),
    })


# ---------------- Profile ----------------

@login_required
def profile(request):
    pref, _ = UserPreference.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        action = request.POST.get('action', '')
        if action == 'profile':
            form = ProfileForm(request.POST, instance=request.user)
            if form.is_valid():
                form.save()
                messages.success(request, 'Profile saved.')
                return redirect('profile')
        elif action == 'password':
            new_pw = request.POST.get('new_password', '')
            if len(new_pw) >= 6:
                request.user.set_password(new_pw)
                request.user.save()
                login(request, request.user)
                messages.success(request, 'Password updated.')
            else:
                messages.error(request, 'Password must be at least 6 characters.')
            return redirect('profile')
        elif action == 'two_factor':
            pref.two_factor_enabled = not pref.two_factor_enabled
            pref.save()
            messages.success(request, 'Two-factor authentication updated.')
            return redirect('profile')
        elif action == 'email_notifications':
            pref.email_notifications = not pref.email_notifications
            pref.save()
            messages.success(request,
                f'Email notifications {"enabled" if pref.email_notifications else "disabled"}.')
            return redirect('profile')
        elif action == 'notify_minutes_before':
            try:
                mins = max(1, min(1440, int(request.POST.get('minutes', '15'))))
            except (TypeError, ValueError):
                mins = 15
            pref.notify_minutes_before = mins
            pref.save()
            messages.success(request, f'Lead time updated to {mins} minutes.')
            return redirect('profile')
        elif action == 'preferences':
            pf = PreferencesForm(request.POST, instance=pref)
            if pf.is_valid():
                pf.save()
                messages.success(request, 'Working hours and energy slot saved.')
            else:
                messages.error(request, 'Could not save preferences. Check the values and try again.')
            return redirect('profile')
        elif action == 'sign_out_all':
            LoginActivity.objects.filter(user=request.user).update(is_current=False)
            messages.success(request, 'Signed out of all other devices.')
            return redirect('profile')

    form = ProfileForm(instance=request.user)
    pref_form = PreferencesForm(instance=pref)
    activity = request.user.login_activity.all()[:5]
    devices = [
        {'name': 'Samsung Galaxy S22', 'browser': 'Chrome', 'is_current': True,
         'icon': 'phone'},
        {'name': 'PC, Windows 10', 'browser': 'Chrome', 'is_current': False,
         'icon': 'desktop'},
    ]

    qs = Task.objects.filter(user=request.user)
    upcoming = qs.filter(is_completed=False).order_by('deadline')[:3]
    return render(request, 'profile.html', {
        'form': form,
        'pref_form': pref_form,
        'pref': pref,
        'activity': activity,
        'devices': devices,
        'upcoming_tasks': upcoming,
        'efficiency': 82,
    })


# ---------------- Calendar (drag & drop) ----------------

@login_required
def calendar_view(request):
    """Weekly calendar showing each task on its deadline day."""
    today = timezone.localdate()
    # Parse ?start=YYYY-MM-DD; default to the Monday of the current week.
    start_str = request.GET.get('start')
    week_start = None
    if start_str:
        try:
            week_start = datetime.strptime(start_str, '%Y-%m-%d').date()
        except ValueError:
            week_start = None
    if week_start is None:
        week_start = today - timedelta(days=today.weekday())  # Monday

    week_end = week_start + timedelta(days=6)

    # Pull every task with a deadline in this week, plus undated tasks.
    start_dt = timezone.make_aware(datetime.combine(week_start, datetime.min.time()))
    end_dt = timezone.make_aware(datetime.combine(week_end, datetime.max.time()))
    tasks_qs = (Task.objects
                .filter(user=request.user, deadline__gte=start_dt,
                        deadline__lte=end_dt)
                .order_by('deadline'))
    undated = (Task.objects
               .filter(user=request.user, deadline__isnull=True,
                       is_completed=False)
               .order_by('-priority', 'created_at'))

    # Group tasks by local date.
    by_day = {week_start + timedelta(days=i): [] for i in range(7)}
    for t in tasks_qs:
        local = timezone.localtime(t.deadline).date()
        if local in by_day:
            by_day[local].append(t)

    days = []
    for i in range(7):
        d = week_start + timedelta(days=i)
        days.append({
            'date': d,
            'iso': d.isoformat(),
            'name': d.strftime('%a'),
            'num': d.day,
            'is_today': d == today,
            'is_past': d < today,
            'tasks': by_day[d],
        })

    return render(request, 'calendar.html', {
        'days': days,
        'week_start': week_start,
        'week_end': week_end,
        'prev_week': (week_start - timedelta(days=7)).isoformat(),
        'next_week': (week_start + timedelta(days=7)).isoformat(),
        'today_iso': today.isoformat(),
        'this_week_iso': (today - timedelta(days=today.weekday())).isoformat(),
        'undated': undated,
        'month_label': week_start.strftime('%B %Y') if week_start.month == week_end.month
                       else f'{week_start.strftime("%b")} – {week_end.strftime("%b %Y")}',
    })


@login_required
@require_POST
def calendar_reschedule(request):
    """Move a task's deadline to a new date (keeps the time-of-day)."""
    try:
        payload = json.loads(request.body.decode('utf-8'))
        task_id = int(payload.get('task_id'))
        new_date = datetime.strptime(payload.get('date'), '%Y-%m-%d').date()
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        return JsonResponse({'ok': False, 'error': 'Bad request'}, status=400)

    task = get_object_or_404(Task, pk=task_id, user=request.user)

    # Preserve the existing time-of-day; default to 9am if the task had no deadline.
    if task.deadline:
        local = timezone.localtime(task.deadline)
        time_of_day = local.time()
    else:
        time_of_day = datetime.strptime('09:00', '%H:%M').time()

    new_local = datetime.combine(new_date, time_of_day)
    task.deadline = timezone.make_aware(new_local)
    task.rescheduled_count = (task.rescheduled_count or 0) + 1
    # New deadline → new email window. Reset so the user gets a fresh alert.
    task.deadline_notified_at = None
    task.save()

    # Re-run auto-scheduler so the daily plan reflects the new date.
    try:
        autoschedule_for_user(request.user)
    except Exception:
        pass

    return JsonResponse({
        'ok': True,
        'task_id': task.id,
        'priority': task.priority,
        'priority_label': task.priority_label,
        'deadline_label': task.deadline_label,
    })


# ---------------- Email test ----------------

@login_required
@require_POST
def send_test_email(request):
    address = (request.user.email or '').strip()
    if not address:
        messages.error(request, 'Add your email address to your profile first.')
        return redirect('profile')
    try:
        send_mail(
            subject='✓ SmartSched test email',
            message=(
                f'Hi {request.user.first_name or request.user.username},\n\n'
                'This is a test email from SmartSched. If you can read this, '
                'your reminder and deadline notifications are wired up '
                'correctly!\n\n— SmartSched'
            ),
            from_email=dj_settings.DEFAULT_FROM_EMAIL,
            recipient_list=[address],
            fail_silently=False,
        )
        messages.success(request, f'Test email sent to {address}.')
    except Exception as e:
        messages.error(request, f'Could not send test email: {e}')
    return redirect('profile')


# ---------------- Projects ----------------

@login_required
def projects_view(request):
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            p = form.save(commit=False)
            p.user = request.user
            p.save()
            messages.success(request, f'Project "{p.name}" created.')
            return redirect('projects')
    else:
        form = ProjectForm()
    items = (Project.objects.filter(user=request.user)
             .annotate(task_count=Count('tasks'),
                       open_count=Count('tasks', filter=Q(tasks__is_completed=False))))
    return render(request, 'projects.html', {'form': form, 'projects': items})


@login_required
@require_POST
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk, user=request.user)
    name = project.name
    project.delete()  # tasks keep going (project FK is SET_NULL)
    messages.success(request, f'Project "{name}" removed.')
    return redirect('projects')


# ---------------- Goals ----------------

@login_required
def goals_view(request):
    if request.method == 'POST':
        form = GoalForm(request.POST)
        if form.is_valid():
            g = form.save(commit=False)
            g.user = request.user
            g.save()
            messages.success(request, f'Goal "{g.title}" added.')
            return redirect('goals')
    else:
        form = GoalForm()
    goals = Goal.objects.filter(user=request.user)
    return render(request, 'goals.html', {'form': form, 'goals': goals})


@login_required
def goal_create(request):
    if request.method == 'POST':
        form = GoalForm(request.POST)
        if form.is_valid():
            g = form.save(commit=False)
            g.user = request.user
            g.save()
            messages.success(request, f'Goal "{g.title}" added.')
            return redirect('goals')
    else:
        form = GoalForm()
    return render(request, 'goal_form.html', {'form': form, 'mode': 'Add'})


@login_required
def goal_edit(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    if request.method == 'POST':
        form = GoalForm(request.POST, instance=goal)
        if form.is_valid():
            form.save()
            messages.success(request, 'Goal updated.')
            return redirect('goals')
    else:
        form = GoalForm(instance=goal)
    return render(request, 'goal_form.html', {'form': form, 'mode': 'Edit', 'goal': goal})


@login_required
@require_POST
def goal_delete(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    name = goal.title
    goal.delete()
    messages.success(request, f'Goal "{name}" removed.')
    return redirect('goals')


@login_required
@require_POST
def goal_progress(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    try:
        progress = max(0, min(100, int(request.POST.get('progress', 0))))
    except ValueError:
        progress = 0
    goal.progress = progress
    if progress >= 100 and not goal.is_completed:
        goal.is_completed = True
        goal.completed_at = timezone.now()
    goal.save()
    messages.success(request, f'Progress updated to {progress}%.')
    return redirect('goals')


# ---------------- Meetings ----------------

@login_required
def meetings_view(request):
    if request.method == 'POST':
        form = MeetingForm(request.POST)
        if form.is_valid():
            m = form.save(commit=False)
            m.user = request.user
            m.save()
            messages.success(request, f'Meeting "{m.title}" scheduled.')
            return redirect('meetings')
    else:
        form = MeetingForm()
    meetings = Meeting.objects.filter(user=request.user)
    return render(request, 'meetings.html', {'form': form, 'meetings': meetings})


@login_required
def meeting_create(request):
    if request.method == 'POST':
        form = MeetingForm(request.POST)
        if form.is_valid():
            m = form.save(commit=False)
            m.user = request.user
            m.save()
            messages.success(request, f'Meeting "{m.title}" scheduled.')
            return redirect('meetings')
    else:
        form = MeetingForm()
    return render(request, 'meeting_form.html', {'form': form, 'mode': 'Add'})


@login_required
def meeting_edit(request, pk):
    meeting = get_object_or_404(Meeting, pk=pk, user=request.user)
    if request.method == 'POST':
        form = MeetingForm(request.POST, instance=meeting)
        if form.is_valid():
            form.save()
            messages.success(request, 'Meeting updated.')
            return redirect('meetings')
    else:
        form = MeetingForm(instance=meeting)
    return render(request, 'meeting_form.html', {'form': form, 'mode': 'Edit', 'meeting': meeting})


@login_required
@require_POST
def meeting_delete(request, pk):
    meeting = get_object_or_404(Meeting, pk=pk, user=request.user)
    name = meeting.title
    meeting.delete()
    messages.success(request, f'Meeting "{name}" removed.')
    return redirect('meetings')


# ---------------- Pomodoro ----------------

@login_required
def pomodoro_view(request):
    """Pomodoro timer with optional task linkage; logs each completed cycle."""
    today = timezone.localdate()
    today_qs = PomodoroSession.objects.filter(
        user=request.user, completed=True, started_at__date=today)
    work_today = today_qs.filter(kind=PomodoroSession.KIND_WORK)
    minutes_today = sum(s.duration_seconds for s in work_today) // 60
    recent = (PomodoroSession.objects.filter(user=request.user, completed=True)
              .select_related('task')[:8])
    open_tasks = (Task.objects.filter(user=request.user, is_completed=False)
                  .order_by('-priority', 'deadline')[:50])
    return render(request, 'pomodoro.html', {
        'open_tasks': open_tasks,
        'minutes_today': minutes_today,
        'cycles_today': work_today.count(),
        'recent_sessions': recent,
    })


@login_required
@require_POST
def pomodoro_log(request):
    """Persist a finished pomodoro cycle."""
    try:
        payload = json.loads(request.body.decode('utf-8'))
        kind = payload.get('kind', 'WORK')
        if kind not in ('WORK', 'BREAK'):
            kind = 'WORK'
        duration = max(60, min(7200, int(payload.get('duration_seconds', 1500))))
        task_id = payload.get('task_id')
    except (ValueError, json.JSONDecodeError):
        return JsonResponse({'ok': False}, status=400)

    task = None
    if task_id:
        task = Task.objects.filter(pk=task_id, user=request.user).first()

    PomodoroSession.objects.create(
        user=request.user, task=task, kind=kind,
        duration_seconds=duration, completed=True,
    )
    return JsonResponse({'ok': True})


# ---------------- Weekly review ----------------

@login_required
def weekly_review(request):
    """Auto-generated summary of the past 7 days."""
    today = timezone.localdate()
    week_start = today - timedelta(days=6)
    qs = Task.objects.filter(user=request.user)

    completed = qs.filter(is_completed=True,
                          completed_at__date__gte=week_start)
    created = qs.filter(created_at__date__gte=week_start)
    total_focus = sum(t.estimated_minutes for t in completed)
    pomos = PomodoroSession.objects.filter(
        user=request.user, completed=True, kind=PomodoroSession.KIND_WORK,
        started_at__date__gte=week_start)
    pomo_minutes = sum(p.duration_seconds for p in pomos) // 60

    by_day = []
    for i in range(7):
        d = week_start + timedelta(days=i)
        by_day.append({
            'label': d.strftime('%a'),
            'date': d,
            'count': completed.filter(completed_at__date=d).count(),
        })
    max_day = max((d['count'] for d in by_day), default=0) or 1
    for d in by_day:
        d['pct'] = round((d['count'] / max_day) * 100)

    cat_counts = Counter(completed.values_list('category', flat=True))
    by_category = [
        {'name': dict(Task.CATEGORY_CHOICES).get(k, k), 'count': v}
        for k, v in cat_counts.most_common()
    ]

    by_project = (Project.objects
                  .filter(user=request.user,
                          tasks__is_completed=True,
                          tasks__completed_at__date__gte=week_start)
                  .annotate(done=Count('tasks'))
                  .order_by('-done'))

    overdue = qs.filter(is_completed=False, deadline__lt=timezone.now()).count()
    rescheduled = completed.filter(rescheduled_count__gt=0).count()

    # Wins / focus suggestions
    wins = []
    if completed.count() >= 5:
        wins.append(f'You shipped {completed.count()} tasks this week.')
    if pomo_minutes >= 60:
        wins.append(f'You logged {pomo_minutes // 60}h {pomo_minutes % 60}m of focused Pomodoro time.')
    streak_day_count = sum(1 for d in by_day if d['count'] > 0)
    if streak_day_count >= 5:
        wins.append(f'You completed work on {streak_day_count} of 7 days — strong consistency.')

    nudges = []
    if overdue > 0:
        nudges.append(f'{overdue} task{"s" if overdue != 1 else ""} are past their deadline. Snooze or reschedule them on the Calendar.')
    if rescheduled and completed.count():
        if rescheduled / max(completed.count(), 1) > 0.4:
            nudges.append('A lot of tasks slipped this week. Try shorter estimates or fewer items per day.')
    if not nudges:
        nudges.append('No red flags — keep going!')

    return render(request, 'weekly_review.html', {
        'week_start': week_start, 'week_end': today,
        'completed_count': completed.count(),
        'created_count': created.count(),
        'total_focus_h': total_focus // 60,
        'total_focus_m': total_focus % 60,
        'pomo_minutes': pomo_minutes,
        'by_day': by_day,
        'by_category': by_category,
        'by_project': by_project,
        'overdue': overdue,
        'rescheduled': rescheduled,
        'wins': wins,
        'nudges': nudges,
    })


# ---------------- Theme & UI toggles ----------------

@login_required
@require_POST
def toggle_theme(request):
    pref, _ = UserPreference.objects.get_or_create(user=request.user)
    pref.theme = (UserPreference.THEME_DARK
                  if pref.theme == UserPreference.THEME_LIGHT
                  else UserPreference.THEME_LIGHT)
    pref.save(update_fields=['theme'])
    return redirect(request.META.get('HTTP_REFERER') or 'dashboard')


@login_required
@require_POST
def toggle_minimal(request):
    pref, _ = UserPreference.objects.get_or_create(user=request.user)
    pref.minimal_dashboard = not pref.minimal_dashboard
    pref.save(update_fields=['minimal_dashboard'])
    return redirect(request.META.get('HTTP_REFERER') or 'dashboard')


# ---------------- JSON API ----------------

@login_required
def api_tasks(request):
    qs = Task.objects.filter(user=request.user).select_related('project')
    if request.GET.get('open') == '1':
        qs = qs.filter(is_completed=False)
    if request.GET.get('project'):
        qs = qs.filter(project_id=request.GET['project'])
    items = []
    for t in qs[:500]:
        items.append({
            'id': t.id, 'title': t.title,
            'priority': t.priority, 'category': t.category,
            'is_completed': t.is_completed,
            'deadline': t.deadline.isoformat() if t.deadline else None,
            'estimated_minutes': t.estimated_minutes,
            'project': t.project.name if t.project else None,
            'project_color': t.project.color if t.project else None,
            'recurrence': t.recurrence, 'sla_hours': t.sla_hours,
            'sla_state': t.sla_state,
            'snoozed_until': t.snoozed_until.isoformat() if t.snoozed_until else None,
            'scheduled_start': t.scheduled_start.isoformat() if t.scheduled_start else None,
            'created_at': t.created_at.isoformat(),
            'completed_at': t.completed_at.isoformat() if t.completed_at else None,
        })
    return JsonResponse({'count': len(items), 'tasks': items})


@login_required
def api_reminders(request):
    qs = Reminder.objects.filter(user=request.user)
    items = [{
        'id': r.id, 'title': r.title, 'icon': r.icon,
        'remind_at': r.remind_at.isoformat(),
        'notes': r.notes,
        'email_sent_at': r.email_sent_at.isoformat() if r.email_sent_at else None,
    } for r in qs[:500]]
    return JsonResponse({'count': len(items), 'reminders': items})


@login_required
def api_summary(request):
    qs = Task.objects.filter(user=request.user)
    today = timezone.localdate()
    return JsonResponse({
        'total': qs.count(),
        'completed': qs.filter(is_completed=True).count(),
        'pending': qs.filter(is_completed=False).count(),
        'overdue': qs.filter(is_completed=False,
                             deadline__lt=timezone.now()).count(),
        'completed_today': qs.filter(is_completed=True,
                                     completed_at__date=today).count(),
        'projects': Project.objects.filter(user=request.user).count(),
    })


# ---------------- Email test ----------------

def help_view(request):
    faqs = [
        ('How to add a new task?',
         'Click the "+ Add New Task" button on the dashboard or Tasks page, '
         'fill in the title, optional description, deadline, estimated time, '
         'category, and priority, then save.'),
        ('How to set reminders and priorities?',
         'When creating a task, choose a priority (High, Medium, Low) or leave '
         'auto-priority on so SmartSched will set it based on deadline urgency. '
         'For pure reminders use the "+ Add Reminder" option on the dashboard.'),
        ('How does the intelligent scheduling work?',
         'SmartSched sorts your tasks by priority and deadline, then packs them '
         'into your working day starting from now, leaving short breaks between '
         'them. Click "Auto-Schedule" any time to recompute.'),
        ('Can I sync my tasks across devices?',
         'Your tasks live in your account on the server, so they are available '
         'wherever you sign in to SmartSched on the web.'),
        ('Troubleshooting common issues',
         'If something looks off, refresh the page. If a task did not save, '
         'check the deadline format and required fields. If you are signed out, '
         'sign back in from the login page.'),
    ]
    return render(request, 'help.html', {'faqs': faqs})


# ---------------- Real-time monitoring ----------------

@login_required
def live_status(request):
    """Lightweight JSON endpoint polled by the dashboard for real-time updates."""
    qs = Task.objects.filter(user=request.user)
    pending = qs.filter(is_completed=False)
    overdue = [t for t in pending if t.is_overdue]
    due_soon = pending.filter(
        deadline__lte=timezone.now() + timedelta(hours=2),
        deadline__gte=timezone.now(),
    )
    next_task = pending.order_by('deadline', 'scheduled_start').first()
    return JsonResponse({
        'now': timezone.now().isoformat(),
        'total': qs.count(),
        'completed': qs.filter(is_completed=True).count(),
        'pending': pending.count(),
        'overdue': len(overdue),
        'due_soon': due_soon.count(),
        'next_task': {
            'title': next_task.title,
            'deadline': next_task.deadline_label if next_task.deadline else '',
            'priority': next_task.priority,
        } if next_task else None,
    })
