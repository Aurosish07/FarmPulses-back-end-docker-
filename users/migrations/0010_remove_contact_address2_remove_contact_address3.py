# Generated migration to remove address2 and address3 from Contact model

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0009_seed_default_permissions'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='contact',
            name='address2',
        ),
        migrations.RemoveField(
            model_name='contact',
            name='address3',
        ),
    ]
