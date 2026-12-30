"""AddressSpace should reject unmapped spans before invoking a region."""
import asyncio
import pytest
from cocotbext.axi import AddressSpace, Region


class RecordingRegion(Region):
    def __init__(self):
        super().__init__(size=32)
        self.data = bytearray(range(32))
        self.calls = []

    async def _read(self, address, length, **kwargs):
        self.calls.append(("read", address, length))
        return self.data[address:address+length]

    async def _write(self, address, data, **kwargs):
        self.calls.append(("write", address, bytes(data)))
        self.data[address:address+len(data)] = data


@pytest.mark.parametrize("op", ["read", "write"])
@pytest.mark.parametrize("second_base", [None, 12])
def test_unmapped_tail_or_gap_does_not_invoke_earlier_region(op, second_base):
    a, b = RecordingRegion(), RecordingRegion()
    space = AddressSpace(size=64)
    space.register_region(a, 4, size=4, offset=2)
    if second_base is not None:
        space.register_region(b, second_base, size=4, offset=None)
    before = bytes(a.data), bytes(b.data)
    with pytest.raises(Exception, match="Invalid address"):
        if op == "read":
            asyncio.run(space.read(6, 8))
        else:
            asyncio.run(space.write(6, b"abcdefgh"))
    assert not a.calls and not b.calls
    assert before == (bytes(a.data), bytes(b.data))


def test_adjacent_translated_mappings_are_accessed_in_order():
    a, b = RecordingRegion(), RecordingRegion()
    space = AddressSpace(size=64)
    space.register_region(a, 4, size=4, offset=2)
    space.register_region(b, 8, size=4, offset=None)
    assert asyncio.run(space.read(6, 5)) == bytes([4, 5, 8, 9, 10])
    asyncio.run(space.write(6, b"abcde"))
    assert a.calls == [("read", 4, 2), ("write", 4, b"ab")]
    assert b.calls == [("read", 8, 3), ("write", 8, b"cde")]


@pytest.mark.parametrize("op", ["read", "write"])
def test_zero_length_preserves_mapped_region_lookup(op):
    a = RecordingRegion()
    space = AddressSpace(size=64)
    space.register_region(a, 4, size=4)
    if op == "read":
        assert asyncio.run(space.read(6, 0)) == b""
        assert a.calls == [("read", 2, 0)]
    else:
        asyncio.run(space.write(6, b""))
        assert a.calls == [("write", 2, b"")]
