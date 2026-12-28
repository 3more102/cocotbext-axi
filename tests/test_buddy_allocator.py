"""

Copyright (c) 2021-2025 Alex Forencich

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

"""

import asyncio
import copy

import pytest

from cocotbext.axi import AddressSpace, SparseMemoryRegion
from cocotbext.axi.buddy_allocator import BuddyAllocator


def test_allocator():
    ba = BuddyAllocator(1024)

    lst = []

    for k in range(1, 32):
        print(f"Alloc {k} bytes")
        addr = ba.alloc(k)
        print(f"Got address {addr}")
        assert addr & (2**((k-1).bit_length())-1) == 0
        lst.append(addr)

    for addr in lst:
        print(f"Free {addr}")
        ba.free(addr)

    assert ba.free_lists[-1] == [0]

@pytest.mark.parametrize("size", [1, 3, 5, 6, 7, 9, 13, 16, 31, 32])
def test_allocator_exact_capacity(size):
    allocator = BuddyAllocator(size)
    addresses = [allocator.alloc(1) for _ in range(size)]
    assert sorted(addresses) == list(range(size))

    previous = copy.deepcopy((allocator.free_lists, allocator.allocations))
    with pytest.raises(Exception, match="out of memory"):
        allocator.alloc(1)
    assert (allocator.free_lists, allocator.allocations) == previous

    for address in reversed(addresses):
        allocator.free(address)
    assert not allocator.allocations
    assert allocator.free_lists[-1] == [0]

    # A non-power-of-two request can still fit the entire capacity.
    assert allocator.alloc(size) == 0
    with pytest.raises(Exception, match="out of memory"):
        allocator.alloc(1)
    allocator.free(0)
    assert allocator.free_lists[-1] == [0]


def test_allocator_partial_tail():
    allocator = BuddyAllocator(6)
    assert allocator.alloc(3) == 0
    previous = copy.deepcopy((allocator.free_lists, allocator.allocations))
    with pytest.raises(Exception, match="out of memory"):
        allocator.alloc(3)
    assert (allocator.free_lists, allocator.allocations) == previous
    assert allocator.alloc(2) == 4
    allocator.free(0)
    allocator.free(4)
    assert allocator.alloc(6) == 0


def test_allocator_minimum_allocation_in_partial_tail():
    allocator = BuddyAllocator(6, min_alloc=3)
    assert allocator.alloc(1) == 0
    previous = copy.deepcopy((allocator.free_lists, allocator.allocations))
    with pytest.raises(Exception, match="out of memory"):
        allocator.alloc(1)
    assert (allocator.free_lists, allocator.allocations) == previous
    allocator.free(0)
    assert allocator.alloc(6) == 0


def test_window_pool_partial_tail():
    parent = SparseMemoryRegion(16)
    pool = parent.create_window_pool(offset=4, size=6)
    first = pool.alloc_window(3)
    assert (first.base, first.offset, first.size) == (4, 0, 3)
    previous = copy.deepcopy((pool.allocator.free_lists, pool.allocator.allocations))
    with pytest.raises(Exception, match="out of memory"):
        pool.alloc_window(3)
    assert (pool.allocator.free_lists, pool.allocator.allocations) == previous
    tail = pool.alloc_window(2)
    assert (tail.base, tail.offset, tail.size) == (8, 4, 2)

    async def check():
        await first.write(0, b"abc")
        await tail.write(0, b"de")
        assert bytes(await parent.read(4, 3)) == b"abc"
        assert bytes(await parent.read(8, 2)) == b"de"

    asyncio.run(check())


def test_address_space_pool_partial_tail():
    parent = AddressSpace(size=32)
    pool = parent.create_pool(base=8, size=6, region_type=SparseMemoryRegion)
    first = pool.alloc_region(3)
    assert (first.base, first.size) == (8, 3)
    previous = copy.deepcopy((pool.allocator.free_lists, pool.allocator.allocations))
    regions_before = list(pool.regions)
    with pytest.raises(Exception, match="out of memory"):
        pool.alloc_region(3)
    assert (pool.allocator.free_lists, pool.allocator.allocations) == previous
    assert pool.regions == regions_before
    tail = pool.alloc_region(2)
    assert (tail.base, tail.size) == (12, 2)

    async def check():
        await parent.write(8, b"abc")
        await parent.write(12, b"de")
        assert bytes(await first.read(0, 3)) == b"abc"
        assert bytes(await tail.read(0, 2)) == b"de"

    asyncio.run(check())
