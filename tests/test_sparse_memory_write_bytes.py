import asyncio
from array import array

import pytest

from cocotbext.axi.address_space import SparseMemoryRegion
from cocotbext.axi.sparse_memory import SparseMemory


@pytest.mark.parametrize("invalid", [256, -1, "x", None])
@pytest.mark.parametrize("prefill", [False, True])
def test_rejected_write_keeps_pages_and_bytes(invalid, prefill):
    mem = SparseMemory(8192)
    if prefill:
        mem.write(4093, b"abcdef")
    before = mem.read(4090, 12)
    with pytest.raises((ValueError, TypeError)):
        mem.write(4094, [1, 2, 3, invalid])
    assert mem.read(4090, 12) == before
    # Do not allocate sparse pages for a rejected write.
    assert len(mem.segs) == (2 if prefill else 0)


@pytest.mark.parametrize("factory", [bytes, bytearray, list, memoryview])
def test_byte_payload_crosses_page(factory):
    mem = SparseMemory(8192)
    payload = bytes(range(8))
    mem.write(4093, factory(payload))
    assert mem.read(4092, 10) == b"\0" + payload + b"\0"
    assert all(len(segment) == 4096 for segment in mem.segs.values())


def test_multibyte_buffer_is_written_as_bytes():
    mem = SparseMemory(8192)
    payload = memoryview(array("H", [0x1234, 0x5678, 0x9abc]))
    expected = bytes(payload)
    mem.write(4094, payload)
    assert mem.read(4093, len(expected)+2) == b"\0" + expected + b"\0"
    assert all(len(segment) == 4096 for segment in mem.segs.values())


def test_range_rechecked_using_byte_length():
    mem = SparseMemory(8192)
    mem.write(8189, b"xyz")
    payload = memoryview(array("H", [0x1234, 0x5678]))
    with pytest.raises(ValueError):
        mem.write(8189, payload)
    assert mem.read(8189, 3) == b"xyz"


def test_sparse_region_write_does_not_partial_commit():
    async def scenario():
        region = SparseMemoryRegion(8192)
        await region.write(4093, b"abcdef")
        with pytest.raises(ValueError):
            await region.write(4094, [1, 2, 3, 999])
        assert await region.read(4093, 6) == b"abcdef"
    asyncio.run(scenario())
