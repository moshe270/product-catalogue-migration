# Case Study: Product Catalogue Migration Without Manual Copying

## Challenge
Moving a product catalogue between commerce platforms can require repetitive manual entry and careful handling of product variants, images, SKUs, prices, and inventory.

## Solution
A Python migration utility reads a Shopify-style CSV export, groups rows into products and variants, validates required fields, copies local image assets, creates variable parent products with stable SKUs, links each variation to its parent SKU, and creates a WooCommerce-compatible CSV import file.

## Demonstration dataset
- 12 synthetic products
- 126 synthetic variants
- 12 generated product image assets
- 126 source variant rows
- 138 destination rows: 12 variable parent products + 126 variations

## Outcome
The demo creates an import-ready file and a JSON report showing migrated counts, errors, duplicate SKUs, and the actual measured runtime when executed.

**Important:** This is a synthetic portfolio demonstration. No real store was migrated, no API was used, and the sample runtime should be taken from the local run report.
