"""Common CSV selection and virtual-device gate, without opening an I2C controller."""
import asyncio
from contextlib import contextmanager
import csv
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import AsyncMock,patch

ROOT=Path(__file__).resolve().parents[1]

@contextmanager
def server_module():
    with patch.dict(os.environ):
        spec=importlib.util.spec_from_file_location('csv_simulator_server',ROOT/'sources/gar-servo-pet/simulation/server.py')
        server=importlib.util.module_from_spec(spec);spec.loader.exec_module(server)
        yield server

@unittest.skipUnless(importlib.util.find_spec('aiohttp'),'Simulator HTTP dependency')
class CommonSimulationCsvTests(unittest.TestCase):
    def test_simulator_reads_the_physical_csv_without_an_alternate_bus_table(self):
        with (ROOT/'hardware/i2c.csv').open(newline='') as stream:row=next(csv.DictReader(stream))
        with server_module() as server:
            self.assertEqual(str(ROOT/'hardware/i2c.csv'),os.environ['GAR_I2C_CONFIG'])
            self.assertEqual(row['dev'],server.I2C_DEVICE)
            self.assertFalse((ROOT/'simulation/hardware/i2c.csv').exists())
            with patch.object(server,'require_virtual_i2c') as guard:
                server.require_virtual_device()
                guard.assert_called_once_with(row['dev'])

    def test_rejected_physical_controller_never_launches_the_motion_process(self):
        with server_module() as server:
            with patch.object(server,'require_virtual_i2c',side_effect=ValueError('physical controller')), \
                 patch.object(server.asyncio,'create_subprocess_exec',new_callable=AsyncMock) as spawn:
                with self.assertRaisesRegex(ValueError,'physical controller'):
                    asyncio.run(server.cli('neutral','all'))
                spawn.assert_not_called()
