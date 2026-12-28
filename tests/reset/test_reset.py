"""Native reset admission tests for initially asserted and changing signals."""
import os
import sys
from pathlib import Path
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge
from cocotb_tools.runner import get_runner
from cocotbext.axi.reset import Reset
from cocotbext.axi import AxiStreamBus, AxiStreamSource

class ResetProbe(Reset):
    def __init__(self, signal, active):
        self.transitions=[]
        self._init_reset(signal, active)

    def _handle_reset(self, state):
        self.transitions.append(state)

@cocotb.test()
async def initially_asserted_and_runtime_edges(dut):
    dut.rst_high.value=1
    dut.rst_low.value=0
    await Timer(2, unit='ns')
    hi=ResetProbe(dut.rst_high,True)
    lo=ResetProbe(dut.rst_low,False)
    await Timer(2, unit='ns')
    for probe in (hi,lo):
        assert probe._reset_state is True
        assert probe.transitions == [True]
    dut.rst_high.value=0
    dut.rst_low.value=1
    await Timer(2, unit='ns')
    for probe in (hi,lo):
        assert probe.transitions == [True,False]
        probe.assert_reset(True)
    dut.rst_high.value=1
    dut.rst_low.value=0
    await Timer(2, unit='ns')
    for probe in (hi,lo):
        probe.assert_reset(False)
        assert probe._reset_state is True
        assert probe.transitions == [True,False,True]
    dut.rst_high.value=0
    dut.rst_low.value=1
    await Timer(2, unit='ns')
    for probe in (hi,lo):
        assert probe.transitions == [True,False,True,False]

@cocotb.test()
async def initially_deasserted_then_asserted(dut):
    dut.rst_high.value=0
    dut.rst_low.value=1
    await Timer(2, unit='ns')
    hi=ResetProbe(dut.rst_high,True)
    lo=ResetProbe(dut.rst_low,False)
    await Timer(2, unit='ns')
    for probe in (hi,lo):
        assert probe.transitions == [False]
    dut.rst_high.value=1
    dut.rst_low.value=0
    await Timer(2, unit='ns')
    for probe in (hi,lo):
        assert probe.transitions == [False,True]

@cocotb.test()
async def public_axis_source_holds_valid_until_release(dut):
    dut.rst_high.value=1
    dut.axis_tready.value=1
    dut.clk.value=0
    await Timer(2, unit='ns')
    source=AxiStreamSource(AxiStreamBus.from_prefix(dut,'axis'),dut.clk,dut.rst_high)
    cocotb.start_soon(Clock(dut.clk,2,unit='ns').start())
    await source.send(bytes([0x72]))
    for _ in range(6):
        await RisingEdge(dut.clk)
        await Timer(100,unit='ps')
        assert int(dut.axis_tvalid.value)==0, 'source transferred during initially asserted reset'
    dut.rst_high.value=0
    for _ in range(8):
        await RisingEdge(dut.clk)
        await Timer(100,unit='ps')
        if int(dut.axis_tvalid.value):
            assert int(dut.axis_tdata.value)==0x72
            return
    assert False, 'source did not resume after release'


def test_reset(request):
    here=Path(__file__).resolve().parent
    sim=os.getenv('SIM','icarus')
    runner=get_runner(sim)
    build=here/'sim_build'/request.node.name
    args=['-CFLAGS','-std=c++20'] if sim=='verilator' else []
    sys.path.append(str(here))
    runner.build(sources=[here/'test_reset.v'],hdl_toplevel='test_reset',
                 build_args=args,build_dir=build,always=True,timescale=('1ns','1ps'))
    runner.test(hdl_toplevel='test_reset',test_module='test_reset',
                build_dir=build,timescale=('1ns','1ps'))
