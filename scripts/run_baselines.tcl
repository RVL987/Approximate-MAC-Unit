# run_baselines.tcl  -  same flow as run_all.tcl for the truncation baselines
#   MODE 1 = truncation, K = 2, 3, 4, 6, 8
#   MODE 2 = truncation + constant, K = 4, 6, 8
#   (MODE 0, the proposed design, is already in results/summary.csv)
# Run from the Vivado Tcl console:
#     cd <path>/approx_mac
#     source scripts/run_baselines.tcl
# For each K: out-of-context synthesis with DSPs disabled, place & route,
#   pass 1 at an aggressive clock to estimate the minimum period,
#   pass 2 at that period to confirm timing is met (reported Fmax),
#   pass 3 at 100 MHz for dynamic power (vectorless, random-data activity).
# Output: results/summary.csv and per-K reports in results/K<k>/

set part       xc7a100tcsg324-1
set cfgs       {{2 1} {3 1} {4 1} {6 1} {8 1} {4 2} {6 2} {8 2}}
set t_try      4.0      ;# ns, aggressive first-pass period
set t_power    10.0     ;# ns, common 100 MHz clock for power
set root       [file normalize [file join [file dirname [info script]] ..]]
set out        [file join $root results]
file mkdir $out

proc build {k period {mode 0}} {
    global part root
    close_project -quiet
    create_project -in_memory -part $part
    read_verilog [list [file join $root rtl approx_mult8.v] [file join $root rtl mac_top.v]]
    synth_design -top mac_top -part $part -mode out_of_context \
                 -generic K=$k -generic MODE=$mode -max_dsp 0 -flatten_hierarchy rebuilt
    create_clock -period $period -name clk [get_ports clk]
    opt_design
    place_design
    route_design
}

proc wns {} {
    return [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
}

proc ncells {filter} {
    return [llength [get_cells -hierarchical -quiet -filter $filter]]
}

set csv [open [file join $out baselines.csv] w]
puts $csv "K,MODE,LUT,FF,CARRY4,DSP,Fmax_MHz,period_ns,WNS_ns,Pdyn_100MHz_mW,E_per_MAC_pJ"

foreach cfg $cfgs {
    lassign $cfg k mode
    set dir [file join $out K${k}_M$mode]
    file mkdir $dir

    # ---- pass 1: estimate the minimum period ----
    build $k $t_try $mode
    set w1   [wns]
    set tmin [expr {$t_try - $w1}]

    # ---- pass 2: confirm timing at that period (retry with margin) ----
    set period [expr {ceil(($tmin + 0.05) * 100.0) / 100.0}]
    for {set i 0} {$i < 4} {incr i} {
        build $k $period $mode
        set w2 [wns]
        if {$w2 >= 0} break
        set period [expr {$period + 0.10}]
    }
    set fmax [expr {1000.0 / $period}]
    set lut  [ncells {PRIMITIVE_GROUP == LUT}]
    set ff   [ncells {PRIMITIVE_GROUP == FLOP_LATCH}]
    set cy   [ncells {REF_NAME == CARRY4}]
    set dsp  [ncells {REF_NAME =~ DSP48*}]
    report_utilization -hierarchical -file [file join $dir util_hier.rpt]
    report_utilization               -file [file join $dir util.rpt]
    report_timing_summary            -file [file join $dir timing.rpt]

    # ---- pass 3: dynamic power at a common 100 MHz clock ----
    build $k $t_power $mode
    set_switching_activity -toggle_rate 50 -static_probability 0.5 [get_ports {a[*] b[*]}]
    set_switching_activity -toggle_rate 0  -static_probability 1   [get_ports en]
    set_switching_activity -toggle_rate 0  -static_probability 0   [get_ports {rst clear}]
    set_units -power mW
    report_power -file [file join $dir power_100MHz.rpt]
    set pr [report_power -return_string]
    set pdyn "NA"
    regexp {Dynamic \(mW\)\s*\|\s*([0-9.]+)} $pr -> pdyn
    if {$pdyn ne "NA"} {
        set e_pj [format %.2f [expr {$pdyn / 100.0 * 1000.0}]]
    } else {
        set e_pj "NA"
    }

    puts $csv [format "%d,%d,%d,%d,%d,%d,%.1f,%.2f,%.3f,%s,%s" \
               $k $mode $lut $ff $cy $dsp $fmax $period $w2 $pdyn $e_pj]
    flush $csv
    puts "==== K=$k MODE=$mode  LUT=$lut FF=$ff CARRY4=$cy DSP=$dsp  Fmax=[format %.1f $fmax] MHz (WNS=$w2)  Pdyn=$pdyn mW ===="
}
close $csv
close_project -quiet
puts "Done. Results in [file join $out baselines.csv]"
