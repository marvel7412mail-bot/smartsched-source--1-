"""Email notification engine for SmartSched.

Sends two kinds of mail:
  * Reminder emails when a Reminder hits its `remind_at` time.
  * Deadline alerts when a Task's deadline falls inside the user's
    "notify_minutes_before" window.

A small background thread (started in apps.py) calls
`run_due_notifications()` every minute. The same function is also exposed via
the `send_due_notifications` management command for cron-style runs.
"""
from __future__ import annotations

import logging
import threading
import time
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import close_old_connections
from django.template.loader import render_to_string
from django.utils import timezone

logger = logging.getLogger(__name__)


def _user_email(user) -> str | None:
    return (user.email or '').strip() or None


def _user_pref(user):
    from .models import UserPreference
    pref, _ = UserPreference.objects.get_or_create(user=user)
    return pref


def send_reminder_email(reminder) -> bool:
    """Send the reminder email. Returns True if delivered."""
    address = _user_email(reminder.user)
    if not address:
        return False
    pref = _user_pref(reminder.user)
    if not pref.email_notifications:
        return False
    subject = f'⏰ Reminder: {reminder.title}'
    body = render_to_string('email/reminder.txt', {
        'reminder': reminder,
        'user': reminder.user,
        'when_local': timezone.localtime(reminder.remind_at),
    })
    sent = send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[address],
        fail_silently=False,
    )
    return bool(sent)


def send_deadline_email(task) -> bool:
    """Send a deadline-approaching email. Returns True if delivered."""
    address = _user_email(task.user)
    if not address:
        return False
    pref = _user_pref(task.user)
    if not pref.email_notifications:
        return False
    subject = f'⚠ Deadline approaching: {task.title}'
    body = render_to_string('email/deadline.txt', {
        'task': task,
        'user': task.user,
        'when_local': timezone.localtime(task.deadline) if task.deadline else None,
        'minutes_before': pref.notify_minutes_before,
    })
    sent = send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[address],
        fail_silently=False,
    )
    return bool(sent)


def run_due_notifications() -> dict:
    """Send any reminder/deadline emails that are now due.

    Returns a small dict summarising what happened. Idempotent — once an item
    has its `email_sent_at` / `deadline_notified_at` filled in, it is skipped.
    """
    from .models import Reminder, Task, UserPreference

    now = timezone.now()
    sent_reminders = 0
    sent_deadlines = 0
    failed = 0

    # ---- Reminders that are due ----
    due_reminders = Reminder.objects.filter(
        email_sent_at__isnull=True,
        remind_at__lte=now,
        # Don't blast a backlog if the server was down for a week.
        remind_at__gte=now - timedelta(days=2),
    ).select_related('user')
    for r in due_reminders:
        try:
            if send_reminder_email(r):
                r.email_sent_at = timezone.now()
                r.save(update_fields=['email_sent_at'])
                sent_reminders += 1
        except Exception:
            logger.exception('Failed to send reminder email for %s', r.pk)
            failed += 1

    # ---- Task deadlines coming up ----
    # Find pending tasks with a deadline in the next "notify_minutes_before"
    # window for that user. We do it per-user so each can have their own lead.
    user_ids = (Task.objects
                .filter(is_completed=False,
                        deadline__isnull=False,
                        deadline_notified_at__isnull=True,
                        deadline__gte=now - timedelta(minutes=5))
                .values_list('user_id', flat=True).distinct())
    for user_id in user_ids:
        pref, _ = UserPreference.objects.get_or_create(user_id=user_id)
        if not pref.email_notifications:
            continue
        cutoff = now + timedelta(minutes=pref.notify_minutes_before)
        upcoming = Task.objects.filter(
            user_id=user_id,
            is_completed=False,
            deadline_notified_at__isnull=True,
            deadline__lte=cutoff,
            deadline__gte=now - timedelta(minutes=5),
        ).select_related('user')
        for t in upcoming:
            try:
                if send_deadline_email(t):
                    t.deadline_notified_at = timezone.now()
                    t.save(update_fields=['deadline_notified_at'])
                    sent_deadlines += 1
            except Exception:
                logger.exception('Failed to send deadline email for %s', t.pk)
                failed += 1

    return {
        'reminders_sent': sent_reminders,
        'deadlines_sent': sent_deadlines,
        'failed': failed,
    }


# ---------------- Background thread ----------------

_thread: threading.Thread | None = None
_thread_lock = threading.Lock()


def _loop():
    interval = getattr(settings, 'SMARTSCHED_NOTIFIER_INTERVAL_SEC', 60)
    logger.info('SmartSched notifier started (every %ss)', interval)
    while True:
        try:
            close_old_connections()
            stats = run_due_notifications()
            if stats['reminders_sent'] or stats['deadlines_sent']:
                logger.info('Notifier sent %s', stats)
        except Exception:
            logger.exception('Notifier loop crashed; will retry')
        finally:
            close_old_connections()
        time.sleep(interval)


def start_background_notifier():
    """Spawn the background notifier thread exactly once per process."""
    global _thread
    with _thread_lock:
        if _thread and _thread.is_alive():
            return
        t = threading.Thread(target=_loop, name='smartsched-notifier',
                             daemon=True)
        t.start()
        _thread = t
