"""Auto-backup management command.

Writes a JSON snapshot of every user's tasks, reminders, projects, and
pomodoro sessions to ``backups/<YYYY-MM-DD>/<username>.json``. Safe to
run nightly via cron or any external scheduler.

Usage:
    python manage.py backup_data
    python manage.py backup_data --user demo
    python manage.py backup_data --keep-days 30
"""
import json
import os
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Task, Reminder, Project, PomodoroSession, UserPreference


def _serialize_task(t):
    return {
        'id': t.id, 'title': t.title, 'description': t.description,
        'category': t.category, 'priority': t.priority,
        'auto_priority': t.auto_priority,
        'estimated_minutes': t.estimated_minutes,
        'is_completed': t.is_completed,
        'rescheduled_count': t.rescheduled_count,
        'deadline': t.deadline.isoformat() if t.deadline else None,
        'completed_at': t.completed_at.isoformat() if t.completed_at else None,
        'scheduled_start': t.scheduled_start.isoformat() if t.scheduled_start else None,
        'recurrence': t.recurrence,
        'recurrence_end': t.recurrence_end.isoformat() if t.recurrence_end else None,
        'project': t.project.name if t.project else None,
        'sla_hours': t.sla_hours,
        'snoozed_until': t.snoozed_until.isoformat() if t.snoozed_until else None,
        'created_at': t.created_at.isoformat(),
    }


def _serialize_reminder(r):
    return {
        'id': r.id, 'title': r.title, 'icon': r.icon, 'notes': r.notes,
        'remind_at': r.remind_at.isoformat(),
        'email_sent_at': r.email_sent_at.isoformat() if r.email_sent_at else None,
    }


def _serialize_project(p):
    return {'id': p.id, 'name': p.name, 'color': p.color,
            'created_at': p.created_at.isoformat()}


def _serialize_pomo(p):
    return {
        'kind': p.kind, 'started_at': p.started_at.isoformat(),
        'duration_seconds': p.duration_seconds,
        'task_id': p.task_id, 'completed': p.completed,
    }


def _serialize_pref(pref):
    if not pref:
        return None
    return {
        'theme': pref.theme, 'minimal_dashboard': pref.minimal_dashboard,
        'work_start_hour': pref.work_start_hour,
        'work_end_hour': pref.work_end_hour,
        'peak_period': pref.peak_period,
        'daily_goal_tasks': pref.daily_goal_tasks,
        'email_notifications': pref.email_notifications,
        'notify_minutes_before': pref.notify_minutes_before,
    }


class Command(BaseCommand):
    help = 'Snapshot every user\'s data to backups/<date>/<user>.json'

    def add_arguments(self, parser):
        parser.add_argument('--user', help='Only back up this username.')
        parser.add_argument('--keep-days', type=int, default=14,
                            help='Delete backup folders older than N days. '
                                 'Set 0 to keep everything. Default: 14.')

    def handle(self, *args, **options):
        today = timezone.localdate().isoformat()
        root = Path(settings.BASE_DIR).parent / 'backups' / today
        root.mkdir(parents=True, exist_ok=True)

        users = User.objects.all()
        if options.get('user'):
            users = users.filter(username=options['user'])

        for u in users:
            payload = {
                'username': u.username,
                'email': u.email,
                'snapshot_at': timezone.now().isoformat(),
                'preferences': _serialize_pref(
                    UserPreference.objects.filter(user=u).first()),
                'projects': [_serialize_project(p)
                             for p in Project.objects.filter(user=u)],
                'tasks': [_serialize_task(t)
                          for t in Task.objects.filter(user=u).select_related('project')],
                'reminders': [_serialize_reminder(r)
                              for r in Reminder.objects.filter(user=u)],
                'pomodoro_sessions': [_serialize_pomo(p)
                              for p in PomodoroSession.objects.filter(user=u)[:1000]],
            }
            out = root / f'{u.username}.json'
            out.write_text(json.dumps(payload, indent=2))
            self.stdout.write(self.style.SUCCESS(
                f'  ✓ {u.username}: {len(payload["tasks"])} tasks, '
                f'{len(payload["reminders"])} reminders -> {out}'))

        # Rotation
        keep = options.get('keep_days') or 0
        if keep > 0:
            cutoff = timezone.localdate() - timedelta(days=keep)
            for d in (Path(settings.BASE_DIR).parent / 'backups').glob('*'):
                if not d.is_dir():
                    continue
                try:
                    folder_date = timezone.datetime.strptime(d.name, '%Y-%m-%d').date()
                except ValueError:
                    continue
                if folder_date < cutoff:
                    for f in d.iterdir():
                        f.unlink()
                    d.rmdir()
                    self.stdout.write(f'  · pruned old backup {d.name}')

        self.stdout.write(self.style.SUCCESS(
            f'Backup complete: {root}'))
