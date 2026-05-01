from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import Task, Reminder, Project, UserPreference, Goal, Meeting


class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True,
        widget=forms.EmailInput(attrs={'class': 'ss-input', 'placeholder': 'you@email.com'}))
    first_name = forms.CharField(max_length=30, required=True,
        widget=forms.TextInput(attrs={'class': 'ss-input', 'placeholder': 'Your name'}))

    class Meta:
        model = User
        fields = ('username', 'first_name', 'email', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'ss-input', 'placeholder': 'Choose a username'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ('password1', 'password2'):
            self.fields[f].widget.attrs.update({'class': 'ss-input', 'placeholder': '••••••'})

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(
        attrs={'class': 'ss-input', 'placeholder': 'Username'}))
    password = forms.CharField(widget=forms.PasswordInput(
        attrs={'class': 'ss-input', 'placeholder': '••••••'}))


class TaskForm(forms.ModelForm):
    deadline = forms.DateTimeField(required=False,
        input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local', 'class': 'ss-input'}))
    recurrence_end = forms.DateField(required=False,
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(
            attrs={'type': 'date', 'class': 'ss-input'}))

    class Meta:
        model = Task
        fields = ('title', 'description', 'deadline', 'estimated_minutes',
                  'category', 'priority', 'auto_priority',
                  'recurrence', 'recurrence_end', 'project', 'sla_hours')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'ss-input',
                'placeholder': 'e.g. Reply to client emails'}),
            'description': forms.Textarea(attrs={'class': 'ss-input',
                'rows': 3, 'placeholder': 'Optional details'}),
            'estimated_minutes': forms.NumberInput(attrs={'class': 'ss-input',
                'min': 5, 'step': 5}),
            'category': forms.Select(attrs={'class': 'ss-input ss-select'}),
            'priority': forms.Select(attrs={'class': 'ss-input ss-select'}),
            'recurrence': forms.Select(attrs={'class': 'ss-input ss-select'}),
            'project': forms.Select(attrs={'class': 'ss-input ss-select'}),
            'sla_hours': forms.NumberInput(attrs={'class': 'ss-input',
                'min': 1, 'placeholder': 'e.g. 24'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['project'].queryset = Project.objects.filter(user=user)
            self.fields['project'].empty_label = '— No project —'


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ('name', 'color')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'ss-input',
                'placeholder': 'e.g. Thesis, Marketing Q3'}),
            'color': forms.Select(attrs={'class': 'ss-input ss-select'}),
        }


class ReminderForm(forms.ModelForm):
    remind_at = forms.DateTimeField(input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local', 'class': 'ss-input'}))

    class Meta:
        model = Reminder
        fields = ('title', 'remind_at', 'icon', 'notes')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'ss-input',
                'placeholder': 'e.g. Dentist appointment'}),
            'icon': forms.Select(attrs={'class': 'ss-input ss-select'}),
            'notes': forms.Textarea(attrs={'class': 'ss-input',
                'rows': 2, 'placeholder': 'Optional notes'}),
        }


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'ss-input'}),
            'last_name': forms.TextInput(attrs={'class': 'ss-input'}),
            'email': forms.EmailInput(attrs={'class': 'ss-input'}),
        }


class PreferencesForm(forms.ModelForm):
    """Energy + UI preferences edited from the profile page."""
    class Meta:
        model = UserPreference
        fields = ('work_start_hour', 'work_end_hour', 'peak_period',
                  'daily_goal_tasks', 'minimal_dashboard',
                  'email_notifications', 'notify_minutes_before')
        widgets = {
            'work_start_hour': forms.NumberInput(attrs={
                'class': 'ss-input', 'min': 0, 'max': 23}),
            'work_end_hour': forms.NumberInput(attrs={
                'class': 'ss-input', 'min': 1, 'max': 24}),
            'peak_period': forms.Select(attrs={'class': 'ss-input ss-select'}),
            'daily_goal_tasks': forms.NumberInput(attrs={
                'class': 'ss-input', 'min': 1, 'max': 50}),
            'notify_minutes_before': forms.NumberInput(attrs={
                'class': 'ss-input', 'min': 0, 'max': 1440}),
        }

    def clean(self):
        cleaned = super().clean()
        s = cleaned.get('work_start_hour')
        e = cleaned.get('work_end_hour')
        if s is not None and e is not None and e <= s:
            self.add_error('work_end_hour',
                           'Work-day end must be after the start hour.')
        return cleaned


class GoalForm(forms.ModelForm):
    target_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date', 'class': 'ss-input'}))

    class Meta:
        model = Goal
        fields = ('title', 'description', 'target_date', 'progress')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'ss-input', 'placeholder': 'e.g. Complete certification'}),
            'description': forms.Textarea(attrs={'class': 'ss-input', 'rows': 3}),
            'progress': forms.NumberInput(attrs={'class': 'ss-input', 'min': 0, 'max': 100}),
        }


class MeetingForm(forms.ModelForm):
    start_time = forms.DateTimeField(widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'ss-input'}))
    end_time = forms.DateTimeField(widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'ss-input'}))

    class Meta:
        model = Meeting
        fields = ('title', 'start_time', 'end_time', 'location', 'notes')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'ss-input', 'placeholder': 'e.g. Team standup'}),
            'location': forms.TextInput(attrs={'class': 'ss-input'}),
            'notes': forms.Textarea(attrs={'class': 'ss-input', 'rows': 2}),
        }
