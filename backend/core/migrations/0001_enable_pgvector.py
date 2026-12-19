from django.db import migrations

# pgvector provides the `vector` type used for embeddings. The extension must exist before any
# model declares a vector column, so it is created in the first core migration.


class Migration(migrations.Migration):
    initial = True

    dependencies: list[tuple[str, str]] = []

    operations = [
        migrations.RunSQL(
            sql="CREATE EXTENSION IF NOT EXISTS vector;",
            reverse_sql="DROP EXTENSION IF EXISTS vector;",
        ),
    ]
