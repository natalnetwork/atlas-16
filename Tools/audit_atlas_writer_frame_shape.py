#!/usr/bin/env python3
"""Compare independently generated narrow shape to actual native GUI frame bank."""
import audit_atlas_writer_receipt_hooks as hooks
from atlas_writer_frame_capture import frame_words
from test_atx3_banked import frame_ddr
Original=hooks.Trace
class Trace(Original):
 def step_native(self):
  name=self.watch.get((self.sel if self.pc>=24576 else None,self.pc))
  if name=='SHELL_APP_GUI_OK':
   raw=self.banks[210+self.ram[2806]];f=frame_ddr(self,self.ram[2806]);expected=frame_words(f.view.text,f.view.caret)
   assert raw[:76]==expected[:76] and raw[260:260+raw[1]]==expected[260:260+expected[1]]
   print('PASS actual frame shape',self.phase,'length',len(f.view.text),flush=True)
  super().step_native()
if __name__=='__main__':
 hooks.Trace=Trace
 try:hooks.run()
 finally:hooks.Trace=Original
