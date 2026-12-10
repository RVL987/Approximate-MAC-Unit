# power_saif.tcl  -  activity-based (SAIF) dynamic power with real MLP operands
# Run from the Vivado Tcl console:
#     cd <path>/approx_mac
#     source scripts/power_saif.tcl
# Needs mem/ops.mem (python3 inference/dump_operands.py; already included).
# For each configuration:
#   1. implement at 100 MHz (same OOC, no-DSP flow as run_all.tcl),
#   2. write the post-route functional netlist,
#   3. simulate it in xsim with tb_saif.sv streaming the real operands and
#      record a SAIF file of the switching activity,
#   4. read the SAIF back into the routed design and report power.
# Output: results/saif_power.csv and results/saif/K<k>_M<mode>/

set part   xc7a100tcsg324-1
set cfgs   {{0 0} {4 0} {6 0} {8 0} {4 1} {4 2} {8 1} {8 2}}
set root   [file normalize [file join [file dirname [info script]] ..]]
set out    [file join $root results]
set glbl   [file join $::env(XILINX_VIVADO) data verilog src glbl.v]
file mkdir [file join $out saif]

proc build {k mode} {
    global part root
    close_project -quiet
    create_project -in_memory -part $part
    read_verilog [list [file join $root rtl approx_mult8.v] [file join $root rtl mac_top.v]]
    synth_design -top mac_top -part $part -mode out_of_context \
                 -generic K=$k -generic MODE=$mode -max_dsp 0 -flatten_hierarchy rebuilt
    create_clock -period 10.0 -name clk [get_ports clk]
    opt_design
    place_design
    route_design
}

# run an xsim tool (xvlog/xelab/xsim) in the current directory, show its log
proc tool {name args} {
    set exe [auto_execok $name]
    if {$exe eq ""} { error "$name not found on PATH" }
    set rc [catch {exec {*}$exe {*}$args} msg]
    puts $msg
    return $rc
}

set csv [open [file join $out saif_power.csv] w]
puts $csv "K,MODE,Pdyn_vectorless_mW,Pdyn_saif_mW,E_per_MAC_saif_pJ"

foreach cfg $cfgs {
    lassign $cfg k mode
    set dir [file join $out saif K${k}_M$mode]
    file mkdir $dir
    build $k $mode
    set_units -power mW

    # vectorless reference (same settings as run_all.tcl)
    set_switching_activity -toggle_rate 50 -static_probability 0.5 [get_ports {a[*] b[*]}]
    set_switching_activity -toggle_rate 0  -static_probability 1   [get_ports en]
    set_switching_activity -toggle_rate 0  -static_probability 0   [get_ports {rst clear}]
    set pv "NA"
    regexp {Dynamic \(mW\)\s*\|\s*([0-9.]+)} [report_power -return_string] -> pv
    reset_switching_activity -all

    # post-route functional netlist + simulation with the real operand stream
    write_verilog -mode funcsim -force [file join $dir mac_net.v]
    file copy -force [file join $root mem ops.mem] [file join $dir ops.mem]
    set fh [open [file join $dir saif.tcl] w]
    puts $fh "open_saif act.saif"
    puts $fh "log_saif \[get_objects -r /tb_saif/dut/*\]"
    puts $fh "run all"
    puts $fh "close_saif"
    puts $fh "quit"
    close $fh
    set here [pwd]
    cd $dir
    file delete -force act.saif
    tool xvlog -sv [file join $root tb tb_saif.sv]
    tool xvlog mac_net.v $glbl
    tool xelab -debug typical -L unisims_ver -L secureip tb_saif glbl -s snap_saif
    tool xsim snap_saif -tclbatch saif.tcl
    cd $here
    if {![file exists [file join $dir act.saif]]} { error "SAIF not produced for K=$k MODE=$mode, see logs in $dir" }

    read_saif -strip_path tb_saif/dut [file join $dir act.saif]
    report_power -file [file join $dir power_saif.rpt]
    set ps "NA"
    regexp {Dynamic \(mW\)\s*\|\s*([0-9.]+)} [report_power -return_string] -> ps
    set e "NA"
    if {$ps ne "NA"} { set e [format %.2f [expr {$ps / 100.0 * 1000.0}]] }
    puts $csv "$k,$mode,$pv,$ps,$e"
    flush $csv
    puts "==== K=$k MODE=$mode  vectorless=$pv mW  SAIF=$ps mW  E/MAC=$e pJ ===="
}
close $csv
close_project -quiet
puts "Done. Results in [file join $out saif_power.csv]"
