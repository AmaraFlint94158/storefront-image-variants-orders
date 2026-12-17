from dataclasses import dataclass
from typing import Any

from .infrai_client import InfraiClient, create_receipt, create_variant, delete_image, delete_object, receipt_url, upload_image


@dataclass(frozen=True)
class CatalogImage:
    image: str
    filename: str


@dataclass(frozen=True)
class OrderRequest:
    order_id: str
    customer_email: str
    product_image: CatalogImage


def crop_variants(client: InfraiClient, image_id: str) -> dict[str, Any]:
    sizes = {"listing": (800, 1000), "square": (800, 800), "wide": (1200, 675)}
    return {name: create_variant(client, image_id, width, height) for name, (width, height) in sizes.items()}


def fulfill_order(client: InfraiClient, request: OrderRequest, bucket: str = "storefront-receipts") -> dict[str, Any]:
    image_id = upload_image(client, request.product_image.image, request.product_image.filename)
    receipt_key = f"orders/{request.order_id}/receipt.pdf"
    receipt_created = False
    try:
        variants = crop_variants(client, image_id)
        create_receipt(client, bucket, receipt_key)
        receipt_created = True
        return {
            "order_id": request.order_id,
            "status": "fulfilled",
            "customer_email": request.customer_email,
            "variants": variants,
            "receipt_url": receipt_url(client, bucket, receipt_key),
            "customer_update": f"Order {request.order_id} is ready to ship.",
        }
    finally:
        if receipt_created:
            delete_object(client, bucket, receipt_key)
        delete_image(client, image_id)
