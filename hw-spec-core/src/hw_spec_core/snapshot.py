"""Import recorded inventory and optionally refresh LCSC through its partner API."""

import csv
import hashlib
import json
import os
import secrets
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .bom import CODE_PATTERN
from .models import LCSC_SANDBOX_HOST, StockRecord, StockSnapshot

LCSC_HOSTS = {"production": "https://api.lcsc.com", "sandbox": f"https://{LCSC_SANDBOX_HOST}"}
KEYWORD_PATH = "/rest/api/agent/product/v1/keywordsearch"


def csv_snapshot(path: Path) -> StockSnapshot:
    records = []
    required = {"channel", "lcsc_id", "mpn", "available", "captured_at", "source"}
    optional = {"manufacturer", "package", "pin_count", "pitch_mm", "exposed_pad", "library", "environment"}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        if required - set(fields) or set(fields) - required - optional or len(set(fields)) != len(fields):
            raise ValueError("inventory CSV must use the documented header")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"wrong number of fields in inventory CSV row {reader.line_num}")
            values = {key: value.strip() for key, value in row.items() if value.strip()}
            try:
                for key in ("available", "pin_count"):
                    if key in values:
                        values[key] = int(values[key])
                package = {key: values.pop(key) for key in ("pin_count", "pitch_mm", "exposed_pad") if key in values}
                if "package" in values:
                    values["package"] = {"name": values["package"], **package}
                elif package:
                    raise ValueError("package details require a package name")
                records.append(StockRecord.model_validate(values))
            except ValueError as error:
                raise ValueError(f"invalid inventory CSV row {reader.line_num}: {error}") from None
    return StockSnapshot(schema_version="1.0", records=records)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def lcsc_request(code: str, endpoint: str, key: str, secret: str) -> Request:
    nonce = secrets.token_hex(8)
    timestamp = str(int(time.time()))
    params = dict(keyword=code, offset="1", limit="20", returnInformation="All", currency="CNY", inStockOnly="false")
    query = urlencode(sorted(params.items()))
    text = f"key={key}&nonce={nonce}&secret={secret}&timestamp={timestamp}&{query}"
    signature = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return Request(f"{endpoint}?{query}", headers={"key": key, "nonce": nonce, "timestamp": timestamp,
                   "signature": signature, "Accept": "application/json"})


def catalog_value(product: dict, *fields: str):
    return next((product[field] for field in fields if product.get(field) is not None and product[field] != ""), None)


def lcsc_record(payload: dict, code: str, captured: datetime, source: str, environment: str) -> StockRecord | None:
    if not isinstance(payload, dict) or payload.get("success") is not True or payload.get("code") != 200:
        status = payload.get("code") if isinstance(payload, dict) else None
        raise ValueError(f"LCSC rejected {code} (status {status if type(status) is int else 'unknown'})")
    result = payload.get("result")
    products = result.get("products") if isinstance(result, dict) else None
    if not isinstance(products, list) or not all(isinstance(product, dict) for product in products):
        raise ValueError(f"unexpected LCSC product search response for {code}")
    matches = [item for item in products if catalog_value(item, "productCode", "lcscPartNumber", "lcsc_part_number") == code]
    if not matches:
        if products and (result.get("productCount", len(products)) != len(products)
                         or any(catalog_value(item, "productCode", "lcscPartNumber", "lcsc_part_number") is None for item in products)):
            raise ValueError(f"LCSC search for {code} did not establish an exact match")
        return None
    if len(matches) != 1:
        raise ValueError(f"multiple exact LCSC records for {code}")
    product = matches[0]
    package = catalog_value(product, "encapStandard", "package")
    available = catalog_value(product, "stockNumber", "quantity", "availableQuantity")
    if isinstance(available, str) and available.isascii() and available.isdigit():
        available = int(available)
    return StockRecord(channel="lcsc", lcsc_id=code, captured_at=captured, source=source, environment=environment,
                       mpn=catalog_value(product, "productModel", "mpn", "product_model"),
                       manufacturer=catalog_value(product, "brandNameEn", "manufacturerName", "manufacturer"),
                       available=available, package={"name": package} if package else None)


def refresh_lcsc(codes: set[str], base: StockSnapshot, environment: str) -> StockSnapshot:
    key, secret = os.environ.get("LCSC_API_KEY"), os.environ.get("LCSC_API_SECRET")
    if not key or not secret:
        raise ValueError("set LCSC_API_KEY and LCSC_API_SECRET to refresh official marketplace records")
    if not codes or any(not CODE_PATTERN.fullmatch(code) for code in codes):
        raise ValueError("specify one or more valid C numbers")
    endpoint = LCSC_HOSTS[environment] + KEYWORD_PATH
    records = [record for record in base.records
               if not (record.channel == "lcsc" and record.lcsc_id in codes and record.environment == environment)]
    opener = build_opener(NoRedirect())
    for index, code in enumerate(sorted(codes)):
        if index:
            time.sleep(0.4)
        request = lcsc_request(code, endpoint, key, secret)
        try:
            with opener.open(request, timeout=15) as response:
                payload = json.load(response)
        except HTTPError as error:
            raise ValueError(f"LCSC request for {code} returned HTTP {error.code}") from None
        except (URLError, TimeoutError, OSError, ValueError):
            raise ValueError(f"LCSC request for {code} failed or returned invalid JSON") from None
        record = lcsc_record(payload, code, datetime.now(UTC), f"{endpoint}?keyword={code}", environment)
        if record is not None:
            records.append(record)
    return StockSnapshot(schema_version="1.0", records=records)
