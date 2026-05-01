from django.core.management.base import BaseCommand
from core.notifier import run_due_notifications


class Command(BaseCommand):
    help = 'Send any reminder / deadline emails that are now due.'

    def handle(self, *args, **options):
        stats = run_due_notifications()
        self.stdout.write(self.style.SUCCESS(
            f'Reminders sent: {stats["reminders_sent"]}, '
            f'Deadline alerts sent: {stats["deadlines_sent"]}, '
            f'Failed: {stats["failed"]}'))
