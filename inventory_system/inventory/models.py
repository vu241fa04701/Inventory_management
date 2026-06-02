from django.db import models
from django.conf import settings


class InventoryTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('add', 'Stock Added'),
        ('reduce', 'Stock Reduced'),
        ('adjust', 'Stock Adjusted'),
        ('sale', 'Sale'),
        ('return', 'Return'),
    ]

    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    quantity = models.IntegerField()
    previous_quantity = models.PositiveIntegerField()
    new_quantity = models.PositiveIntegerField()
    notes = models.TextField(blank=True)
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.product.name} - {self.get_transaction_type_display()} ({self.quantity})"
