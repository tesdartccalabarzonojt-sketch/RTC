"""Seed the office registry used for staff edit permissions."""

from django.db import migrations

OFFICES = [
    (
        'monitoring',
        'Monitoring of Training Implementation',
        'Training implementation records',
    ),
    ('scholarship', 'Scholarship Slots', 'Approved scholarship slot records'),
    ('learners', 'Learner Records', 'Learner record registry'),
    ('programs', 'Programs', 'Approved, implemented, and on-going programs'),
    ('special-clients', 'Special Clients', 'Special client groups and totals'),
    ('assessment', 'Assessment', 'Competency assessment datasets'),
    ('utpras', 'UTPRAS', 'Audited qualifications in UTPRAS'),
]


def seed_offices(apps, schema_editor):
    Office = apps.get_model('my_app', 'Office')
    for key, name, description in OFFICES:
        Office.objects.update_or_create(
            key=key,
            defaults={'name': name, 'description': description},
        )


def remove_offices(apps, schema_editor):
    Office = apps.get_model('my_app', 'Office')
    Office.objects.filter(key__in=[key for key, _, _ in OFFICES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('my_app', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_offices, remove_offices),
    ]
