from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('auth_user', '0003_user_verification_and_phone_change'),
    ]

    operations = [
        migrations.RemoveField(model_name='user', name='is_auth'),
    ]
