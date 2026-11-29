from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0006_bankrankcredit_identity_images'),
    ]

    operations = [
        migrations.AddField(
            model_name='investmentcredit',
            name='investment_start_date',
            field=models.DateField(blank=True, null=True, verbose_name='investment start date'),
        ),
    ]
