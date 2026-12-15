from django.db import migrations


def clear_rtc_meet_data(apps, schema_editor):
    ActionItem = apps.get_model('my_app', 'ActionItem')
    Meeting = apps.get_model('my_app', 'Meeting')
    ActionItem.objects.all().delete()
    Meeting.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('my_app', '0006_seed_rtc_meet'),
    ]

    operations = [
        migrations.RunPython(clear_rtc_meet_data, migrations.RunPython.noop),
    ]
