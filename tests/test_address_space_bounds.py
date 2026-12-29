"""Test that AddressSpace rejects requests outside its configured extent."""
import asyncio
import pytest

from cocotbext.axi import AddressSpace, MemoryRegion


@pytest.mark.parametrize("size", [8, 17, 64])
def test_register_region_cannot_extend_past_address_space(size):
    space = AddressSpace(size)
    region = MemoryRegion(4)
    with pytest.raises(ValueError):
        space.register_region(region, size - 2, 4)
    assert space.regions == []
    assert region.parent is None
    space.register_region(region, size - 4, 4)
    assert len(space.regions) == 1


@pytest.mark.parametrize("size", [8, 17, 64])
def test_out_of_range_write_does_not_modify_mapped_tail(size):
    space = AddressSpace(size)
    region = MemoryRegion(4)
    space.register_region(region, size - 4, 4)

    async def run():
        await region.write(0, b"abcd")
        with pytest.raises(ValueError):
            await space.write(size - 2, b"WXYZ")
        assert await region.read(0, 4) == b"abcd"
        await space.write(size - 2, b"XY")
        assert await space.read(size - 4, 4) == b"abXY"
        with pytest.raises(ValueError):
            await space.read(size - 1, 2)
        assert await space.read(size - 1, 0) == b""

    asyncio.run(run())
