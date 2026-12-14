"""Add the worksheet name used when a dataset is synced from Google Sheets."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('my_app', '0007_dataset_sheet_link'),
    ]

    operations = [
        migrations.AddField(
            model_name='datasetentry',
            name='sheet_tab',
            field=models.CharField(blank=True, max_length=120),
        ),
    ]
