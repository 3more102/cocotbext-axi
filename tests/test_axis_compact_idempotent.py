import pytest

from cocotbext.axi import AxiStreamFrame


def snapshot(frame):
    return (frame.tdata[:], frame.tkeep, frame.tid, frame.tdest, frame.tuser,
            frame.sim_time_start, frame.sim_time_end, frame.tx_complete)


@pytest.mark.parametrize("data,keep,tid", [
    (b"abc", [1, 1, 1], [7, 7, 7]),
    (b"abc", [1, 0, 1], [1, 2, 3]),
    (b"abc", [0, 0, 0], [1, 2, 3]),
    (b"", None, None),
    ([0x1234, 0x5678], [0, 1], [3, 3]),
])
def test_repeated_compact(data, keep, tid):
    frame = AxiStreamFrame(data, tkeep=keep, tid=tid, tdest=5, tuser=11)
    frame.normalize()
    frame.compact()
    expected = snapshot(frame)
    frame.compact()
    assert snapshot(frame) == expected
    frame.compact()
    assert snapshot(frame) == expected


@pytest.mark.parametrize("metadata,expected", [
    ((None, 3, [2, 2]), (None, 3, 2)),
    (([1, 2], [3, 3], 7), ([1, 2], 3, 7)),
    (([], None, False), (None, None, False)),
])
def test_compact_missing_mask(metadata, expected):
    frame = AxiStreamFrame(b"ab", tid=metadata[0], tdest=metadata[1],
                           tuser=metadata[2])
    frame.compact()
    assert frame.tdata == b"ab"
    assert frame.tkeep is None
    assert (frame.tid, frame.tdest, frame.tuser) == expected
