import base64
import os

from .infrai_client import InfraiClient
from .storefront_orders import CatalogImage, OrderRequest, fulfill_order


def main() -> None:
    # A real 1x1 PNG keeps the documented smoke test self-contained.
    image = base64.b64encode(
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDAT\x08\xd7c\xf8\xcf\xc0\xf0\x1f\x00\x05\x00\x01\xff\x89\x99=\x1d\x00\x00\x00\x00IEND\xaeB`\x82"
    ).decode()
    customer_email = os.environ["STOREFRONT_CUSTOMER_EMAIL"]
    result = fulfill_order(
        InfraiClient(),
        OrderRequest("order-1042", customer_email, CatalogImage(image, "linen-shirt.png")),
    )
    print(result["status"], sorted(result["variants"]), result["receipt_url"])


if __name__ == "__main__":
    main()
