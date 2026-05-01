import os
import sys

from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        # Only start the notifier inside the live runserver / wsgi process —
        # never during management commands like migrate, makemigrations, etc.
        if os.environ.get('SMARTSCHED_NOTIFIER_DISABLED') == '1':
            return
        argv = sys.argv
        is_runserver = 'runserver' in argv
        # Django's autoreloader spawns a child process; only the child has
        # RUN_MAIN=true. Without that guard we'd spawn two threads.
        if is_runserver and os.environ.get('RUN_MAIN') != 'true':
            # The parent autoreloader process — skip. (We pass --noreload in
            # production so RUN_MAIN is unset and we DO start there.)
            if '--noreload' not in argv:
                return
        # When run under wsgi/gunicorn there's no 'runserver' argv, so we still
        # want to start. Guard against management commands explicitly.
        management_commands = {
            'makemigrations', 'migrate', 'collectstatic', 'shell', 'dbshell',
            'createsuperuser', 'changepassword', 'test', 'check',
            'sqlmigrate', 'showmigrations', 'seed_demo',
            'send_due_notifications', 'autoschedule', 'backup_data',
        }
        if any(cmd in argv for cmd in management_commands):
            return
        try:
            from .notifier import start_background_notifier
            start_background_notifier()
        except Exception:
            # Don't crash startup if the notifier fails to spin up.
            import logging
            logging.getLogger(__name__).exception('Notifier failed to start')
