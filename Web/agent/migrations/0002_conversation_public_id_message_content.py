# Conversation public_id, expanded message roles, optional message content

import uuid

from django.db import migrations, models


def assign_conversation_public_ids(apps, schema_editor):
    Conversation = apps.get_model("agent", "Conversation")
    for conversation in Conversation.objects.filter(public_id__isnull=True):
        conversation.public_id = uuid.uuid4()
        conversation.save(update_fields=["public_id"])


class Migration(migrations.Migration):

    dependencies = [
        ("agent", "0001_chat_history"),
    ]

    operations = [
        migrations.AddField(
            model_name="conversation",
            name="public_id",
            field=models.UUIDField(db_index=True, default=uuid.uuid4, null=True),
        ),
        migrations.RunPython(assign_conversation_public_ids, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="conversation",
            name="public_id",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.AlterField(
            model_name="message",
            name="content",
            field=models.TextField(blank=True, default=""),
        ),
    ]
