from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='investmentcredit',
            old_name='monthly_profit_amount',
            new_name='monthly_profit_percent',
        ),
        migrations.AlterField(
            model_name='investmentcredit',
            name='monthly_profit_percent',
            field=models.DecimalField(
                decimal_places=2,
                max_digits=5,
                verbose_name='monthly profit percent',
            ),
        ),
    ]
