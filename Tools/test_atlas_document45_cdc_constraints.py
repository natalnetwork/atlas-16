#!/usr/bin/env python3
"""Tcl orchestration on actual prior register names plus staged sprite fixture.

No TimeQuest execution or physical timing claim. Clock-domain ownership is
derived from the source contracts; the actual vendor selection must prove it.
"""
import argparse,re,subprocess,tempfile
from pathlib import Path
from review_atlas_document45_cdc import archive_rows
ROOT=Path(__file__).resolve().parents[1]
TCL=ROOT/'Hardware/experimental/atlas_document45_cdc_candidate.tcl'
def rows(path):
 r=archive_rows(path);names=[l.split('\t')[0] for l in r['register_inventory.tsv'].decode().splitlines()[1:]]
 out={}
 for n in names:
  field=n.split('|')[-1]
  if 'atlas_vga_frame_mailbox:' in n:clk='S' if field.startswith(('received','ack','req_sync','overrun_sync')) and not field.startswith('ack_sync') else 'P'
  elif 'atlas_854_progress:' in n:clk='S' if field.startswith(('progress_','ack','req_sync')) and not field.startswith('ack_sync') else 'P'
  elif 'atlas_854_line_slot:' in n:clk='P' if field.startswith(('pixel_','read_','rd_','ack','req_sync')) and not field.startswith('ack_sync') else 'S'
  elif 'atlas_vga_commit:' in n:clk='P' if field.startswith(('pending','active','ack','req_sync')) and not field.startswith(('ack_sync','ack_seen')) else 'S'
  elif 'atlas_720_display_select:' in n:clk='P' if field.startswith(('selected','request_sync','graphics')) else 'S'
  elif 'atlas_720_text_mode:' in n:clk='S' if field.startswith(('req_bank','ack_sync','filling','fill_bank','stage','reject')) else 'P'
  elif 'atlas_sprite_cache:cache|' in n:
   clk='P' if field.startswith(('req1','req2','ack_toggle','active','result','read_valid')) else 'S'
   if re.fullmatch(r'(frame|present|xs|ys|keys|flags)_q\[[01]\]\[\d+\](?:~DUPLICATE(?:_\d+)?)?',field):
    out[n.replace(field,'captured_'+field.replace('_q','',1).split('~')[0])]='P'
  elif 'atlas_irq_vblank:' in n:clk='P' if field.startswith('toggle') else 'S'
  elif 'atlas_mode:mode_select|hack_plus' in n:clk='S'
  elif 'atlas_adv7513_cold_policy:policy|ready' in n:clk='S'
  elif 'atlas_native720_hdmi_out:' in n:clk='P'
  elif 'atlas16_top:core|external_720p.reset_pipe' in n or 'atlas16_top:core|pixel_mode_sync' in n:clk='P'
  elif 'atlas_board_key_reset:board_key|' in n or 'extended_mailbox|atlas_hps_avalon_agent:implementation|saved_addr[4]' in n:clk='S'
  else:continue
  out[n]=clk
 return out
STUB=r'''
set inventory {}
set fp [open [lindex $argv 0] r]
while {[gets $fp line]>=0} {lassign [split $line "\t"] name domain;dict set inventory $name $domain}
close $fp
proc get_registers args {
 global inventory
 set names [lindex $args end]
 if {$names eq "*"} {return [dict keys $inventory]}
 set out {}
 foreach n $names {if {[dict exists $inventory $n]} {lappend out $n}}
 return $out
}
proc foreach_in_collection {v collection body} {upvar 1 $v item;foreach item $collection {uplevel 1 $body}}
proc get_collection_size {c} {llength $c}
proc get_register_info {opt reg} {
 if {$opt eq "-name"} {return $reg}
 if {$opt eq "-clock_edges"} {return [list "edge:$reg"]}
 error "unsupported register info"
}
set variant [lindex $argv 2]
set target {}
foreach name [dict keys $inventory] {if {[string match {*frame_mailbox:frame_mailbox|req} $name]} {set target $name;break}}
set atlas_d45_strict_clock [expr {$variant ne "defer"}]
proc get_edge_info {opt edge} {
 global inventory variant target
 if {$opt ne "-src"} {error "unsupported edge info"}
 set edge [lindex $edge 0]
 if {[string first "edge:" $edge]==0} {return "pin:[string range $edge 5 end]"}
 if {[string first "synch:" $edge]==0} {
  set name [string range $edge 6 end]
  if {$name eq $target && $variant ne "direct"} {return "buffer:$name"}
  return "driver:[dict get $inventory $name]"
 }
 if {[string first "bufferedge:" $edge]==0} {
  set name [string range $edge 11 end]
  if {$variant eq "cycle"} {return "buffer:$name"}
  if {$variant eq "wrong_buffer"} {return "driver:[expr {[dict get $inventory $name] eq "P"?"S":"P"}]"}
  return "driver:[dict get $inventory $name]"
 }
 error "unknown edge"
}
proc get_node_info {opt pin} {
 global variant
 if {[string first "buffer:" $pin]==0} {
  if {$opt eq "-name"} {if {$variant in {unknown defer}} {return "ordinary_logic"};return {native_pixel.pll|altera_pll_i|outclk_wire[0]~CLKENA0|out}}
  if {$opt eq "-type"} {return [expr {$variant in {unknown defer}?"comb":"pin"}]}
  if {$opt eq "-cell"} {return "buffer_cell"}
  if {$opt eq "-synch_edges"} {
   if {$variant eq "ambiguous"} {return [list "bufferedge:[string range $pin 7 end]" extra]}
   return [list "bufferedge:[string range $pin 7 end]"]
  }
 }
 if {$opt ne "-synch_edges"} {error "unsupported node info"}
 return [list "synch:[string range $pin 4 end]"]
}
proc get_cell_info {opt cell} {global variant;if {$variant in {unknown defer}} {return "cyclonev_lcell_comb"};return "cyclonev_clkctrl"}
proc get_clocks {filter} {return {S P}}
proc get_clock_info {opt c} {
 if {$opt eq "-name"} {return $c}
 if {$opt eq "-targets"} {return [list "driver:$c"]}
 error "unsupported clock info"
}
set cuts 0;set maxs 0;set mins 0;set skews 0
proc assert_pair {argslist} {
 global inventory
 set a [lindex $argslist 1];set b [lindex $argslist 3]
 if {[llength $a]==0||[llength $b]==0} {error "empty pair"}
 foreach x $a {foreach y $b {if {[dict get $inventory $x] eq [dict get $inventory $y]} {error "same clock cut"}}}
}
proc set_false_path args {
 global cuts;assert_pair $args;incr cuts
 foreach n [lindex $args 3] {
  if {[regexp {\|(req_sync|ack_sync|request_sync|overrun_sync|hdmi_ready_sync|pixel_mode_sync)\[1\]} $n]} {error "cut second stage"}
  if {[regexp {\|(captured_|active_|received|progress_|pixel_base)} $n]} {error "bundle falsely cut"}
 }
}
proc set_max_delay args {global maxs;assert_pair $args;incr maxs;if {[lindex $args 4]<=0} {error "max"}}
proc set_min_delay args {global mins;assert_pair $args;incr mins;if {[lindex $args 4]>=0} {error "min"}}
proc set_max_skew args {global skews;assert_pair $args;incr skews;if {[lindex $args 4]<=0} {error "skew"}}
source [lindex $argv 1]
if {[catch {atlas_d45_apply S P} e]} {puts "FAIL $e cuts=$cuts bundles=$maxs";exit 2}
puts "PASS cuts=$cuts max=$maxs min=$mins skew=$skews"
'''
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);a=p.parse_args();inventory=rows(a.evidence)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);f=d/'fixture.tcl';f.write_text(STUB);iv=d/'inventory.tsv'
  def run(data,variant="direct"):
   iv.write_text(''.join(n+'\t'+c+'\n' for n,c in data.items()))
   return subprocess.run(['tclsh',str(f),str(iv),str(TCL),variant],capture_output=True,text=True,timeout=60)
  r=run(inventory);assert r.returncode==0,r.stdout+r.stderr
  print(r.stdout.strip())
  for k in ('|atlas_vga_frame_mailbox:frame_mailbox|req_sync[0]','|atlas_sprite_cache:cache|captured_frame[0][7]','|external_720p.reset_pipe[0]'):
   n=next(n for n in inventory if n.endswith(k))
   bad=dict(inventory);bad[n]='P' if bad[n]=='S' else 'S'
   r=run(bad);assert r.returncode!=0 and 'cuts=0 bundles=0' in r.stdout,r.stdout+r.stderr
  r=run(inventory,'buffer');assert r.returncode==0 and 'deferred=0 buffered=1' in r.stdout,r.stdout+r.stderr
  for variant in ('unknown','cycle','ambiguous','wrong_buffer'):
   r=run(inventory,variant);assert r.returncode!=0 and 'cuts=0 bundles=0' in r.stdout,(variant,r.stdout,r.stderr)
  r=run(inventory,'defer');assert r.returncode==0 and 'deferred=1 buffered=0' in r.stdout and 'CLOCK PROOF DEFERRED' in r.stdout,r.stdout+r.stderr
  print('PASS buffered proof, 4 strict topology mutations, diagnostic-only deferred proof')
  print('PASS three wrong-domain mutations rejected before any exception applied; no actual vendor timing')
if __name__=='__main__':main()
