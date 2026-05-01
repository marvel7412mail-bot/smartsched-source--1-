from django.db import models


class Command(BaseCommand):
    help = 'Create automated encrypted backups of user data'

    def add_arguments(self, parser):
        parser.add_argument('--user', type=str, help='Username to backup (default: all users)')
        parser.add_argument('--days', type=int, default=7, help='Backup users active in last N days')
        parser.add_argument('--encrypt', action='store_true', help='Encrypt backup data')

    def get_encryption_key(self, user):
        """Get encryption key for user."""
        pref = UserPreference.objects.filter(user=user).first()
        if pref and pref.encrypted_backup_key:
            return pref.encrypted_backup_key
        # Fallback to global key
        key = getattr(settings, 'ENCRYPTION_KEY', None)
        if not key:
            key = base64.urlsafe_b64encode(os.urandom(32)).decode()
        return key

    def encrypt_data(self, data, key):
        """Encrypt data using Fernet."""
        f = Fernet(key.encode())
        json_data = json.dumps(data, default=str)
        return f.encrypt(json_data.encode()).decode()

    def create_backup(self, user):
        """Create backup for a single user."""
        self.stdout.write(f'Creating backup for user: {user.username}')

        # Collect user data
        data = {
            'user': {
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'date_joined': user.date_joined,
            },
            'preferences': {},
            'tasks': [],
            'reminders': [],
            'projects': [],
            'goals': [],
            'meetings': [],
        }

        # User preferences
        pref = UserPreference.objects.filter(user=user).first()
        if pref:
            data['preferences'] = {
                'role': pref.role,
                'daily_goal_tasks': pref.daily_goal_tasks,
                'work_start_hour': pref.work_start_hour,
                'work_end_hour': pref.work_end_hour,
                'peak_period': pref.peak_period,
                'theme': pref.theme,
                'email_notifications': pref.email_notifications,
                'notify_minutes_before': pref.notify_minutes_before,
                'minimal_dashboard': pref.minimal_dashboard,
            }

        # Tasks
        for task in Task.objects.filter(user=user):
            data['tasks'].append({
                'title': task.title,
                'description': task.description,
                'deadline': task.deadline,
                'priority': task.priority,
                'category': task.category,
                'estimated_minutes': task.estimated_minutes,
                'is_completed': task.is_completed,
                'completed_at': task.completed_at,
                'scheduled_start': task.scheduled_start,
                'recurrence': task.recurrence,
                'recurrence_end': task.recurrence_end,
                'sla_hours': task.sla_hours,
                'created_at': task.created_at,
            })

        # Other data
        data['reminders'] = list(Reminder.objects.filter(user=user).values())
        data['projects'] = list(Project.objects.filter(user=user).values())
        data['goals'] = list(Goal.objects.filter(user=user).values())
        data['meetings'] = list(Meeting.objects.filter(user=user).values())

        # Encrypt if requested
        backup_data = json.dumps(data, default=str, indent=2)
        if self.encrypt:
            key = self.get_encryption_key(user)
            backup_data = self.encrypt_data(data, key)

        # Create backup record
        backup = Backup.objects.create(
            user=user,
            backup_type='AUTO',
            encrypted_data=backup_data if self.encrypt else '',
            size_bytes=len(backup_data.encode()),
            status='COMPLETED'
        )

        # Save to file if not encrypted
        if not self.encrypt:
            backup_dir = os.path.join(settings.BASE_DIR, 'backups')
            os.makedirs(backup_dir, exist_ok=True)
            filename = f"{user.username}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json.gz"
            filepath = os.path.join(backup_dir, filename)

            with gzip.open(filepath, 'wt', encoding='utf-8') as f:
                f.write(backup_data)

            backup.file_path = filepath
            backup.save()

        self.stdout.write(self.style.SUCCESS(f'Backup created for {user.username}'))

    def handle(self, *args, **options):
        username = options['user']
        days = options['days']
        self.encrypt = options['encrypt']

        if username:
            try:
                user = User.objects.get(username=username)
                self.create_backup(user)
            except User.DoesNotExist:
                self.stderr.write(f'User {username} not found')
                return
        else:
            # Backup users active in last N days
            cutoff = timezone.now() - timedelta(days=days)
            users = User.objects.filter(
                models.Q(tasks__updated_at__gte=cutoff) |
                models.Q(last_login__gte=cutoff)
            ).distinct()

            for user in users:
                try:
                    self.create_backup(user)
                except Exception as e:
                    self.stderr.write(f'Failed to backup {user.username}: {e}')

        # Clean up old backups (keep last 10 per user)
        for user in User.objects.all():
            old_backups = Backup.objects.filter(user=user).order_by('-created_at')[10:]
            for backup in old_backups:
                if backup.file_path and os.path.exists(backup.file_path):
                    os.remove(backup.file_path)
                backup.delete()

        self.stdout.write(self.style.SUCCESS('Auto backup completed'))