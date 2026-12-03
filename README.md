# Product Catalogue Migration: Shopify CSV → WooCommerce CSV

A portfolio-ready, offline catalogue migration demonstration. A Python script reads a Shopify-style CSV export, copies local product images, preserves variant attributes/SKUs/prices/inventory, validates records, and writes a WooCommerce-compatible import CSV plus a migration report.

> **Showcase notice:** The store, products, images, inventory, and migration results are synthetic demo content. This project does not connect to Shopify or WooCommerce, does not use APIs, and does not access a real store.

## Demo outcome

The included synthetic source catalogue contains:
- 12 sample products
- 126 product variants
- 12 locally generated product image files
- 126 source CSV rows (product variants represented as rows)
- A WooCommerce import CSV with 12 variable parent products and 126 variations (138 destination rows)

The script computes the actual run duration when executed on your computer and writes it into `reports/migration_report.json`. Use that measured output in a portfolio case study rather than claiming a client migration.

## Quick start

Requires Python 3.9+; no third-party packages are required.

```bash
python src/migrate.py
```

Then inspect:
- `destination/woocommerce_import/woocommerce_products.csv`
- `destination/woocommerce_import/images/`
- `reports/migration_report.json`

Validate without writing the destination CSV:

```bash
python src/migrate.py --dry-run
```

Run the included tests:

```bash
python -m unittest discover -s tests -v
```

## Migration workflow

1. Read and validate the Shopify-style source CSV.
2. Group variant rows by product handle.
3. Validate product identifiers, SKUs, price and inventory values.
4. Copy each local product image into the destination media folder.
5. Create one WooCommerce `variable` parent row per product.
6. Create one WooCommerce `variation` row per source variant.
7. Preserve SKU, regular price, inventory, categories, tags, description, image path and variant attributes.
8. Write a structured JSON migration report with counts, errors and measured duration.

## Source and destination formats

**Source:** `source/shopify_export/products.csv` follows the common Shopify product-export column layout.

**Destination:** `destination/woocommerce_import/woocommerce_products.csv` uses WooCommerce product CSV importer column names and parent/variation row types. The output follows WooCommerce's built-in product CSV schema. Parent products have stable SKUs, variation rows reference the parent SKU, and image cells contain filenames. Before importing into a real store, upload the copied image files from `destination/woocommerce_import/images/` into the WooCommerce Media Library so the importer can resolve those filenames.

## Project structure

```text
.
├── source/
│   ├── shopify_export/products.csv
│   └── images/
├── src/migrate.py
├── destination/woocommerce_import/
├── reports/
├── tests/
├── docs/
└── README.md
```

## Import into a real WooCommerce store (staging first)

1. Open WordPress Admin → **Media → Add New**.
2. Upload the image files from `destination/woocommerce_import/images/` into the Media Library.
3. Open **Products → All Products → Import**.
4. Choose `destination/woocommerce_import/woocommerce_products.csv`.
5. Review the automatic column mapping; confirm `Type`, `SKU`, `Parent`, `Images`, and the attribute columns map correctly.
6. Run a small staging import first, then verify parent products, variations, prices, stock, and images.

The CSV's `Images` cells contain filenames, so the corresponding files must already exist in the Media Library. WooCommerce documents that images must be pre-uploaded or available online, and existing media filenames can be referenced. See the official [WooCommerce product CSV importer documentation](https://woocommerce.com/document/product-csv-importer-exporter/).

## Publish the portfolio dashboard with GitHub Pages

1. Create a public GitHub repository.
2. Upload the contents of this project folder to the repository root.
3. Open **Settings → Pages**.
4. Choose **Deploy from a branch**, select `main` and `/docs`, then save.
5. GitHub publishes the dashboard at your repository's Pages URL.

## Safe customization

- Replace the synthetic source CSV with an authorized Shopify CSV export.
- Place the associated image files in `source/images/` and use local filenames in the `Image Src` column.
- Run the migration and inspect the report and destination CSV.
- Test the output in a staging WooCommerce store before any production import.
- Back up both stores before a real migration.

This offline script intentionally rejects remote image URLs. For a real-world workflow, download images from an authorized export or source archive first, then run the migration locally. WooCommerce requires product images to be pre-uploaded or available online; it can resolve filenames when those images already exist in the Media Library. WooCommerce requires product images to be pre-uploaded or available online; it can resolve filenames when those images already exist in the Media Library.

## Portfolio case-study wording

> Built a Python catalogue migration utility that transforms Shopify-style product exports into WooCommerce-compatible import files. The workflow groups variable products, maps variant attributes, preserves SKUs/prices/stock, copies product images, validates source records, and generates a migration summary. Demonstrated on a synthetic catalogue of 12 products and 126 variants; no live store or API was used.

## Limitations

- Offline CSV-to-CSV migration only; no API or live platform connection.
- Local image files only; no remote image downloading.
- Supports up to two variant attributes in WooCommerce output for this showcase.
- Does not migrate customers, orders, reviews, coupons, subscriptions, or theme settings.
- Always test the destination CSV in a staging environment before production use.
