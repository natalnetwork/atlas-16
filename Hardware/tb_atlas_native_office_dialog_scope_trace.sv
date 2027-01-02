`timescale 1ns/1ps
// Replays scope-visible events from actual protected native functional
// ROM execution. Independent app/page/notice and display model binding
// remain fixtures, not a physical operating permission.
module tb_atlas_native_office_dialog_scope_trace #(
 parameter integer ENTRY=-1,VALID_START=-1,VALID_OK=-1,INIT_SELECTED=-1,PRESENTED=-1,
 KEY_SAMPLE=-1,UP_WRITE=-1,DOWN_WRITE=-1,CHOICE=-1,CANCEL=-1,DENIED=-1,TRAP=-1
);
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1,modal_live=1,notice_pending=1,page_verified=1,gate_owned=1,present_proven=1,irq_context=0;
 logic [31:0] expected_serial=1,expected_ticket=32'h12345678;
 logic [15:0] expected_owner=77;
 logic [7:0] expected_profile=1,expected_mode=2;logic expected_bank=0,expected_save=0;
 logic [8:0] expected_first=0;logic [2:0] expected_rows=4;
 logic cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0;
 logic [14:0] cpu_pc=0;logic [2:0] selected_page=0;
 logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;
 logic result_ack=0;logic [31:0] ack_serial=0,ack_ticket=0;
 wire pending,canceled,save,active,visible,bank;
 wire [31:0] serial,ticket;wire [15:0] owner;wire [7:0] profile,mode;wire [8:0] index;
 atlas_native_office_dialog_scope #(.ENTRY(ENTRY),.VALID_START(VALID_START),.VALID_OK(VALID_OK),.INIT_SELECTED(INIT_SELECTED),
 .PRESENTED(PRESENTED),.KEY_SAMPLE(KEY_SAMPLE),.UP_WRITE(UP_WRITE),.DOWN_WRITE(DOWN_WRITE),.CHOICE(CHOICE),.CANCEL(CANCEL),.DENIED(DENIED),.TRAP(TRAP)) dut(.*);
 int checks=0,lines=0,decisions=0,expect_decisions=0,expect_revoked=0,f,n;
 int pc,pg,rd,wr,a,wd,rv,l,g,p,want,row;
 reg [4095:0] fname;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit ok,input string msg);begin if(ok!==1'b1)$fatal(1,"%s line=%0d pc=%0d active=%b visible=%b pending=%b index=%d",msg,lines,pc,active,visible,pending,index);checks++;end endtask
 initial begin
  if(!$value$plusargs("trace=%s",fname))$fatal;
  if($value$plusargs("serial=%d",expected_serial))begin end
  if($value$plusargs("owner=%d",expected_owner))begin end
  if($value$plusargs("profile=%d",expected_profile))begin end
  if($value$plusargs("mode=%d",expected_mode))begin end
  if($value$plusargs("bank=%d",expected_bank))begin end
  if($value$plusargs("save=%d",expected_save))begin end
  if($value$plusargs("rows=%d",expected_rows))begin end
  if($value$plusargs("decisions=%d",expect_decisions))begin end
  if($value$plusargs("revoked=%d",expect_revoked))begin end
  f=$fopen(fname,"r");if(!f)$fatal;tick;reset=0;tick;
  n=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d %d",pc,pg,rd,wr,a,wd,rv,l,g,p,want,row);
  while(n==12)begin
   lines++;cpu_retire=1;cpu_pc=pc;selected_page=pg;cpu_read_intent=rd;cpu_mem_write=wr;cpu_addr=a;cpu_wdata=wd;cpu_rdata=rv;
   modal_live=l;gate_owned=g;present_proven=p;tick;
   if(want>0)begin
    ck(pending&&serial==expected_serial&&ticket==expected_ticket&&owner==expected_owner&&profile==expected_profile&&mode==expected_mode&&bank==expected_bank&&save==expected_save,"exact decision context");
    ck(canceled==(want==2)&&index==row,"exact independent decision row");decisions++;
    $display("PROPOSAL %0d %0d %0d %0d %0d %0d %0d %0d %0d",serial,ticket,owner,index,profile,mode,bank,save,canceled);
   end else if(decisions==0)ck(!pending,"no early decision");
   cpu_retire=0;cpu_read_intent=0;cpu_mem_write=0;tick;
   n=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d %d",pc,pg,rd,wr,a,wd,rv,l,g,p,want,row);
  end
  ck((n==-1||$feof(f))&&decisions==expect_decisions,"expected complete trace");
  if(decisions!=0&&!expect_revoked)begin
   ck(pending,"held read-only proposal survives scrub");
   result_ack=1;ack_serial=expected_serial;ack_ticket=expected_ticket;tick;ck(!pending,"exact result ACK");
  end else ck(!pending,"no result from refused case");
  $display("PASS actual native modal trace %0d events, %0d witness checks, %0d decisions",lines,checks,decisions);$finish;
 end
endmodule
