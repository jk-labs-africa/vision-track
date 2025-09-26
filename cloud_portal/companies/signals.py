import logging

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Employee

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=Employee)
def invalidate_embedding_on_photo_change(sender, instance, **kwargs):
    """Clear the face embedding whenever the reference photo is replaced."""
    if not instance.pk:
        return

    try:
        previous = Employee.objects.get(pk=instance.pk)
        if previous.photo != instance.photo:
            instance.face_embedding = None
            instance.embedding_generated_at = None
    except Employee.DoesNotExist:
        pass


@receiver(post_save, sender=Employee)
def auto_generate_embedding(sender, instance, created, **kwargs):
    """Trigger embedding generation after a photo is saved without an existing embedding."""
    if kwargs.get("raw", False):
        return

    if instance.photo and not instance.face_embedding:
        try:
            instance.generate_embedding()
            logger.info("Embedding generated for employee: %s", instance.full_name)
        except Exception as exc:
            logger.error(
                "Failed to generate embedding for %s: %s", instance.full_name, exc
            )
