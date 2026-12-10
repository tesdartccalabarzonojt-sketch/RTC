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
        return self.name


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


@receiver(post_delete, sender=DatasetEntry)
def delete_workbook_file(sender, instance, **kwargs):
    """Remove the stored workbook when its dataset entry is deleted."""
    if instance.workbook:
        instance.workbook.delete(save=False)
