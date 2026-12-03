#!/usr/bin/env python3
"""Offline Shopify CSV -> WooCommerce CSV catalogue migration demo."""
from __future__ import annotations
import argparse, csv, json, logging, re, shutil, sys, time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "source" / "shopify_export" / "products.csv"
DEFAULT_IMAGES = ROOT / "source" / "images"
DEFAULT_OUT = ROOT / "destination" / "woocommerce_import"
DEFAULT_REPORTS = ROOT / "reports"

REQUIRED = ["Handle", "Title", "Variant SKU", "Variant Price"]
LOG = logging.getLogger("catalogue_migration")

def slugify(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", (value or "").strip().lower()).strip("-")
    return value or "product"

def read_source(path: Path) -> List[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Source CSV not found: {path}")
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [col for col in REQUIRED if col not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"Source CSV is missing required columns: {', '.join(missing)}")
        return list(reader)

def parse_price(value: str, row_num: int) -> float:
    try:
        price = float(value)
        if price < 0:
            raise ValueError
        return round(price, 2)
    except (TypeError, ValueError):
        raise ValueError(f"Row {row_num}: invalid variant price {value!r}")

def safe_copy_image(source_value: str, image_root: Path, media_dir: Path, copy_file: bool = True) -> str:
    """Copy a local source image into the destination media folder; reject remote paths."""
    if not source_value:
        return ""
    candidate = Path(source_value)
    if candidate.is_absolute() or "://" in source_value:
        raise ValueError(f"Only local demo image paths are supported: {source_value}")
    src = (image_root / candidate.name).resolve()
    root = image_root.resolve()
    if root not in src.parents or not src.is_file():
        raise FileNotFoundError(f"Image asset not found: {source_value}")
    media_dir.mkdir(parents=True, exist_ok=True)
    dest = media_dir / src.name
    if copy_file and not dest.exists():
        shutil.copy2(src, dest)
    return dest.name

def normalize_rows(rows: List[dict], image_root: Path, media_dir: Path, copy_images: bool = True) -> Tuple[List[dict], dict]:
    products = {}
    sku_seen = set()
    errors = []
    duplicate_skus = []
    images_copied = set()

    for idx, row in enumerate(rows, start=2):
        handle = (row.get("Handle") or "").strip()
        title = (row.get("Title") or "").strip()
        sku = (row.get("Variant SKU") or "").strip()
        if not handle or not title or not sku:
            errors.append({"row": idx, "reason": "Missing handle, title, or variant SKU"})
            continue
        if sku in sku_seen:
            duplicate_skus.append(sku)
            errors.append({"row": idx, "reason": f"Duplicate SKU: {sku}"})
            continue
        sku_seen.add(sku)
        try:
            price = parse_price(row.get("Variant Price", ""), idx)
            stock = int(row.get("Variant Inventory Qty") or 0)
            if stock < 0:
                raise ValueError
        except (ValueError, TypeError) as exc:
            errors.append({"row": idx, "reason": str(exc)})
            continue

        if handle not in products:
            try:
                image_path = safe_copy_image(row.get("Image Src", ""), image_root, media_dir, copy_file=copy_images)
                if image_path:
                    images_copied.add(image_path)
            except (ValueError, FileNotFoundError) as exc:
                errors.append({"row": idx, "reason": str(exc)})
                image_path = ""
            products[handle] = {
                "name": title,
                "slug": slugify(handle),
                "type": "variable",
                "published": "1" if (row.get("Published", "").upper() == "TRUE") else "0",
                "description": row.get("Body (HTML)", ""),
                "short_description": row.get("Body (HTML)", ""),
                "sku": "",
                "parent_sku": row.get("Variant SKU", "").rsplit("-", 1)[0] + "-PARENT",
                "regular_price": "",
                "sale_price": "",
                "categories": row.get("Product Category") or row.get("Type", ""),
                "tags": row.get("Tags", ""),
                "images": image_path,
                "parent_handle": handle,
                "variants": []
            }
        product = products[handle]
        option_names = [row.get("Option1 Name", ""), row.get("Option2 Name", ""), row.get("Option3 Name", "")]
        option_values = [row.get("Option1 Value", ""), row.get("Option2 Value", ""), row.get("Option3 Value", "")]
        attrs = [(n.strip(), v.strip()) for n, v in zip(option_names, option_values) if n and v and v.lower() not in ("default title", "default")]
        product["variants"].append({
            "sku": sku,
            "regular_price": f"{price:.2f}",
            "stock": stock,
            "stock_status": "instock" if stock > 0 else "outofstock",
            "attributes": attrs,
            "weight": row.get("Variant Grams", ""),
            "shipping_required": row.get("Variant Requires Shipping", "TRUE").upper() == "TRUE"
        })

    output = []
    for product in products.values():
        # WooCommerce importer accepts parent variable product row + child variation rows.
        parent = {
            "Type": "variable",
            "SKU": product["parent_sku"],
            "Name": product["name"],
            "Published": product["published"],
            "Is featured?": "0",
            "Visibility in catalog": "visible",
            "Description": product["description"],
            "Short description": product["short_description"],
            "Categories": product["categories"],
            "Tags": product["tags"],
            "Images": product["images"],
            "Parent": "",
            "Attribute 1 name": "",
            "Attribute 1 value(s)": "",
            "Attribute 1 visible": "1",
            "Attribute 1 global": "0",
            "Attribute 2 name": "",
            "Attribute 2 value(s)": "",
            "Attribute 2 visible": "1",
            "Attribute 2 global": "0",
            "Regular price": "",
            "Stock": "",
            "In stock?": "1",
            "Weight (kg)": "",
            "Slug": product["slug"]
        }
        attr_values = defaultdict(list)
        for variant in product["variants"]:
            for name, value in variant["attributes"]:
                if value not in attr_values[name]:
                    attr_values[name].append(value)
        for i, (name, values) in enumerate(attr_values.items(), start=1):
            if i > 2:
                break
            parent[f"Attribute {i} name"] = name
            parent[f"Attribute {i} value(s)"] = ", ".join(values)
        output.append(parent)

        for variant in product["variants"]:
            child = dict(parent)
            child.update({
                "Type": "variation",
                "SKU": variant["sku"],
                "Name": "",
                "Published": product["published"],
                "Description": "",
                "Short description": "",
                "Categories": "",
                "Tags": "",
                "Parent": product["parent_sku"],
                "Regular price": variant["regular_price"],
                "Stock": str(variant["stock"]),
                "In stock?": "1" if variant["stock"] > 0 else "0",
                "Images": product["images"],
                "Slug": ""
            })
            for i in range(1, 3):
                child[f"Attribute {i} name"] = ""
                child[f"Attribute {i} value(s)"] = ""
            for i, (name, value) in enumerate(variant["attributes"], start=1):
                if i > 2:
                    break
                child[f"Attribute {i} name"] = name
                child[f"Attribute {i} value(s)"] = value
            output.append(child)

    stats = {
        "products": len(products),
        "variants": sum(len(p["variants"]) for p in products.values()),
        "images_copied": len(images_copied),
        "rows_read": len(rows),
        "rows_exported": len(output),
        "errors": errors,
        "duplicate_skus": duplicate_skus
    }
    return output, stats

def write_csv(path: Path, rows: List[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate a Shopify CSV export to WooCommerce import format (offline demo).")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--images", type=Path, default=DEFAULT_IMAGES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--reports", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--dry-run", action="store_true", help="Validate and report without writing the WooCommerce import CSV.")
    args = parser.parse_args()

    started = time.perf_counter()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        source_rows = read_source(args.source)
        media_dir = args.output / "images"
        migrated, stats = normalize_rows(source_rows, args.images, media_dir, copy_images=not args.dry_run)
        elapsed = round(time.perf_counter() - started, 3)
        report = {
            "project": "Shopify to WooCommerce Catalogue Migration",
            "mode": "dry-run" if args.dry_run else "offline-demo",
            "source_file": str(args.source),
            "products_migrated": stats["products"],
            "variants_migrated": stats["variants"],
            "images_copied": stats["images_copied"],
            "source_rows_read": stats["rows_read"],
            "destination_rows_created": stats["rows_exported"],
            "errors_count": len(stats["errors"]),
            "duplicate_skus": stats["duplicate_skus"],
            "errors": stats["errors"],
            "duration_seconds": elapsed,
            "completed_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "notice": "Synthetic showcase dataset. No real Shopify or WooCommerce store was accessed."
        }
        args.reports.mkdir(parents=True, exist_ok=True)
        (args.reports / "migration_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        if not args.dry_run:
            write_csv(args.output / "woocommerce_products.csv", migrated)
        logging.info("Products migrated: %s", stats["products"])
        logging.info("Variants migrated: %s", stats["variants"])
        logging.info("Images copied: %s", stats["images_copied"])
        logging.info("Validation errors: %s", len(stats["errors"]))
        logging.info("Elapsed: %.3f seconds", elapsed)
        return 0 if not stats["errors"] else 2
    except Exception as exc:
        LOG.exception("Migration failed: %s", exc)
        return 1

if __name__ == "__main__":
    sys.exit(main())
