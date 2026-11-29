import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0002_rename_monthly_profit_amount_to_percent'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name='cooperativecultivationcredit',
            name='agronomist',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='cooperative_cultivation_assessments',
                to=settings.AUTH_USER_MODEL,
                verbose_name='agronomist',
            ),
        ),
        migrations.AlterField(
            model_name='productcredit',
            name='agronomist',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='product_credit_assessments',
                to=settings.AUTH_USER_MODEL,
                verbose_name='agronomist',
            ),
        ),
    ]
