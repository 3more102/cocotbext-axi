"""Scalar tkeep is replicated per data item, like scalar frame metadata."""
import pytest

from cocotbext.axi import AxiStreamFrame


@pytest.mark.parametrize("value", [0, 1, False, True])
@pytest.mark.parametrize("length", [1, 3, 16])
@pytest.mark.parametrize("copy", [False, True])
def test_scalar_tkeep_normalize(value, length, copy):
    original = AxiStreamFrame(bytes(range(length)), tkeep=value,
                              tid=5, tdest=6, tuser=7)
    frame = AxiStreamFrame(original) if copy else original
    frame.normalize()
    assert frame.tkeep == [value] * length
    assert frame.tid == [5] * length
    assert frame.tdest == [6] * length
    assert frame.tuser == [7] * length
    assert bytes(frame) == bytes(range(length))
    if copy:
        assert original.tkeep == value
    frame.compact()
    assert bytes(frame) == (bytes(range(length)) if value else b"")


@pytest.mark.parametrize("keep", [None, [1], [0, 1], [1, 0, 1, 0]])
def test_list_and_default_tkeep_unchanged(keep):
    original = AxiStreamFrame(b"abc", tkeep=keep)
    frame = AxiStreamFrame(original)
    frame.normalize()
    expected = [1] * 3 if keep is None else keep[:3] + [keep[-1]] * max(0, 3 - len(keep))
    assert frame.tkeep == expected
    assert original.tkeep == keep
