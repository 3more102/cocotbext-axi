"""Host-side tests for callback dispatch without a simulator."""
import asyncio

import pytest

from cocotbext.axi import PeripheralRegion


class Peripheral:
    def __init__(self):
        self.memory = bytearray(range(16))
        self.reads = self.writes = 0

    def read(self, address, length):
        self.reads += 1
        return self.memory[address:address+length]

    def write(self, address, data):
        self.writes += 1
        self.memory[address:address+len(data)] = data


class AsyncPeripheral(Peripheral):
    async def read(self, address, length):
        return super().read(address, length)

    async def write(self, address, data):
        super().write(address, data)


@pytest.mark.parametrize("cls", [Peripheral, AsyncPeripheral])
def test_callback_called_once(cls):
    p = cls()
    region = PeripheralRegion(p, 16)
    async def run():
        assert await region.read(2, 3) == b"\x02\x03\x04"
        await region.write(4, b"abc")
        assert await region.read(4, 3) == b"abc"
    asyncio.run(run())
    assert p.reads == 2
    assert p.writes == 1


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("operation", ["read", "write"])
def test_callback_type_error_propagates_once(asynchronous, operation):
    p = Peripheral()
    calls = []
    err = TypeError("peripheral failure")
    def failing(*args):
        calls.append(args)
        raise err
    async def async_failing(*args):
        return failing(*args)
    setattr(p, operation, async_failing if asynchronous else failing)
    region = PeripheralRegion(p, 16)
    with pytest.raises(TypeError) as exc:
        asyncio.run(region.read(1, 2) if operation == "read"
                    else region.write(1, b"ab"))
    assert exc.value is err
    assert len(calls) == 1
