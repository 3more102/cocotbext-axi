TOPLEVEL_LANG = verilog
SIM ?= icarus
COCOTB_HDL_TIMEUNIT = 1ns
COCOTB_HDL_TIMEPRECISION = 1ps

COCOTB_TEST_MODULES = test_reset
COCOTB_TOPLEVEL = test_reset
MODULE = $(COCOTB_TEST_MODULES)
TOPLEVEL = $(COCOTB_TOPLEVEL)
VERILOG_SOURCES += $(CURDIR)/test_reset.v

ifeq ($(SIM), verilator)
    COMPILE_ARGS += -CFLAGS -std=c++20
endif

include $(shell cocotb-config --makefiles)/Makefile.sim
