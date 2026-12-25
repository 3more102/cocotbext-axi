# SPDX-License-Identifier: MIT

import os
from pathlib import Path
import sys

import cocotb
import pytest
from cocotb_tools.runner import get_runner
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer, with_timeout
from cocotb.types import LogicArray

from cocotbext.axi import AxiStreamBus, AxiStreamSink, AxiStreamMonitor


async def setup(dut):
    dut.rst.value = 0
    dut.axis_tvalid.value = 0
    dut.axis_tdata.value = 0
    dut.axis_tkeep.value = 0
    dut.axis_tlast.value = 0
    dut.axis_tid.value = 0
    dut.axis_tdest.value = 0
    dut.axis_tuser.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    sink = AxiStreamSink(AxiStreamBus.from_prefix(dut, "axis"), dut.clk, dut.rst)
    monitor = AxiStreamMonitor(AxiStreamBus.from_prefix(dut, "axis"), dut.clk, dut.rst)
    await FallingEdge(dut.clk)
    dut.rst.value = 1
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await FallingEdge(dut.clk)
    return sink, monitor


async def send(dut, data, keep, last=1):
    await FallingEdge(dut.clk)
    dut.axis_tdata.value = LogicArray(data)
    dut.axis_tkeep.value = keep
    dut.axis_tlast.value = last
    dut.axis_tvalid.value = 1
    while True:
        await RisingEdge(dut.clk)
        if int(dut.axis_tready.value):
            break
    await FallingEdge(dut.clk)
    dut.axis_tvalid.value = 0


@cocotb.test()
async def masked_unknown_lanes(dut):
    sink, monitor = await setup(dut)
    # Masked X/Z lanes must not abort; valid bytes 0x22,0x44 preserved.
    await send(dut, "00010010" + "00100010" + "XXXXXXXX" + "01000100", 0b0101)
    for receiver in (sink, monitor):
        frame = await with_timeout(receiver.recv(compact=False), 100, "ns")
        assert list(frame.tkeep) == [1, 0, 1, 0]
        assert frame.tdata[0] == 0x44
        assert frame.tdata[1] == 0
        assert frame.tdata[2] == 0x22
        # An already-known masked lane must retain its raw value.
        assert frame.tdata[3] == 0x12
        frame.compact()
        assert bytes(frame.tdata) == b"\x44\x22"
    # All-zero mask is a legal transfer with no payload bytes, including Z bits.
    await send(dut, "ZZZZZZZZ" + "XXXXXXXX" + "ZZZZZZZZ" + "XXXXXXXX", 0)
    for receiver in (sink, monitor):
        frame = await with_timeout(receiver.recv(compact=False), 100, "ns")
        assert list(frame.tkeep) == [0, 0, 0, 0]
        assert bytes(frame.tdata) == b"\0" * 4
        frame.compact()
        assert bytes(frame.tdata) == b""
    # Mixed two-beat frame with known data in both enabled lanes.
    await send(dut, "01010101" + "XXXXXXXX" + "01100110" + "00010001", 0b1011, 0)
    await send(dut, "ZZZZZZZZ" + "10101010" + "XXXXXXXX" + "00100010", 0b0101)
    for receiver in (sink, monitor):
        frame = await with_timeout(receiver.recv(), 100, "ns")
        assert bytes(frame.tdata) == b"\x11\x66\x55\x22\xaa"


@cocotb.test(expect_error=ValueError)
async def unknown_in_kept_lane_is_rejected(dut):
    await setup(dut)
    await send(dut, "00010010" + "00100010" + "XXXXXXXX" + "01000100", 0b0011)
    await Timer(100, unit="ns")
    raise AssertionError("Unknown kept lane did not fail")


@pytest.mark.skipif(os.getenv("SIM", "icarus") != "icarus", reason="requires a four-state Verilog simulator")
def test_axis_masked(request):
    tests_dir = Path(__file__).resolve().parent
    sys.path.append(str(tests_dir))
    build_dir = tests_dir / "sim_build" / request.node.name
    runner = get_runner("icarus")
    runner.build(
        sources=[tests_dir / "test_axis.v"],
        hdl_toplevel="test_axis",
        parameters={"DATA_W": 32, "KEEP_W": 4},
        always=True,
        build_dir=build_dir,
    )
    runner.test(
        hdl_toplevel="test_axis",
        test_module=Path(__file__).stem,
        build_dir=build_dir,
    )
