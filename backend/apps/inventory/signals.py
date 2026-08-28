from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import StockMovement


@receiver(post_save, sender=StockMovement)
def handle_stock_movement(sender, instance: StockMovement, created, **kwargs):
    if not created or instance.posted:
        return

    stock_level, _ = instance.item.stock_levels.get_or_create(
        branch=instance.branch, defaults={"average_cost": instance.unit_cost}
    )
    stock_level.deduct(instance.quantity)

    if instance.type == StockMovement.Type.WASTAGE:
        from apps.ledger.posting_engine import post_wastage
        post_wastage(instance)

    instance.posted = True
    instance.save(update_fields=["posted"])

