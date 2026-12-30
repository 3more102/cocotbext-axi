import pytest
from cocotbext.axi.memory import Memory
from cocotbext.axi.utils import hexdump_lines


@pytest.mark.parametrize("backing", ["sparse", "bytearray"])
@pytest.mark.parametrize("address,length", [(0, 4), (9, 5), (15, 17), (4090, 20), (4098, 3), (7, 0)])
def test_ram_hexdump_range(backing, address, length, capsys):
    data = bytes((i * 7 + 3) % 256 for i in range(8192))
    ram = Memory(size=len(data), mem=bytearray(data) if backing == "bytearray" else None)
    ram.write(0, data)
    expected = hexdump_lines(data[address:address + length], prefix="RAM ", offset=address)
    assert ram.hexdump_lines(address, length, "RAM ") == expected
    assert ram.hexdump_str(address, length, "RAM ") == "\n".join(expected)
    ram.hexdump(address, length, "RAM ")
    assert capsys.readouterr().out == "".join(line + "\n" for line in expected)


def test_hexdump_default_length_still_includes_rest(capsys):
    from cocotbext.axi.utils import hexdump, hexdump_str
    data = b"abcdef"
    assert hexdump_str(data, start=3).endswith("def")
    assert hexdump_str(data, start=3, length=0) == ""
    hexdump(data, start=3, length=0)
    assert capsys.readouterr().out == ""
