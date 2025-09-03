from django.db import migrations

class Migration(migrations.Migration):
    dependencies = [
        ('poi', '0001_initial'),  # Replace with your latest migration
    ]

    operations = [
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS poi_poi_external_id_idx ON poi_poi(external_id);",
            reverse_sql="DROP INDEX IF EXISTS poi_poi_external_id_idx;"
        ),
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS poi_poi_category_idx ON poi_poi(category);",
            reverse_sql="DROP INDEX IF EXISTS poi_poi_category_idx;"
        ),
        migrations.RunSQL(
            "CREATE INDEX IF NOT EXISTS poi_poi_avg_rating_idx ON poi_poi(avg_rating);",
            reverse_sql="DROP INDEX IF EXISTS poi_poi_avg_rating_idx;"
        ),
    ]