# run_sims.tcl  -  runs the self-checking testbenches with xsim, no project needed
# Run from the Vivado Tcl console:
#     cd <path>/approx_mac
#     source scripts/run_sims.tcl
# Each testbench must print "RESULT: PASS". Logs go to results/sim/.

set root [file normalize [file join [file dirname [info script]] ..]]
set dir  [file join $root results sim]
file mkdir $dir
foreach f {exp_all.mem exp_base.mem} { file copy -force [file join $root mem $f] [file join $dir $f] }

proc tool {name args} {
    set exe [auto_execok $name]
    if {$exe eq ""} { error "$name not found on PATH" }
    catch {exec {*}$exe {*}$args} msg
    return $msg
}

set here [pwd]
cd $dir
tool xvlog [file join $root rtl approx_mult8.v] [file join $root rtl mac_top.v]
foreach tb {tb_mult tb_base tb_mac} {
    tool xvlog -sv [file join $root tb $tb.sv]
    tool xelab $tb -s snap_$tb
    set log [tool xsim snap_$tb -runall]
    set fh [open $tb.log w]; puts $fh $log; close $fh
    set res "no RESULT line (see $tb.log)"
    foreach line [split $log \n] { if {[string match "*RESULT*" $line]} { set res $line } }
    puts "==== $tb: $res"
}
cd $here
