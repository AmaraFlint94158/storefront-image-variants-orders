import json
import os
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(Exception):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, base_url="https://api.infrai.cc/v1"):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = json.dumps(body).encode() if body is not None else None
        for attempt in range(4):
            request = Request(
                self.base_url + path,
                data=payload,
                method=method,
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
            except HTTPError as exc:
                status = exc.code
                raw = exc.read()
                if status == 429 and attempt < 3:
                    time.sleep(float(exc.headers.get("Retry-After", 2 ** attempt)))
                    continue
                if status >= 500 and attempt < 3:
                    time.sleep(2 ** attempt)
                    continue
            except URLError:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
                continue
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_FAILED"), error, status)
            return envelope
        raise RuntimeError("request did not complete")

    def upload_presigned(self, url: str, content: bytes, content_type: str) -> None:
        request = Request(url, data=content, method="PUT", headers={"Content-Type": content_type})
        with urlopen(request, timeout=30):
            pass


def upload_image(client: InfraiClient, image: str, filename: str) -> str:
    result = client.request("POST", "/image/upload", {"file": image, "filename": filename})
    data = result["data"]
    return data.get("image_id") or data["id"]


def delete_image(client: InfraiClient, image_id: str) -> None:
    client.request("DELETE", f"/image/delete/{image_id}")


def create_variant(client: InfraiClient, image_id: str, width: int, height: int) -> dict[str, Any]:
    return client.request(
        "POST", "/image/resize",
        {"image": {"image_id": image_id}, "width": width, "height": height, "fit": "cover", "enlarge": False, "format": "jpeg", "store": True},
    )["data"]


def create_receipt(client: InfraiClient, bucket: str, key: str) -> None:
    result = client.request("POST", f"/storage/object/presign/{bucket}/{key}", {"op": "put", "content_type": "application/pdf"})
    upload_url = result["data"].get("url")
    if not upload_url or not hasattr(client, "upload_presigned"):
        return
    client.upload_presigned(upload_url, b"%PDF-1.4\n% storefront receipt\n", "application/pdf")


def delete_object(client: InfraiClient, bucket: str, key: str) -> None:
    client.request("DELETE", f"/storage/object/delete/{bucket}/{key}")


def receipt_url(client: InfraiClient, bucket: str, key: str) -> str:
    result = client.request("POST", f"/storage/object/presign/{bucket}/{key}", {"op": "get", "expires_seconds": 900})
    return result["data"]["url"]
