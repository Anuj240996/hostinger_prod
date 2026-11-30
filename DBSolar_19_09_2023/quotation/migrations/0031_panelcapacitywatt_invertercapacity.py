from decimal import Decimal, InvalidOperation

from django.db import migrations, models


def seed_capacity_masters(apps, schema_editor):
    PanelCapacityWatt = apps.get_model('quotation', 'PanelCapacityWatt')
    InverterCapacity = apps.get_model('quotation', 'InverterCapacity')
    Quotation = apps.get_model('quotation', 'Quotation')

    try:
        for raw in (
            Quotation.objects.exclude(panel_capacity_watt__isnull=True)
            .exclude(panel_capacity_watt='')
            .values_list('panel_capacity_watt', flat=True)
            .distinct()
        ):
            value = str(raw).strip()
            if value:
                PanelCapacityWatt.objects.get_or_create(capacity=value)
    except Exception:
        pass

    if not PanelCapacityWatt.objects.exists():
        for value in ('540', '550', '575'):
            PanelCapacityWatt.objects.get_or_create(capacity=value)

    try:
        for raw in (
            Quotation.objects.exclude(inv_capacity_kw__isnull=True)
            .values_list('inv_capacity_kw', flat=True)
            .distinct()
        ):
            try:
                value = Decimal(str(raw))
            except (InvalidOperation, TypeError, ValueError):
                continue
            InverterCapacity.objects.get_or_create(capacity=value)
    except Exception:
        pass

    if not InverterCapacity.objects.exists():
        for value in (Decimal('3.30'), Decimal('5.00'), Decimal('10.00')):
            InverterCapacity.objects.get_or_create(capacity=value)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('quotation', '0030_quotationmaster_default_industrial_pdf_template'),
    ]

    operations = [
        migrations.CreateModel(
            name='PanelCapacityWatt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('capacity', models.CharField(max_length=50, unique=True)),
            ],
            options={
                'verbose_name': 'Panel capacity (watt)',
                'verbose_name_plural': 'Panel capacities (watt)',
                'ordering': ['capacity'],
            },
        ),
        migrations.CreateModel(
            name='InverterCapacity',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('capacity', models.DecimalField(decimal_places=2, max_digits=6, unique=True)),
            ],
            options={
                'verbose_name': 'Inverter capacity (kW)',
                'verbose_name_plural': 'Inverter capacities (kW)',
                'ordering': ['capacity'],
            },
        ),
        migrations.RunPython(seed_capacity_masters, noop_reverse),
    ]
