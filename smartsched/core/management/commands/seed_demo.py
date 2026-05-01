from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import UserPreference
from core.views import _seed_demo_data


class Command(BaseCommand):
    help = 'Create a demo user (demo / demo1234) with sample tasks.'

    def handle(self, *args, **options):
        user, created = User.objects.get_or_create(
            username='demo',
            defaults={'first_name': 'John', 'last_name': 'Doe',
                      'email': 'john.doe@email.com'})
        user.set_password('demo1234')
        user.save()
        UserPreference.objects.get_or_create(user=user)
        _seed_demo_data(user)
        self.stdout.write(self.style.SUCCESS(
            'Demo user ready: username=demo, password=demo1234'))
