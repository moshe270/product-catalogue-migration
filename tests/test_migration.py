import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import migrate

class MigrationTests(unittest.TestCase):
    def test_source_catalogue_loads(self):
        rows = migrate.read_source(ROOT / "source/shopify_export/products.csv")
        self.assertEqual(len(rows), 126)
        self.assertTrue(all(r.get("Variant SKU") for r in rows))

    def test_price_validation(self):
        self.assertEqual(migrate.parse_price("12.50", 2), 12.50)
        with self.assertRaises(ValueError):
            migrate.parse_price("-1", 3)

    def test_slugify(self):
        self.assertEqual(migrate.slugify("Everyday Canvas Tote"), "everyday-canvas-tote")

    def test_migration_preserves_variant_count(self):
        rows = migrate.read_source(ROOT / "source/shopify_export/products.csv")
        output, stats = migrate.normalize_rows(rows, ROOT / "source/images", ROOT / "destination/test-images")
        self.assertEqual(stats["products"], 12)
        self.assertEqual(stats["variants"], 126)
        self.assertEqual(stats["images_copied"], 12)
        self.assertEqual(len(output), 138)
        self.assertEqual(stats["errors"], [])
        parents = {r["SKU"] for r in output if r["Type"] == "variable"}
        variations = [r for r in output if r["Type"] == "variation"]
        self.assertEqual(len(parents), 12)
        self.assertTrue(all(r["Parent"] in parents for r in variations))
        self.assertTrue(all(not r["Images"].startswith("images/") for r in output if r["Images"]))

if __name__ == "__main__":
    unittest.main()
