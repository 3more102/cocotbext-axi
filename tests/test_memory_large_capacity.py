import mmap
import sys

import pytest

from cocotbext.axi.memory import Memory
from cocotbext.axi.sparse_memory import SparseMemory


@pytest.mark.parametrize("size", [2**31, sys.maxsize, sys.maxsize+1, 2**64])
def test_sparse_capacity_without_python_len_limit(size):
    memory = Memory(size=size)
    assert memory.size == size
    memory.write(size-4, b"test")
    assert memory.read(size-4, 4) == b"test"
    assert memory.read(0, 4) == b"\0" * 4
    # Only the touched end page is allocated.
    assert len(memory.mem.segs) <= 2


def test_default_and_shared_sparse_memory():
    first = Memory()
    assert first.size == 2**64
    second = Memory(size=256, mem=first.mem)
    assert second.size == first.size
    assert second.mem is first.mem
    first.write_qword(first.size-8, 0x1234567890abcdef)
    assert second.read_qword(second.size-8) == 0x1234567890abcdef


def test_explicit_large_sparse_backing():
    storage = SparseMemory(2**65)
    memory = Memory(mem=storage)
    assert memory.size == storage.size
    memory.write(2**64, b"high")
    assert storage.read(2**64, 4) == b"high"


def test_mmap_keeps_existing_capacity_contract():
    with mmap.mmap(-1, 64) as storage:
        memory = Memory(size=999, mem=storage)
        assert memory.size == 64
        memory.write(60, b"mmap")
        assert storage[60:64] == b"mmap"


def test_large_sparse_hexdump_helpers(capsys):
    memory = Memory()
    address = memory.size-4
    memory.write(address, b"test")
    lines = memory.hexdump_lines(address, 4, prefix="RAM ")
    assert len(lines) == 1
    assert lines[0].startswith("RAM fffffffffffffffc: 74 65 73 74 ")
    assert lines[0].endswith(" test")
    assert memory.hexdump_str(address, 4, prefix="RAM ") == lines[0]
    memory.hexdump(address, 4, prefix="RAM ")
    assert capsys.readouterr().out == lines[0] + "\n"
