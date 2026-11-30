from django.db import migrations, models


CATEGORY_CHOICES = (
    ('pipe', 'لوله'),
    ('drip_tape', 'نوار تیپ'),
    ('fertilizer', 'کود'),
    ('pesticide', 'سم'),
    ('polyethylene_pipe', 'لوله پلی اتیلن'),
)


def convert_category_labels(apps, schema_editor):
    product = apps.get_model('shop', 'Product')
    products = product.objects.using(schema_editor.connection.alias)
    for value, label in CATEGORY_CHOICES:
        products.filter(category=label).update(category=value)
    products.filter(category='لوله پلی‌اتیلن').update(category='polyethylene_pipe')


class Migration(migrations.Migration):
    dependencies = [
        ('shop', '0002_product_category_product_image'),
    ]

    operations = [
        migrations.AlterField(
            model_name='product',
            name='category',
            field=models.CharField(blank=True, choices=CATEGORY_CHOICES, max_length=100),
        ),
        migrations.RunPython(convert_category_labels, migrations.RunPython.noop),
    ]
