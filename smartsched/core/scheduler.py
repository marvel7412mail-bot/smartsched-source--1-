"""SmartSched auto-schedule engine.

Sorts incomplete tasks by (priority weight, deadline urgency, energy boost),
then packs them into the user's working day starting from `now`, respecting
the estimated_minutes for each task and a configurable break between tasks.

Personalised per user via UserPreference.work_start_hour / work_end_hour /
peak_period — high-priority tasks are placed inside the peak window when
possible (energy-aware planning).
"""
from datetime import timedelta, time
from django.utils import timezone
from .models import Task, UserPreference, Meeting


PRIORITY_WEIGHT = {
    Task.PRIORITY_HIGH: 0,
    Task.PRIORITY_MEDIUM: 1,
    Task.PRIORITY_LOW: 2,
}

DEFAULT_WORK_START = 9
DEFAULT_WORK_END = 18
BREAK_MINUTES = 10


def _user_window(user):
    """Return (start_hour, end_hour, peak_period) for the user."""
    pref = UserPreference.objects.filter(user=user).first()
    if not pref:
        return DEFAULT_WORK_START, DEFAULT_WORK_END, UserPreference.PEAK_MORNING
    start = max(0, min(23, pref.work_start_hour))
    end = max(start + 1, min(24, pref.work_end_hour))
    return start, end, pref.peak_period


def _peak_range(start_h, end_h, peak):
    """Map a peak period preference onto an hour range inside the work day."""
    if peak == UserPreference.PEAK_MORNING:
        return start_h, min(12, end_h)
    if peak == UserPreference.PEAK_AFTERNOON:
        return max(start_h, 12), min(17, end_h)
    return max(start_h, 17), end_h


def _next_work_slot(dt, start_h, end_h):
    """Snap a datetime to the next working window."""
    local = timezone.localtime(dt)
    if local.hour < start_h:
        local = local.replace(hour=start_h, minute=0, second=0, microsecond=0)
    elif local.hour >= end_h:
        local = (local + timedelta(days=1)).replace(
            hour=start_h, minute=0, second=0, microsecond=0)
    return local


def autoschedule_for_user(user):
    """Recompute scheduled_start for every incomplete task of a user."""
    qs = list(Task.objects.filter(user=user, is_completed=False))
    # Refresh auto-priority for any tasks that opt-in.
    for t in qs:
        if t.auto_priority:
            new_p = t.compute_priority()
            if new_p != t.priority:
                t.priority = new_p
                Task.objects.filter(pk=t.pk).update(priority=new_p)

    start_h, end_h, peak = _user_window(user)
    peak_start, peak_end = _peak_range(start_h, end_h, peak)
    now_local = timezone.localtime(timezone.now())

    # Get upcoming meetings to avoid
    meetings = Meeting.objects.filter(
        user=user,
        start_time__gte=now_local,
        start_time__date__lte=(now_local + timedelta(days=7)).date()
    )

    def sort_key(t):
        deadline_score = (t.deadline or timezone.now() + timedelta(days=365)).timestamp()
        # High priority tasks get a tiny boost to land near peak hours.
        peak_boost = 0 if t.priority == Task.PRIORITY_HIGH else 1
        return (PRIORITY_WEIGHT.get(t.priority, 3), peak_boost, deadline_score)

    qs.sort(key=sort_key)

    cursor = _next_work_slot(timezone.now(), start_h, end_h)
    placed_high_in_peak = False
    for t in qs:
        cursor = _next_work_slot(cursor, start_h, end_h)
        proposed = cursor

        # Energy-aware: try to land the *first* high-priority task inside the
        # user's peak window today, if there's still room.
        if (not placed_high_in_peak
                and t.priority == Task.PRIORITY_HIGH
                and cursor.hour < peak_end):
            peak_start_dt = cursor.replace(hour=max(peak_start, cursor.hour),
                                            minute=0, second=0, microsecond=0)
            if peak_start_dt + timedelta(minutes=t.estimated_minutes) \
                    <= cursor.replace(hour=peak_end, minute=0):
                proposed = peak_start_dt
                placed_high_in_peak = True

        # Don't schedule past the deadline if we can avoid it.
        if t.deadline and proposed + timedelta(minutes=t.estimated_minutes) > t.deadline:
            earliest = max(now_local, proposed - timedelta(hours=2))
            proposed = _next_work_slot(earliest, start_h, end_h)

        # Avoid scheduling during meetings
        for meeting in meetings:
            if (proposed < meeting.end_time and
                proposed + timedelta(minutes=t.estimated_minutes) > meeting.start_time):
                # Shift to after the meeting
                proposed = meeting.end_time + timedelta(minutes=BREAK_MINUTES)
                proposed = _next_work_slot(proposed, start_h, end_h)

        Task.objects.filter(pk=t.pk).update(scheduled_start=proposed)
        cursor = proposed + timedelta(minutes=t.estimated_minutes + BREAK_MINUTES)

    return len(qs)
