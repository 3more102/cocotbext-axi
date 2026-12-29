import asyncio

import pytest

from cocotbext.axi import (
    AddressSpace, MemoryRegion, PeripheralRegion, SparseMemoryRegion,
)
from cocotbext.axi.axi_master import AxiReadResp
from cocotbext.axi.axil_master import AxiLiteReadResp
from cocotbext.axi.apb import ApbReadResp
from cocotbext.axi.constants import AxiResp


class ResponsePeripheral:
    def __init__(self, response):
        self.response = response
        self.data = bytearray(256)

    async def read(self, address, length, **kwargs):
        data = bytes(self.data[address:address + length])
        if self.response is AxiReadResp:
            return self.response(address, data, AxiResp.OKAY, None)
        return self.response(address, data, AxiResp.OKAY)

    async def write(self, address, data, **kwargs):
        # Model an endpoint requiring the buffer protocol, as mmap does.
        self.data[address:address + len(data)] = memoryview(data)


@pytest.fixture(params=["memory", "sparse", "axi", "axil", "apb"])
def region(request):
    if request.param == "memory":
        return MemoryRegion(256)
    if request.param == "sparse":
        return SparseMemoryRegion(256)
    response = {"axi": AxiReadResp, "axil": AxiLiteReadResp,
                "apb": ApbReadResp}[request.param]
    return PeripheralRegion(ResponsePeripheral(response), 256)


@pytest.fixture(params=["region", "window", "mapped", "mapped_window"])
def interface(request, region):
    if request.param == "region":
        return region
    if request.param == "window":
        return region.create_window(0, 256)
    space = AddressSpace(512)
    space.register_region(region, 128)
    if request.param == "mapped":
        return space, 128
    return space.create_window(128, 256)


def resolve(interface):
    if isinstance(interface, tuple):
        return interface
    return interface, 0


def test_read_byte(interface):
    port, base = resolve(interface)

    async def exercise():
        payload = bytes(range(256))
        await port.write(base, payload)
        for offset, expected in enumerate(payload):
            value = await port.read_byte(base + offset)
            assert type(value) is int
            assert value == expected

    asyncio.run(exercise())


def test_write_byte(interface):
    port, base = resolve(interface)

    async def exercise():
        await port.write(base, bytes(256))
        for offset in range(256):
            await port.write_byte(base + offset, 255-offset)
        assert bytes(await port.read(base, 256)) == bytes(range(255, -1, -1))

    asyncio.run(exercise())


def test_multibyte_controls(interface):
    port, base = resolve(interface)

    async def exercise():
        for byteorder in ("little", "big"):
            await port.write_words(base, [0x1234, 0xabcd], byteorder)
            assert await port.read_words(base, 2, byteorder) == [0x1234, 0xabcd]
            assert await port.read_word(base + 2, byteorder) == 0xabcd

    asyncio.run(exercise())
