from django.conf import settings
from django.db import models
from django.utils import timezone
from datetime import timedelta
from cryptography.fernet import Fernet
import base64
import os


class EncryptedField(models.TextField):
    """A field that encrypts/decrypts data automatically."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def get_encryption_key(self):
        """Get or create encryption key from settings."""
        key = getattr(settings, 'ENCRYPTION_KEY', None)
        if not key:
            # Generate a key if not set (for development)
            key = base64.urlsafe_b64encode(os.urandom(32)).decode()
        return key
    
    def encrypt(self, value):
        if value is None:
            return None
        f = Fernet(self.get_encryption_key().encode())
        return f.encrypt(str(value).encode()).decode()
    
    def decrypt(self, value):
        if value is None:
            return None
        try:
            f = Fernet(self.get_encryption_key().encode())
            return f.decrypt(value.encode()).decode()
        except:
            # If decryption fails, return the original value
            return value
    
    def from_db_value(self, value, expression, connection):
        return self.decrypt(value)
    
    def to_python(self, value):
        if value is None:
            return value
        return self.decrypt(value)
    
    def get_prep_value(self, value):
        return self.encrypt(value)


class Project(models.Model):
    """Group related tasks (e.g. 'Thesis', 'Marketing Q3')."""
    COLOR_CHOICES = [
        ('blue', 'Blue'), ('green', 'Green'), ('orange', 'Orange'),
        ('purple', 'Purple'), ('red', 'Red'), ('teal', 'Teal'),
        ('pink', 'Pink'), ('gray', 'Gray'),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE, related_name='projects')
    name = models.CharField(max_length=80)
    color = models.CharField(max_length=10, choices=COLOR_CHOICES, default='blue')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        indexes = [models.Index(fields=['user', 'name'])]

    def __str__(self):
        return self.name

class Backup(models.Model):
    """Automated backups of user data."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='backups')
    backup_type = models.CharField(max_length=20, choices=[
        ('AUTO', 'Automatic'),
        ('MANUAL', 'Manual'),
        ('SYSTEM', 'System'),
    ], default='AUTO')
    file_path = models.FilePathField(path='backups/', blank=True)
    encrypted_data = models.TextField(blank=True)  # Encrypted backup data
    created_at = models.DateTimeField(auto_now_add=True)
    size_bytes = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=[
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ], default='PENDING')
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.backup_type} - {self.created_at}"

class Task(models.Model):
    PRIORITY_LOW = 'LOW'
    PRIORITY_MEDIUM = 'MEDIUM'
    PRIORITY_HIGH = 'HIGH'
    PRIORITY_CHOICES = [
        (PRIORITY_LOW, 'Low Priority'),
        (PRIORITY_MEDIUM, 'Medium Priority'),
        (PRIORITY_HIGH, 'High Priority'),
    ]

    CAT_WORK = 'WORK'
    CAT_PERSONAL = 'PERSONAL'
    CAT_HEALTH = 'HEALTH'
    CAT_OTHER = 'OTHER'
    CATEGORY_CHOICES = [
        (CAT_WORK, 'Work'),
        (CAT_PERSONAL, 'Personal'),
        (CAT_HEALTH, 'Health'),
        (CAT_OTHER, 'Other'),
    ]

    REPEAT_NONE = 'NONE'
    REPEAT_DAILY = 'DAILY'
    REPEAT_WEEKLY = 'WEEKLY'
    REPEAT_MONTHLY = 'MONTHLY'
    REPEAT_CHOICES = [
        (REPEAT_NONE, 'Does not repeat'),
        (REPEAT_DAILY, 'Daily'),
        (REPEAT_WEEKLY, 'Weekly'),
        (REPEAT_MONTHLY, 'Monthly'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='tasks')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    estimated_minutes = models.PositiveIntegerField(default=30,
        help_text='Estimated time to complete in minutes.')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES,
                                default=PRIORITY_MEDIUM)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES,
                                default=CAT_WORK)
    auto_priority = models.BooleanField(default=True,
        help_text='Let SmartSched compute the priority from the deadline.')
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    rescheduled_count = models.PositiveIntegerField(default=0)
    scheduled_start = models.DateTimeField(null=True, blank=True,
        help_text='Auto-scheduled start time computed by SmartSched.')
    deadline_notified_at = models.DateTimeField(null=True, blank=True,
        help_text='When the deadline-approaching email was sent.')
    recurrence = models.CharField(max_length=10, choices=REPEAT_CHOICES,
        default=REPEAT_NONE,
        help_text='Auto-create the next occurrence when this task is completed.')
    recurrence_end = models.DateField(null=True, blank=True,
        help_text='Stop creating new occurrences after this date.')
    project = models.ForeignKey(Project, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='tasks')
    sla_hours = models.PositiveIntegerField(null=True, blank=True,
        help_text='SLA: must be completed within N hours of being created.')
    snoozed_until = models.DateTimeField(null=True, blank=True,
        help_text='Hide this task from the active list until this time.')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['is_completed', 'deadline', '-priority']
        indexes = [
            models.Index(fields=['user', 'is_completed', 'deadline']),
            models.Index(fields=['user', 'project']),
            models.Index(fields=['user', 'deadline_notified_at']),
            models.Index(fields=['user', 'priority']),
            models.Index(fields=['user', 'category']),
            models.Index(fields=['user', 'scheduled_start']),
            models.Index(fields=['deadline']),
            models.Index(fields=['scheduled_start']),
            models.Index(fields=['is_completed', 'deadline']),
            models.Index(fields=['created_at']),
            models.Index(fields=['updated_at']),
        ]

    def __str__(self):
        return self.title

    def compute_priority(self):
        """Auto-priority: HIGH if deadline within 24h, MEDIUM if within 3 days,
        LOW if further out or no deadline."""
        if not self.deadline:
            return self.PRIORITY_LOW
        now = timezone.now()
        delta = self.deadline - now
        if delta <= timedelta(hours=24):
            return self.PRIORITY_HIGH
        if delta <= timedelta(days=3):
            return self.PRIORITY_MEDIUM
        return self.PRIORITY_LOW

    def save(self, *args, **kwargs):
        if self.auto_priority:
            self.priority = self.compute_priority()
        if self.is_completed and not self.completed_at:
            self.completed_at = timezone.now()
        if not self.is_completed:
            self.completed_at = None
        super().save(*args, **kwargs)

    @property
    def is_overdue(self):
        return (self.deadline and not self.is_completed
                and self.deadline < timezone.now())

    @property
    def deadline_label(self):
        if not self.deadline:
            return ''
        now = timezone.now()
        local = timezone.localtime(self.deadline)
        today = timezone.localdate()
        if local.date() == today:
            return f'Due: Today {local.strftime("%I:%M %p").lstrip("0")}'
        if local.date() == today + timedelta(days=1):
            return f'Due: Tomorrow {local.strftime("%I:%M %p").lstrip("0")}'
        return local.strftime('%b %d, %Y, %I:%M %p').replace(' 0', ' ')

    @property
    def priority_label(self):
        return dict(self.PRIORITY_CHOICES).get(self.priority, '')

    @property
    def recurrence_label(self):
        return dict(self.REPEAT_CHOICES).get(self.recurrence, '')

    @property
    def is_recurring(self):
        return self.recurrence and self.recurrence != self.REPEAT_NONE

    @property
    def sla_due_at(self):
        if not self.sla_hours or not self.created_at:
            return None
        return self.created_at + timedelta(hours=self.sla_hours)

    @property
    def sla_state(self):
        """One of 'safe', 'warn', 'breach' — drives the SLA badge color."""
        due = self.sla_due_at
        if not due or self.is_completed:
            return None
        remaining = (due - timezone.now()).total_seconds()
        if remaining < 0:
            return 'breach'
        # Less than 25% of total SLA window remaining → warn
        total = self.sla_hours * 3600
        if remaining < total * 0.25:
            return 'warn'
        return 'safe'

    @property
    def sla_remaining_label(self):
        due = self.sla_due_at
        if not due:
            return ''
        delta = due - timezone.now()
        secs = int(delta.total_seconds())
        if secs < 0:
            secs = -secs
            sign = '-'
        else:
            sign = ''
        h, rem = divmod(secs, 3600)
        m, _ = divmod(rem, 60)
        if h >= 24:
            return f'{sign}{h//24}d {h%24}h'
        if h:
            return f'{sign}{h}h {m}m'
        return f'{sign}{m}m'

    def next_occurrence_deadline(self):
        """Return the deadline for the next occurrence, or None if it stops."""
        if not self.is_recurring or not self.deadline:
            return None
        if self.recurrence == self.REPEAT_DAILY:
            nxt = self.deadline + timedelta(days=1)
        elif self.recurrence == self.REPEAT_WEEKLY:
            nxt = self.deadline + timedelta(days=7)
        elif self.recurrence == self.REPEAT_MONTHLY:
            # Add ~1 month preserving day-of-month where possible.
            y, m = self.deadline.year, self.deadline.month + 1
            if m > 12:
                y, m = y + 1, 1
            day = self.deadline.day
            # Clamp to last valid day of target month.
            from calendar import monthrange
            day = min(day, monthrange(y, m)[1])
            nxt = self.deadline.replace(year=y, month=m, day=day)
        else:
            return None
        if self.recurrence_end and nxt.date() > self.recurrence_end:
            return None
        return nxt


class Reminder(models.Model):
    REM_BELL = 'BELL'
    REM_FLAG = 'FLAG'
    REM_HEART = 'HEART'
    ICON_CHOICES = [
        (REM_BELL, 'Bell'),
        (REM_FLAG, 'Flag'),
        (REM_HEART, 'Heart'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='reminders')
    title = models.CharField(max_length=200)
    remind_at = models.DateTimeField()
    icon = models.CharField(max_length=10, choices=ICON_CHOICES, default=REM_BELL)
    notes = models.TextField(blank=True)
    email_sent_at = models.DateTimeField(null=True, blank=True,
        help_text='When the reminder email was delivered.')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['remind_at']

    def __str__(self):
        return self.title

    @property
    def display_when(self):
        local = timezone.localtime(self.remind_at)
        return local.strftime('%b %d, %Y, %I:%M %p').replace(' 0', ' ')


class UserPreference(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL,
                                on_delete=models.CASCADE,
                                related_name='preference')
    
    # Role-based access
    ROLE_USER = 'USER'
    ROLE_PREMIUM = 'PREMIUM'
    ROLE_ADMIN = 'ADMIN'
    ROLE_CHOICES = [
        (ROLE_USER, 'Regular User'),
        (ROLE_PREMIUM, 'Premium User'),
        (ROLE_ADMIN, 'Administrator'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_USER)
    
    two_factor_enabled = models.BooleanField(default=False)  # Changed to False for better UX
    two_factor_secret = EncryptedField(blank=True, null=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    
    daily_goal_tasks = models.PositiveIntegerField(default=5)
    work_start_hour = models.PositiveIntegerField(default=9)
    work_end_hour = models.PositiveIntegerField(default=18)
    PEAK_MORNING = 'MORNING'
    PEAK_AFTERNOON = 'AFTERNOON'
    PEAK_EVENING = 'EVENING'
    PEAK_CHOICES = [
        (PEAK_MORNING, 'Morning person (peak before noon)'),
        (PEAK_AFTERNOON, 'Afternoon focus (peak 12–5pm)'),
        (PEAK_EVENING, 'Night owl (peak after 5pm)'),
    ]
    peak_period = models.CharField(max_length=10, choices=PEAK_CHOICES,
                                   default=PEAK_MORNING)
    google_calendar_synced = models.BooleanField(default=False)  # Changed to False
    avatar_url = models.URLField(blank=True)
    email_notifications = models.BooleanField(default=True,
        help_text='Send reminders and deadline alerts by email.')
    notify_minutes_before = models.PositiveIntegerField(default=15,
        help_text='Send a deadline alert this many minutes before a task is due.')
    THEME_LIGHT = 'LIGHT'
    THEME_DARK = 'DARK'
    THEME_CHOICES = [(THEME_LIGHT, 'Light'), (THEME_DARK, 'Dark')]
    theme = models.CharField(max_length=6, choices=THEME_CHOICES, default=THEME_LIGHT)
    minimal_dashboard = models.BooleanField(default=False,
        help_text='Show a minimal dashboard with fewer elements.')
    
    # Security and encryption
    encrypted_backup_key = models.TextField(blank=True, null=True)  # For encrypted backups
    data_encryption_enabled = models.BooleanField(default=False)
    
    class Meta:
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['role']),
            models.Index(fields=['two_factor_enabled']),
        ]


class Goal(models.Model):
    """Track long-term goals with progress metrics."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE, related_name='goals')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    target_date = models.DateField()
    progress = models.PositiveIntegerField(default=0, help_text='Progress percentage (0-100)')
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['target_date']
        indexes = [
            models.Index(fields=['user', 'is_completed', 'target_date']),
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['target_date']),
        ]

    def __str__(self):
        return self.title


class Meeting(models.Model):
    """Scheduled meetings to avoid conflicts in auto-scheduling."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE, related_name='meetings')
    title = models.CharField(max_length=200)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    location = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['start_time']
        indexes = [
            models.Index(fields=['user', 'start_time']),
            models.Index(fields=['user', 'end_time']),
            models.Index(fields=['start_time']),
            models.Index(fields=['end_time']),
        ]

    def __str__(self):
        return self.title


class LoginActivity(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE,
                             related_name='login_activity')
    ip_address = models.CharField(max_length=64, blank=True)
    location = models.CharField(max_length=120, blank=True)
    device = models.CharField(max_length=120, blank=True)
    browser = models.CharField(max_length=60, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.user.username} @ {self.timestamp:%Y-%m-%d %H:%M}'


class PomodoroSession(models.Model):
    """A single Pomodoro work or break interval, optionally tied to a task."""
    KIND_WORK = 'WORK'
    KIND_BREAK = 'BREAK'
    KIND_CHOICES = [(KIND_WORK, 'Focus'), (KIND_BREAK, 'Break')]

    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE,
                             related_name='pomodoro_sessions')
    task = models.ForeignKey(Task, null=True, blank=True,
                             on_delete=models.SET_NULL,
                             related_name='pomodoro_sessions')
    kind = models.CharField(max_length=5, choices=KIND_CHOICES, default=KIND_WORK)
    started_at = models.DateTimeField(default=timezone.now)
    duration_seconds = models.PositiveIntegerField(default=1500)  # 25 minutes
    completed = models.BooleanField(default=False)

    class Meta:
        ordering = ['-started_at']
        indexes = [models.Index(fields=['user', 'started_at'])]

    def __str__(self):
        return f'{self.kind} {self.duration_seconds}s'
