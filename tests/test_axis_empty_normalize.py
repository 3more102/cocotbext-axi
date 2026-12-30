import pytest

from cocotbext.axi import AxiStreamFrame


@pytest.mark.parametrize("data", [b"", []])
@pytest.mark.parametrize("field", ["tkeep", "tid", "tdest", "tuser"])
def test_empty_sideband_normalization(data, field):
    frame = AxiStreamFrame(data, **{field: []})
    frame.normalize()
    assert len(frame.tdata) == 0
    assert frame.tkeep == frame.tid == frame.tdest == frame.tuser == []
    frame.normalize()
    assert frame.tkeep == frame.tid == frame.tdest == frame.tuser == []


def test_empty_frame_default_normalization_twice():
    frame = AxiStreamFrame()
    frame.normalize()
    frame.normalize()
    assert frame.tkeep == frame.tid == frame.tdest == frame.tuser == []


def test_nonempty_frame_extends_sidebands():
    frame = AxiStreamFrame(b"ABC", tkeep=[1, 0], tid=3, tdest=[5], tuser=[2, 4])
    frame.normalize()
    assert frame.tdata == b"ABC"
    assert frame.tkeep == [1, 0, 0]
    assert frame.tid == [3, 3, 3]
    assert frame.tdest == [5, 5, 5]
    assert frame.tuser == [2, 4, 4]
