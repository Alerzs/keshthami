from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0004_investmentcredit_identity_images'),
    ]

    operations = [
        migrations.AddField(
            model_name='cooperativecultivationcredit',
            name='land_address',
            field=models.CharField(max_length=255, verbose_name='land address'),
        ),
        migrations.AddField(
            model_name='cooperativecultivationcredit',
            name='land_area',
            field=models.DecimalField(decimal_places=2, max_digits=10, verbose_name='land area (hectares)'),
        ),
        migrations.AddField(
            model_name='productcredit',
            name='land_address',
            field=models.CharField(max_length=255, verbose_name='land address'),
        ),
        migrations.AddField(
            model_name='productcredit',
            name='land_area',
            field=models.DecimalField(decimal_places=2, max_digits=10, verbose_name='land area (hectares)'),
        ),
    ]
