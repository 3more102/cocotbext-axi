"""Regression coverage for byte helpers on public host memory interfaces."""
import asyncio
import unittest

from cocotbext.axi.address_space import AddressSpace, MemoryRegion, SparseMemoryRegion
from cocotbext.axi.axi_master import AxiReadResp
from cocotbext.axi.axil_master import AxiLiteReadResp
from cocotbext.axi.apb import ApbReadResp
from cocotbext.axi.address_space import Region


class TestHostByteHelpers(unittest.TestCase):
    def test_byte_helpers(self):
        async def run():
            for region_cls in (MemoryRegion, SparseMemoryRegion):
                for interface_kind in ("direct", "window", "mapped"):
                    with self.subTest(region=region_cls.__name__, interface=interface_kind):
                        region = region_cls(32, mem=bytearray(32)) if region_cls is MemoryRegion else region_cls(32)
                        if interface_kind == "window":
                            interface = region.create_window(3, 16)
                        elif interface_kind == "mapped":
                            interface = AddressSpace(128)
                            interface.register_region(region, 30, 16, 3)
                        else:
                            interface = region
                        address = 34 if interface_kind == "mapped" else 4
                        physical = 7 if interface_kind != "direct" else 4
                        await region.write(physical - 1, b"\x11\x22\x33")
                        self.assertEqual(await interface.read_byte(address), 0x22)
                        await interface.write_byte(address, 255)
                        self.assertEqual(await region.read(physical - 1, 3), b"\x11\xff\x33")
                        self.assertEqual(await interface.read_byte(address), 255)
        asyncio.run(run())

    def test_bus_response_types(self):
        class ReadRegion(Region):
            def __init__(self, response):
                super().__init__(8)
                self.response = response

            async def _read(self, address, length, **kwargs):
                return self.response

        async def run():
            for response in (AxiReadResp(0, b"\xa5", 0, 0),
                             AxiLiteReadResp(0, b"\xa5", 0),
                             ApbReadResp(0, b"\xa5", 0)):
                with self.subTest(response=type(response).__name__):
                    self.assertEqual(await ReadRegion(response).read_byte(0), 0xa5)
        asyncio.run(run())

    def test_mmap_accepts_byte_payload(self):
        async def run():
            region = MemoryRegion(8)
            try:
                await region.write_byte(2, 0x7f)
                self.assertEqual(await region.read(1, 3), b"\x00\x7f\x00")
            finally:
                region.mem.close()
        asyncio.run(run())
