# Generated migration to remove Plant and Variety models

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('farms', '0005_farmmaintenance'),
    ]

    operations = [
        migrations.DeleteModel(
            name='Variety',
        ),
        migrations.DeleteModel(
            name='Plant',
        ),
    ]
