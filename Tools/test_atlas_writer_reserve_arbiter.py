#!/usr/bin/env python3
"""Synthetic reserved-bank range rule in existing arbiter CHECK cycle.

No production RTL edits, no trusted scope source, no physical allocation.
"""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def once(s,old,new):
 assert s.count(old)==1,old
 return s.replace(old,new,1)
def run(iv):
 hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl'
 source=(hw/'atlas_mem_burst_arbiter.sv').read_text();tb=(hw/'tb_mem_burst_arbiter.sv').read_text()
 tb=once(tb,'module tb_mem_burst_arbiter #(parameter N=3);','module tb_writer_reserve_arbiter #(parameter N=5);')
 tb=once(tb,'reg clk=0,rst=1;','reg clk=0,rst=1;logic scope=0;')
 tb=once(tb,'q=0; qa=~qa;','q=0; scope=~scope; qa=~qa;')
 anchor='        reset_all;\n        valid_transfer(0,0,1,0,-1);'
 extra='''        reset_all;
        // Exact captured scope on the grant edge, then deliberately flip
        // before CHECK. Only CPU master 0 can access the reserved region.
        for(integer m=0;m<N;m++)begin
          scope=0; local_invalid(m,26'h0de000,1,0);
          scope=0; local_invalid(m,26'h0defff,1,1);
          scope=1;
          if(m==0)valid_transfer(m,26'h0de000,1,0,-1);
          else local_invalid(m,26'h0de000,1,0);
          scope=1;
          if(m==0)valid_transfer(m,26'h0defff,1,1,-1);
          else local_invalid(m,26'h0defff,1,1);
          scope=1;local_invalid(m,26'h0ddfff,2,0);
          scope=1;local_invalid(m,26'h0defff,2,0);
          scope=1;local_invalid(m,26'h0de010,2,0);
          scope=0;valid_transfer(m,26'h0ddfe0,32,0,-1);
          scope=0;valid_transfer(m,26'h0df000,32,0,-1);
        end
        scope=1'bx;local_invalid(0,26'h0de000,1,0);scope=0;
        $display("PASS reserved bank range, captured scope, five masters and boundary bursts");
        reset_all;
        valid_transfer(0,0,1,0,-1);'''
 tb=once(tb,anchor,extra)
 helper=hw/'atlas_writer_reserve_check.sv'
 if helper.exists():
  source=once(source,'module atlas_mem_burst_arbiter #','module atlas_mem_burst_arbiter_writer_trial #')
  source=once(source,'input logic clk,rst,','input logic clk,rst,\n    input logic writer_scope,')
  source=once(source,'wire bad_command=', '''logic captured_scope;
    wire reserve_denied;
    atlas_writer_reserve_check reserve_check(.cmd_addr(mem_req_addr),.cmd_last(captured_last),.cmd_len(mem_req_len),.cpu_master(owner==0),.captured_scope(captured_scope),.denied(reserve_denied));
    wire bad_command=reserve_denied || ''')
  source=once(source,'state<=IDLE; next_master<=0; owner<=0;','state<=IDLE; next_master<=0; owner<=0; captured_scope<=0;')
  source=once(source,'owner<=chosen;','owner<=chosen; captured_scope<=writer_scope;')
  tb=once(tb,'atlas_mem_burst_arbiter #','atlas_mem_burst_arbiter_writer_trial #')
  tb=once(tb,'.clk(clk),.rst(rst),.req_valid(q)', '.clk(clk),.rst(rst),.writer_scope(scope),.req_valid(q)')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);a=d/'arbiter.sv';t=d/'tb.sv';a.write_text(source);t.write_text(tb);exe=d/'sim'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_writer_reserve_arbiter','-o',str(exe),str(a),str(t),*([str(helper)] if helper.exists() else [])],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=60)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');run(p.parse_args().iverilog_root.resolve())
