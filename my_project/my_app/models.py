"""Accounts, offices, and editable datasets.

The RTC has two account roles: administrators (Django superusers) and staff.
Staff accounts carry a :class:`StaffProfile` that lists the offices they may
edit. Every workspace dataset stores the value parsed from its Excel workbook,
the workbook itself, and a short note, so an authorised account can download,
edit, and upload the numbers shown on the cards.
"""

from django.conf import settings
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .excel import upload_path


class Office(models.Model):
    """An RTC office whose datasets can be edited by assigned staff."""

    key = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        """Return the workspace-aligned name from the office registry."""
        from .offices import get_office

        config = get_office(self.key)
        return config['name'] if config else self.name


class StaffProfile(models.Model):
    """Links a staff account to the offices it may edit."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='staff_profile',
    )
    offices = models.ManyToManyField(
        Office,
        blank=True,
        related_name='staff_profiles',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('user__username',)

    def __str__(self):
        return f'{self.user.username} profile'


class DatasetEntry(models.Model):
    """Current value, workbook, and note for one dataset owned by an office."""

    office = models.ForeignKey(
        Office,
        on_delete=models.CASCADE,
        related_name='entries',
    )
    key = models.SlugField(max_length=60)
    value = models.CharField(max_length=120, blank=True)
    rows = models.JSONField(default=list, blank=True)
    workbook = models.FileField(upload_to=upload_path, blank=True)
    workbook_name = models.CharField(max_length=255, blank=True)
    sheet_url = models.URLField(max_length=500, blank=True)
    sheet_tab = models.CharField(max_length=120, blank=True)
    sheet_synced_at = models.DateTimeField(null=True, blank=True)
    note = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dataset_edits',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('office', 'key')
        ordering = ('office__name', 'key')

    def __str__(self):
        return f'{self.office.key}:{self.key}'


class Meeting(models.Model):
    """A formal RTC meeting recorded by staff and approved by an administrator.

    Staff accounts may register meetings, but only administrators may mark them
    approved. The approval fields record who signed off and when.
    """

    reference = models.CharField(max_length=32, unique=True)
    title = models.CharField(max_length=200)
    type = models.CharField(max_length=120)
    date = models.DateField()
    start = models.CharField(max_length=5, blank=True)
    end = models.CharField(max_length=5, blank=True)
    venue = models.CharField(max_length=200, blank=True)
    chair = models.CharField(max_length=120, blank=True)
    secretariat = models.CharField(max_length=120, blank=True)
    unit = models.CharField(max_length=160)
    purpose = models.TextField(blank=True)
    status = models.CharField(max_length=40, default='Conducted')
    approval = models.CharField(max_length=40, default='For Approval')
    minutes = models.URLField(blank=True)
    attendees = models.PositiveIntegerField(default=0)
    agenda = models.JSONField(default=list, blank=True)
    agreements = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rtc_meetings',
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rtc_meeting_approvals',
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-date', '-reference')

    def __str__(self):
        return f'{self.reference} — {self.title}'


class ActionItem(models.Model):
    """A commitment raised in a meeting, tracked to completion."""

    reference = models.CharField(max_length=24, unique=True)
    meeting = models.ForeignKey(
        Meeting,
        on_delete=models.CASCADE,
        related_name='action_items',
    )
    task = models.TextField()
    output = models.CharField(max_length=255, blank=True)
    owner = models.CharField(max_length=160)
    unit = models.CharField(max_length=160, blank=True)
    due = models.DateField()
    status = models.CharField(max_length=30, default='Not Started')
    progress = models.PositiveSmallIntegerField(default=0)
    priority = models.CharField(max_length=20, default='Medium')
    evidence = models.URLField(blank=True)
    latest_update = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rtc_action_updates',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('due', 'reference')

    def __str__(self):
        return f'{self.reference} — {self.task[:60]}'


@receiver(post_delete, sender=DatasetEntry)
def delete_workbook_file(sender, instance, **kwargs):
    """Remove the stored workbook when its dataset entry is deleted."""
    if instance.workbook:
        instance.workbook.delete(save=False)
