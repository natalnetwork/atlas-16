`timescale 1ns/1ps
// Actual functional native rendering retirement trace into admission,
// choice and coordinated supervisor. Stage/capture/drains and notice
// clearing remain explicit independent fixtures, not physical proof.
module tb_atlas_office_dialog_rearm_trace #(
 parameter integer ENTRY=-1,VALID_START=-1,VALID_OK=-1,INIT_SELECTED=-1,PRESENTED=-1,
 KEY_SAMPLE=-1,UP_WRITE=-1,DOWN_WRITE=-1,CHOICE=-1,CANCEL=-1,DENIED=-1,TRAP=-1,SCRUB_WRITE=-1,SCRUB_READ=-1
);
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1,modal_live=1,notice_pending=1,gate_owned=1,present_proven=1,irq_context=0;
 logic [31:0] expected_serial=1,expected_ticket=32'h12345678;
 logic [15:0] expected_owner=77,keyseq=9;
 logic [7:0] expected_profile=1,expected_mode=2;logic expected_bank=0,expected_save=0;
 logic [8:0] expected_first=0;logic [2:0] expected_rows=4;
 wire [253:0] context_value={64'd77,64'd88,expected_owner,expected_profile,expected_mode,expected_bank,expected_save,expected_serial,expected_ticket,expected_first,expected_rows,keyseq};
 logic cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0;
 logic [14:0] cpu_pc=0;logic [2:0] selected_page=0;
 logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;
 logic result_ack=0;logic [31:0] ack_serial=0,ack_ticket=0;
 logic capture_verified=1,supervisor_begin=0;
 logic aoi_h_drained=1,aoi_c_drained=1,adp_h_drained=0,adp_c_drained=0,native_clean=0;
 wire stage_release_accepted,notice_ack,rearm,rearm_fault,rearm_busy;wire [31:0] notice_ack_serial;
 wire pending,canceled,save,active,visible,bank,page_verified,release_allowed,choice_ack_allowed,cleaned,fault;
 wire [31:0] serial,ticket;wire [15:0] owner;wire [7:0] profile,mode;wire [8:0] index;
 atlas_native_office_dialog_scope #(.ENTRY(ENTRY),.VALID_START(VALID_START),.VALID_OK(VALID_OK),.INIT_SELECTED(INIT_SELECTED),
 .PRESENTED(PRESENTED),.KEY_SAMPLE(KEY_SAMPLE),.UP_WRITE(UP_WRITE),.DOWN_WRITE(DOWN_WRITE),.CHOICE(CHOICE),.CANCEL(CANCEL),.DENIED(DENIED),.TRAP(TRAP)) choice_scope(
 .clk(clk),.reset(reset),.cpu_rst(cpu_rst),.rom_trusted(rom_trusted),.hack_plus(hack_plus),.code_protected(code_protected),
 .modal_live(modal_live),.notice_pending(notice_pending),.page_verified(page_verified),.gate_owned(gate_owned),.present_proven(present_proven),.irq_context(irq_context),
 .expected_serial(expected_serial),.expected_ticket(expected_ticket),.expected_owner(expected_owner),.expected_profile(expected_profile),
 .expected_mode(expected_mode),.expected_bank(expected_bank),.expected_save(expected_save),.expected_first(expected_first),.expected_rows(expected_rows),
 .cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_mem_write(cpu_mem_write),.cpu_pc(cpu_pc),.selected_page(selected_page),
 .cpu_addr(cpu_addr),.cpu_wdata(cpu_wdata),.cpu_rdata(cpu_rdata),.result_ack(choice_ack_allowed),.ack_serial(ack_serial),.ack_ticket(ack_ticket),
 .pending(pending),.canceled(canceled),.save(save),.active(active),.visible(visible),.bank(bank),.serial(serial),.ticket(ticket),
 .owner(owner),.profile(profile),.mode(mode),.index(index));
 atlas_office_dialog_page_admission #(.ENTRY(ENTRY),.CHOICE(CHOICE),.CANCEL(CANCEL),.DENIED(DENIED),
 .TRAP(TRAP),.SCRUB_WRITE(SCRUB_WRITE),.SCRUB_READ(SCRUB_READ)) admission(
 .clk(clk),.reset(reset),.cpu_rst(cpu_rst),.rom_trusted(rom_trusted),.hack_plus(hack_plus),.code_protected(code_protected),
 .notice_live(modal_live&&notice_pending),.gate_owned(gate_owned),.irq_context(irq_context),.context_value(context_value),
 .capture_verified(capture_verified),.stage_release_accepted(stage_release_accepted),
 .cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_mem_write(cpu_mem_write),.cpu_pc(cpu_pc),.selected_page(selected_page),
 .cpu_addr(cpu_addr),.cpu_wdata(cpu_wdata),.cpu_rdata(cpu_rdata),.choice_pending(pending),.choice_canceled(canceled),
 .choice_serial(serial),.choice_ticket(ticket),.choice_index(index),.result_ack(result_ack),.ack_serial(ack_serial),.ack_ticket(ack_ticket),
 .page_verified(page_verified),.release_allowed(release_allowed),.choice_ack_allowed(choice_ack_allowed),.cleaned(cleaned),.fault(fault));
 atlas_office_dialog_rearm supervisor(
 .clk(clk),.reset(reset),.epoch_live(1'b1),.context_live(modal_live&&notice_pending),.session_begin(supervisor_begin),.notice_pending(notice_pending),
 .context_value(context_value),.stage_page_verified(capture_verified),.modal_release_allowed(release_allowed),
 .choice_ack_accepted(choice_ack_allowed),.modal_cleaned(cleaned),.native_clean(native_clean),.gate_free(!gate_owned),
 .aoi_h_drained(aoi_h_drained),.aoi_c_drained(aoi_c_drained),.adp_h_drained(adp_h_drained),.adp_c_drained(adp_c_drained),.participant_fault(fault),
 .stage_release(stage_release_accepted),.notice_ack(notice_ack),.rearm(rearm),.fault(rearm_fault),.busy(rearm_busy),.notice_ack_serial(notice_ack_serial));
 int checks=0,lines=0,decisions=0,expect_decisions=0,expect_revoked=0,expect_refused=0,released=0,f,n;
 int pc,pg,rd,wr,a,wd,rv,l,g,p,want,row;
 reg [4095:0] fname;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit ok,input string msg);begin if(ok!==1'b1)$fatal(1,"%s line=%0d pc=%0d state=%d fault=%b active=%b visible=%b pending=%b index=%d clean=%b supervisor=%d rearm_fault=%b native_clean=%b notice_ack=%b gate=%b",msg,lines,pc,admission.state,fault,active,visible,pending,index,cleaned,supervisor.state,rearm_fault,native_clean,notice_ack,gate_owned);checks++;end endtask
 initial begin
  if(!$value$plusargs("trace=%s",fname))$fatal;
  if($value$plusargs("serial=%d",expected_serial))begin end
  if($value$plusargs("ticket=%d",expected_ticket))begin end
  if($value$plusargs("keyseq=%d",keyseq))begin end
  if($value$plusargs("owner=%d",expected_owner))begin end
  if($value$plusargs("profile=%d",expected_profile))begin end
  if($value$plusargs("mode=%d",expected_mode))begin end
  if($value$plusargs("bank=%d",expected_bank))begin end
  if($value$plusargs("save=%d",expected_save))begin end
  if($value$plusargs("rows=%d",expected_rows))begin end
  if($value$plusargs("decisions=%d",expect_decisions))begin end
  if($value$plusargs("revoked=%d",expect_revoked))begin end
  if($value$plusargs("refused=%d",expect_refused))begin end
  f=$fopen(fname,"r");if(!f)$fatal;tick;reset=0;tick;
  n=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d %d",pc,pg,rd,wr,a,wd,rv,l,g,p,want,row);
  while(n==12)begin
   lines++;cpu_retire=1;cpu_pc=pc;selected_page=pg;cpu_read_intent=rd;cpu_mem_write=wr;cpu_addr=a;cpu_wdata=wd;cpu_rdata=rv;
   modal_live=l;gate_owned=g;present_proven=p;tick;cpu_retire=0;cpu_read_intent=0;cpu_mem_write=0;#0.1;
   if(pc==ENTRY&&release_allowed)begin
    ck(page_verified&&active,"exact entry admitted both scopes");supervisor_begin=1;tick;supervisor_begin=0;#0.1;
    ck(stage_release_accepted&&rearm_busy,"supervisor joint release");tick;capture_verified=0;released++;#0.1;
    ck(page_verified&&active&&!stage_release_accepted,"provenance retained after actual stage release fixture");
    // Independent stage scrub/drain is a fixture in this functional trace.
    adp_h_drained=1;adp_c_drained=1;
   end
   if(cleaned)native_clean=1;
   ck(!notice_ack&&!rearm,"no early trusted ACK/rearm");
   if(want>0)begin
    ck(released==1&&pending&&serial==expected_serial&&ticket==expected_ticket&&owner==expected_owner&&profile==expected_profile&&mode==expected_mode&&bank==expected_bank&&save==expected_save,"exact decision context");
    ck(canceled==(want==2)&&index==row,"exact selected row");decisions++;
   end else if(decisions==0)ck(!pending,"no early decision");
   tick;
   n=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d %d",pc,pg,rd,wr,a,wd,rv,l,g,p,want,row);
  end
  ck((n==-1||$feof(f))&&decisions==expect_decisions,"complete trace");
  if(decisions!=0&&!expect_revoked)begin
   ck(pending&&cleaned&&!gate_owned&&!capture_verified,"result held after real scrub and gate release");
   $display("PROPOSAL %0d %0d %0d %0d %0d %0d %0d %0d %0d",serial,ticket,owner,index,profile,mode,bank,save,canceled);
   result_ack=1;ack_serial=expected_serial;ack_ticket=expected_ticket;#0.1;ck(choice_ack_allowed&&!notice_ack&&!rearm,"only exact clean result ACK");tick;result_ack=0;#0.1;
   ck(!pending&&!page_verified&&!fault&&notice_ack&&notice_ack_serial==expected_serial,"modal result consumed, exact notice ACK next");
   tick;notice_pending=0;#0.1;ck(rearm&&!notice_ack,"actual cleared notice authorizes rearm");
   tick;ck(!rearm&&!rearm_busy&&!rearm_fault,"one clean supervisor rearm");
  end else begin
   ck(!pending,"no result from refused case");
   if(expect_refused==1)ck(!fault&&!page_verified,"denial safely scrubbed");
   if(expect_revoked||expect_refused==2)ck(fault&&!page_verified&&rearm_fault&&!rearm&&!notice_ack,"revoked/refused capture fenced");
   if(expect_refused==1)ck(!rearm&&!notice_ack,"parser refusal not yet clean rearm");
  end
  $display("PASS actual modal supervisor trace %0d events, %0d checks, %0d decisions",lines,checks,decisions);$finish;
 end
endmodule
