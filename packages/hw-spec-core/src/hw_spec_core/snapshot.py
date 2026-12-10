"""Import recorded inventory and optionally refresh it from official supplier sources."""

import csv
import hashlib
import json
import os
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .bom import CODE_PATTERN
from .models import LCSC_SANDBOX_HOST, StockRecord, StockSnapshot

LCSC_HOSTS = {"production": "https://api.lcsc.com", "sandbox": f"https://{LCSC_SANDBOX_HOST}"}
KEYWORD_PATH = "/rest/api/agent/product/v1/keywordsearch"
LCSC_PUBLIC_PRODUCT = "https://wmsc.lcsc.com/ftps/wm/product/detail"
JLC_SMT_ENDPOINT = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
JLC_LIBRARY = {"base": "basic", "expand": "extended"}
MAX_WORKERS = 5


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


def fetch_json(url: str, payload: dict | None = None) -> dict:
    """Fetch a public supplier endpoint that requires no credentials but does require a browser UA."""
    headers = {"User-Agent": BROWSER_UA, "Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    try:
        with build_opener().open(request, timeout=30) as response:
            result = json.load(response)
    except HTTPError as error:
        raise ValueError(f"supplier request returned HTTP {error.code}") from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise ValueError("supplier request failed or returned invalid JSON") from None
    if not isinstance(result, dict):
        raise ValueError("supplier response must be a JSON object")
    return result


def lcsc_web_record(code: str, captured: datetime) -> StockRecord:
    """Read one LCSC marketplace product from its public detail endpoint."""
    source = f"{LCSC_PUBLIC_PRODUCT}?{urlencode({'productCode': code})}"
    payload = fetch_json(source)
    if payload.get("code") != 200:
        raise ValueError(f"LCSC public detail for {code} returned status {payload.get('code')!r}")
    product = payload.get("result")
    if not isinstance(product, dict):
        raise ValueError(f"LCSC public detail for {code} did not return a product")
    if product.get("productCode") != code:
        raise ValueError(f"LCSC public detail for {code} returned {product.get('productCode')!r}")
    available = product.get("stockNumber")
    if available is None:
        domestic = product.get("domesticStockVO")
        available = domestic.get("total") if isinstance(domestic, dict) else None
    if not isinstance(available, int) or isinstance(available, bool) or available < 0:
        raise ValueError(f"LCSC public detail for {code} did not report stock")
    mpn = product.get("productModel")
    if not isinstance(mpn, str) or not mpn.strip():
        raise ValueError(f"LCSC public detail for {code} did not report an MPN")
    return StockRecord(channel="lcsc", lcsc_id=code, mpn=mpn.strip(), available=available,
                       captured_at=captured, source=source, environment="production")


def jlc_smt_record(code: str, captured: datetime) -> StockRecord:
    """Read one part from the public JLCPCB SMT component list."""
    payload = fetch_json(JLC_SMT_ENDPOINT, {"keyword": code, "currentPage": 1, "pageSize": 10})
    if payload.get("code") != 200:
        raise ValueError(f"JLC SMT search for {code} returned status {payload.get('code')!r}")
    data = payload.get("data")
    page = data.get("componentPageInfo") if isinstance(data, dict) else None
    items = page.get("list") if isinstance(page, dict) else None
    if not isinstance(items, list):
        raise ValueError(f"JLC SMT search for {code} returned no component list")
    matches = [item for item in items if isinstance(item, dict) and item.get("componentCode") == code]
    if len(matches) != 1:
        raise ValueError(f"JLC SMT search for {code} did not return exactly one matching component")
    item = matches[0]
    available = item.get("stockCount")
    if not isinstance(available, int) or isinstance(available, bool) or available < 0:
        raise ValueError(f"JLC SMT search for {code} did not report stock")
    mpn = item.get("componentModelEn")
    if not isinstance(mpn, str) or not mpn.strip():
        raise ValueError(f"JLC SMT search for {code} did not report an MPN")
    library = "preferred_extended" if item.get("preferredComponentFlag") else JLC_LIBRARY.get(
        item.get("componentLibraryType"))
    if library is None:
        raise ValueError(f"JLC SMT search for {code} reported library class {item.get('componentLibraryType')!r}")
    return StockRecord(channel="jlc_cn", lcsc_id=code, mpn=mpn.strip(), available=available, library=library,
                       captured_at=captured, source=f"{JLC_SMT_ENDPOINT}#{code}", environment="production")


def replace_records(base: StockSnapshot, replacements: list[StockRecord]) -> StockSnapshot:
    """Replace matching inventory records without touching the other channel or environment."""
    keys = {(record.channel, record.lcsc_id, record.environment) for record in replacements}
    kept = [record for record in base.records
            if (record.channel, record.lcsc_id, record.environment) not in keys]
    return StockSnapshot(schema_version="1.0", records=[*kept, *replacements])


def refresh_public(codes: set[str], base: StockSnapshot, kind: str) -> StockSnapshot:
    """Refresh one channel from the supplier's public endpoint in bounded parallel requests."""
    if kind not in {"lcsc", "jlc"}:
        raise ValueError(f"unknown public inventory source {kind!r}")
    if not codes or any(not CODE_PATTERN.fullmatch(code) for code in codes):
        raise ValueError("specify one or more valid C numbers")
    read = lcsc_web_record if kind == "lcsc" else jlc_smt_record
    ordered = sorted(codes)
    with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(ordered))) as executor:
        records = list(executor.map(lambda code: read(code, datetime.now(UTC)), ordered))
    return replace_records(base, records)


def refresh_lcsc_public(codes: set[str], base: StockSnapshot) -> StockSnapshot:
    return refresh_public(codes, base, "lcsc")


def refresh_jlc_public(codes: set[str], base: StockSnapshot) -> StockSnapshot:
    return refresh_public(codes, base, "jlc")
