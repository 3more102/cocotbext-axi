"""Failed custom factories must not consume the pool's address space."""
import asyncio

import pytest

from cocotbext.axi.address_space import AddressSpace, MemoryRegion, Window


class ConstructionError(Exception):
    pass


def fail_factory(*args, **kwargs):
    raise ConstructionError("intentional factory failure")


@pytest.mark.parametrize("kind", ["region", "window"])
def test_failed_allocation_can_be_retried(kind):
    size = 32
    if kind == "region":
        pool = AddressSpace(size).create_pool()
        allocate = pool.alloc_region
    else:
        pool = MemoryRegion(size).create_window_pool()
        allocate = pool.alloc_window

    first = allocate(8)
    for _ in range(10):
        with pytest.raises(ConstructionError, match="intentional factory failure"):
            allocate(8, fail_factory)

    # This allocation would exhaust capacity if the failed allocations leaked.
    rest = [allocate(8) for _ in range(3)]
    assert first.base == 0
    assert sorted(a.base for a in rest) == [8, 16, 24]

    async def check_data():
        for index, item in enumerate([first] + rest):
            data = bytes([index + 1]) * 8
            await item.write(0, data)
            assert await item.read(0, 8) == data

    asyncio.run(check_data())


def test_failed_registration_can_be_retried():
    class OversizeRegion(MemoryRegion):
        def __init__(self, size):
            super().__init__(size * 2)

    pool = AddressSpace(32).create_pool()
    pool.alloc_region(8)
    # Offset 8, actual size 16 conflicts with this explicit mapping.
    pool.register_region(MemoryRegion(8), 16)

    with pytest.raises(ValueError, match="overlaps"):
        pool.alloc_region(8, OversizeRegion)

    recovered = pool.alloc_region(8)
    assert recovered.base == 8
