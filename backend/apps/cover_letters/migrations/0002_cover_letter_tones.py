import django.core.validators
from django.db import migrations, models

# Phase 15 used friendly and confident. Their closest Phase 19 tones are enthusiastic and
# professional. Formal is unchanged.
TONE_MAP = {"friendly": "enthusiastic", "confident": "professional"}


def map_old_tones(apps, schema_editor):
    CoverLetter = apps.get_model("cover_letters", "CoverLetter")
    for old, new in TONE_MAP.items():
        CoverLetter.objects.filter(tone=old).update(tone=new)


class Migration(migrations.Migration):
    dependencies = [
        ("cover_letters", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="coverletter",
            name="company_info",
            field=models.TextField(
                blank=True, validators=[django.core.validators.MaxLengthValidator(2000)]
            ),
        ),
        migrations.AddField(
            model_name="coverletter",
            name="variant",
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AlterField(
            model_name="coverletter",
            name="tone",
            field=models.CharField(
                choices=[
                    ("professional", "Professional"),
                    ("formal", "Formal"),
                    ("concise", "Concise"),
                    ("enthusiastic", "Enthusiastic"),
                    ("fresher", "Fresher"),
                    ("experienced", "Experienced professional"),
                ],
                default="professional",
                max_length=12,
            ),
        ),
        migrations.RunPython(map_old_tones, migrations.RunPython.noop),
    ]
