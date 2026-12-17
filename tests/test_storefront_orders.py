from src.storefront_orders import CatalogImage, OrderRequest, fulfill_order


class FakeClient:
    def __init__(self):
        self.calls = []

    def request(self, method, path, body=None):
        self.calls.append((method, path, body))
        if path == "/storage/object/presign/storefront-receipts/orders/order-7/receipt.pdf":
            return {"ok": True, "data": {"url": "https://download.example/receipt"}}
        if path == "/image/upload":
            return {"ok": True, "data": {"id": "image-7"}}
        if path == "/image/resize":
            return {"ok": True, "data": {"url": "https://cdn.example/variant.jpg"}}
        return {"ok": True, "data": {}}


def test_order_fulfillment_creates_three_storefront_shapes_and_receipt():
    client = FakeClient()
    result = fulfill_order(client, OrderRequest("order-7", "shopper@example.com", CatalogImage("base64", "shoe.jpg")))

    assert result["status"] == "fulfilled"
    assert set(result["variants"]) == {"listing", "square", "wide"}
    assert result["receipt_url"] == "https://download.example/receipt"
    resize_calls = [call for call in client.calls if call[1] == "/image/resize"]
    assert [(call[2]["width"], call[2]["height"]) for call in resize_calls] == [(800, 1000), (800, 800), (1200, 675)]
