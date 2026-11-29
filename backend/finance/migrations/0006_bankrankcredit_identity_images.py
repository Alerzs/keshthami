from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0005_land_address_and_area'),
    ]

    operations = [
        migrations.AddField(
            model_name='bankrankcredit',
            name='birth_certificate_image',
            field=models.FileField(
                blank=True,
                upload_to='finance/bank_rank_credits/birth_certificates/%Y/%m/',
                verbose_name='birth certificate image',
            ),
        ),
        migrations.AddField(
            model_name='bankrankcredit',
            name='national_id_card_image',
            field=models.FileField(
                blank=True,
                upload_to='finance/bank_rank_credits/national_id_cards/%Y/%m/',
                verbose_name='national ID card image',
            ),
        ),
    ]
