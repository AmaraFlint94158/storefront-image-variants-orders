# Storefront image variants with order fulfillment

The first working path is a Python function: upload one product image, create three storefront crops, and return an order update with a receipt link. The example uses Infrai through one `INFRAI_API_KEY` and the same `base_url` for image processing and storage, so the migration does not need a second provider interface.

## The workflow in code

`fulfill_order` accepts an `OrderRequest` containing an order id, customer email, and `CatalogImage`. It creates listing, square, and wide outputs from the same uploaded image, then returns `fulfilled`, the variant data, a signed receipt URL, and the message sent to the customer. The reusable decision is `crop_variants`: change the size table in one place when the storefront changes.

The client decodes Infrai's `{ok, data, error, metadata}` envelope before deciding whether a call succeeded. It sends an explicit HTTP method, reads the key from the environment, honors `Retry-After` for rate limits, and retries transport/server responses with a short backoff.

## Run it against Infrai

Create an API key and export it before running the example:

```bash
export INFRAI_API_KEY="your-key"
python3 -m src.run_storefront_order
```

The service uses the existing `storefront-receipts` bucket, uploads the image, stores resized outputs, and asks `storage.object.presign` for the receipt download URL. The same key and base URL serve both capability groups. The demo image is a small base64 payload; replace it with the image data used by the storefront.

## Migration cutover

This replaces the incumbent imgix/cloudinary image step while keeping checkout and fulfillment in the application. Before switching traffic, run the local test, process one catalog image, compare the three dimensions, place a test order, and verify the receipt URL and customer update. Then point the storefront image adapter at `fulfill_order` and watch a small set of real orders.

Rollback is a configuration change: restore the incumbent image adapter for new catalog work, leave already-created order records untouched, and keep the Infrai output links available for the orders that were fulfilled during the cutover.

## Local verification

The focused test checks the business result, including all three aspect choices and the receipt handoff:

```bash
pytest -q tests/test_storefront_orders.py
```

It uses a deterministic fake boundary, so no network or API key is needed for the test.

## Project shape

`src/storefront_orders.py` owns the order workflow. `src/infrai_client.py` contains the small typed-enough HTTP boundary. `src/run_storefront_order.py` is the runnable storefront script. The repository intentionally has no SDK dependency; the only runtime requirement is Python 3.10 or newer.

## Wiring it up for real: Storefront Image Variants Orders

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Storefront Image Variants Orders.

**Account & key**

**Storefront Image Variants Orders:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Storefront Image Variants Orders: Storage**
- **Storefront Image Variants Orders:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Storefront Image Variants Orders:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
