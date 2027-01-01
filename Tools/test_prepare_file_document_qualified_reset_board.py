#!/usr/bin/env python3
"""Exact document board key qualifier and continuity guard composition."""
import argparse,subprocess,tempfile
from pathlib import Path
from prepare_file_document_continuity_board import render,TOP
from test_prepare_file_document_board import elaborate,declarations,require
from review_overlay_qsys_files import instances,one
try:from prepare_file_document_qualified_reset_board import qualify,verify
except ImportError as e:raise AssertionError('missing document board reset qualifier') from e
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args();old=render();new=qualify(old)
 verify(old,new);assert new.count('KEY[0]')==1 and new.count('qualified_key0_n')==13
 assert declarations(old,TOP)==declarations(new,TOP)
 for before,after in [('.key_n(KEY[0])','.key_n(KEY[1])'),('!qualified_key0_n||port_reset_active||!file_board_ready','!KEY[0]||port_reset_active||!file_board_ready'),('qualified_key0_n&&!client_hold','KEY[0]&&!client_hold'),('.reset_reset_n(qualified_key0_n)','.reset_reset_n(KEY[0])'),('.qualified_key_n(qualified_key0_n)','.qualified_key_n()')]:
  assert before in new
  try:verify(old,new.replace(before,after,1))
  except (ValueError,AssertionError):pass
  else:raise AssertionError('unsafe reset mutation accepted '+before)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);source=d/(TOP+'.sv');source.write_text(new)
  from prepare_file_document_continuity_board import MODULE
  bind=one(instances(new,MODULE),'Qsys')[2]
  elaborate(a.iverilog_root.resolve(),source,TOP,bind,d)
  iv=a.iverilog_root.resolve();cmd=[str(iv/'bin/iverilog'),'-B',str(iv/'lib/x86_64-linux-gnu/ivl'),'-g2012'];hw=ROOT/'Hardware'
  for tb,sources in [('tb_atlas_board_key_reset',['atlas_board_key_reset.sv']),('tb_atlas_fpga_continuity_guard',['atlas_fpga_continuity_guard.sv']),('tb_atlas_document_board_key_continuity',['atlas_board_key_reset.sv','atlas_fpga_continuity_guard.sv'])]:
   v=d/(tb+'.vvp');subprocess.run(cmd+['-s',tb,'-o',str(v),*map(str,(hw/n for n in sources)),str(hw/(tb+'.sv'))],check=True)
   subprocess.run([str(iv/'bin/vvp'),'-M',str(iv/'lib/x86_64-linux-gnu/ivl'),str(v)],check=True)
 print('PASS document board exact reset transform, unchanged pins, 5 structural defects, qualifier/continuity tests')
if __name__=='__main__':main()
