from django.contrib import admin
from .models import Task, Reminder, UserPreference, LoginActivity, Project, Goal, Meeting


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'priority', 'category', 'deadline',
                    'is_completed')
    list_filter = ('priority', 'category', 'is_completed')
    search_fields = ('title', 'description', 'user__username')


admin.site.register(Reminder)
admin.site.register(Project)
admin.site.register(Goal)
admin.site.register(Meeting)
admin.site.register(UserPreference)
admin.site.register(LoginActivity)
