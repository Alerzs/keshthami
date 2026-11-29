from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0003_agronomist_optional'),
    ]

    operations = [
        migrations.AddField(
            model_name='investmentcredit',
            name='birth_certificate_image',
            field=models.FileField(
                blank=True,
                upload_to='finance/investment_credits/birth_certificates/%Y/%m/',
                verbose_name='birth certificate image',
            ),
        ),
        migrations.AddField(
            model_name='investmentcredit',
            name='national_id_card_image',
            field=models.FileField(
                blank=True,
                upload_to='finance/investment_credits/national_id_cards/%Y/%m/',
                verbose_name='national ID card image',
            ),
        ),
    ]
