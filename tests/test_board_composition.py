import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('lyra_product', ROOT / 'tools/product.py')
product = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(product)


class BoardCompositionTests(unittest.TestCase):
    def fixture(self, root):
        shutil.copyfile(ROOT / 'product.json', root / 'product.json')
        for relative in ('hardware', 'config', 'sources/board-lyra-plus'):
            shutil.copytree(ROOT / relative, root / relative, ignore=shutil.ignore_patterns('.git', '__pycache__'))
        for relative in ('sources/gar-servo-pet/app.json', 'scripts/product-target-build.sh'):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, path)
        shutil.copytree(ROOT/'sources/gar-tools/composition',root/'sources/gar-tools/composition',
                        ignore=shutil.ignore_patterns('__pycache__'))

    def test_current_product_has_fixed_three_component_composition(self):
        report = product.load()
        self.assertTrue(report['ok'])
        self.assertEqual('lyra-plus', report['board'])
        self.assertEqual('buildroot-spinand', report['profile'])

    def test_runtime_simulation_bus_cannot_replace_physical_bus(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            path = root / 'hardware/i2c.csv'
            path.write_text(path.read_text().replace(',1,/dev/i2c-1,', ',99,/dev/i2c-99,'))
            with self.assertRaisesRegex(ValueError, 'I2C binding'):
                product.load(root)

    def test_wrong_board_identity_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            path = root / 'sources/board-lyra-plus/board.json'
            data = json.loads(path.read_text())
            data['id'] = 'lyra-zero-w'
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'Lyra Plus'):
                product.load(root)


if __name__ == '__main__':
    unittest.main()
