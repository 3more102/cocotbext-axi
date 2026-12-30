import pytest
from cocotbext.axi.sparse_memory import SparseMemory


@pytest.mark.parametrize("size", [0, 1, 4096, 8193])
def test_empty_forward_slices(size):
    mem = SparseMemory(size)
    for key in (slice(size, size), slice(size+1, size+2), slice(size, 0), slice(0,0)):
        assert mem[key] == b""
        mem[key] = b""
        assert not mem.segs
        with pytest.raises(IndexError):
            mem[key] = b"x"
        assert not mem.segs


def test_nonempty_and_raw_access_controls():
    mem = SparseMemory(8193)
    mem[4094:4099] = b"abcde"
    assert mem[4094:4099] == b"abcde"
    assert mem[-1:] == b"\0"
    with pytest.raises(ValueError):
        mem.read(8193, 0)
    with pytest.raises(ValueError):
        mem.write(8193, b"")
    with pytest.raises(IndexError):
        mem[4094:4099] = b"x"
    with pytest.raises(IndexError):
        mem[1:2:2]
