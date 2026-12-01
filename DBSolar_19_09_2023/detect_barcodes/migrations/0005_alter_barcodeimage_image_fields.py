from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('detect_barcodes', '0004_fix_barcodeimage_id_sequences'),
    ]

    operations = [
        migrations.AlterField(
            model_name='barcodeimage',
            name='barcode_path',
            field=models.ImageField(blank=True, null=True, upload_to='static/barcode_images'),
        ),
        migrations.AlterField(
            model_name='barcodeimage',
            name='barcode_type',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AlterField(
            model_name='barcodeimage',
            name='image',
            field=models.ImageField(blank=True, null=True, upload_to='static/barcode_images'),
        ),
    ]
