`timescale 1ns/1ps
// Actual synchronous CPU, actual checked overlay instruction store, real
// CPU bank bridge/window and delayed read-only state bank backend.
// Local RAM/state at entry is exported from actual linked instruction
// model launch/key execution; cold PC seed and HPS grant are fixtures.
module tb_native_office_open_link_live_cosim #(
 parameter integer P_ENTRY=-1,P_DONE=-1,P_STOP=-1,P_GATE_STOP=-1,P_TX_START=-1,P_TX_END=-1,
 P_FAIL=-1,P_ECHO_START=-1,P_ECHO_END=-1,P_SCRUB_START=-1,P_SCRUB_READ=-1,P_SCRUB_END=-1,
 parameter integer P_INNER_ENTRY=-1,P_INNER_DONE=-1,P_STAGE_READY=-1,P_STAGE_WRITE=-1,P_CRC_OK=-1,P_COUNT_ADDR=-1,P_STAGE_END=5649,
 parameter logic [97:0] P_SCRATCH_MASK=0
);
 logic clk=0,rst=1;

 wire [14:0] pc;
 wire [15:0] addr,dout,bank_data;
 wire we,retire,ri,wi,valid,hold,owned,fault;logic run_cpu=0;
 wire [15:0] file_data,echo_data;wire file_select=addr>=26304&&addr<=26309;wire echo_select=addr>=26320&&addr<=26327;
 logic [15:0] rom[0:90111],ram[0:16383],original_ram[0:16383],state[0:16383],initial_state[0:16383],expected_state[0:16383],expected_second[0:16383];
 wire [15:0] insn,selector_data,verified_data;
 wire [2:0] sel;wire image_ready,store_blocked,load_active,verify_pending,store_fault,selector_fault,irq_fault;
 wire [16:0] written_words,verified_words;wire [3:0] published_pages;
 logic store_hold=1,init_selector=0,init_bank=0;logic [15:0] initial_selector,initial_bank;
 logic [4:0] load_cmd=0;logic [16:0] load_addr=0;logic [15:0] load_data=0;
 wire irq_context,irq_accept,irq_return,irq_forward;
 logic enable_irq=0;int irq_count=0,irq_returns=0,request_base=0;
 wire irq_request=enable_irq&&run_cpu&&!irq_context&&retired[15:0]==16'hffff;
 wire [15:0] local_data=addr<16384?ram[addr]:addr==25760?selector_data:
  addr==25712?16'd1:addr==25713?16'd4:addr==25716?{15'd0,irq_context}:addr==25722?16'(timer_pc):addr==25098?16'd0:file_select?file_data:echo_select?echo_data:16'hxxxx;
 atlas_instruction_overlay #(.MAX_PAGES(8)) iram(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),.host_hold(store_hold),
 .load_cmd(load_cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(store_blocked),
 .load_active(load_active),.verify_pending(verify_pending),.loader_fault(store_fault),.written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_data),.published_pages(published_pages),
 .pc(pc),.instruction(insn),.selector_write(init_selector||(retire&&we&&!owned&&addr==25760)),.selector_wdata(init_selector?initial_selector:dout),.selector_rdata(selector_data),.selected_page(sel),.selector_fault(selector_fault),
 .irq_context_valid(irq_context),.irq_request(irq_request),.irq_vector(15'(timer_pc)),.irq_forward(irq_forward),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) dut(.clk(clk),.rst(rst),.hold(hold||!run_cpu||store_blocked),.instruction(insn),.mem_in(owned?bank_data:local_data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.mem_write_intent(wi),.instruction_valid(valid),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(15'(timer_pc)),.irq_return_request(irq_context&&we&&addr==25717&&dout==1),.irq_context_valid(irq_context),.irq_accept(irq_accept),.irq_return_commit(irq_return));
 wire qv,qr,qw,sv,sr,se;wire [15:0] qa,qd,sd;
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(1'b0),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(dout),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 wire mv,mr,mw,rv,rr,re;wire [25:0] ma;wire [15:0] md,rd;
 logic pending=0;logic [25:0] pa;logic response=0;logic [15:0] data;int delay_count=0;
 assign mr=!pending&&!response;assign rv=response;assign rd=data;assign re=0;
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(init_bank||qv),.cpu_req_ready(qr),.cpu_req_addr(init_bank?16'h6430:qa),.cpu_req_write(init_bank||qw),.cpu_req_wdata(init_bank?initial_bank:qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(init_bank||sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
 // The actual guest frontend and transport, grant echo, and independent
 // retired metadata monitor are all RTL, not a model MMIO callback.
 logic [63:0] BOOT=0,LEASE=0;logic [15:0] OWNER=0;logic [31:0] EPOCH=0;logic revoke=0;
 logic arm=0,install=0,host_cmd_valid=0,host_io_valid=0,host_io_write=0;
 logic [2:0] host_cmd=0;logic [15:0] host_wdata=0;logic [31:0] host_id=0;
 wire armed,fenced,req_valid,arm_ready,echo_ready,echo_active,host_cmd_ready,host_io_ready,host_rvalid,host_rejected;
 wire [2:0] mailbox_state;wire [15:0] host_rdata,req_owner;
 wire [31:0] req_id;wire [63:0] req_boot,req_lease;wire [8:0] cpu_words,host_words;
 wire echo_scope,service_active;
 wire [2:0] scope;wire [31:0] witness_id,delivered_id,version;
 wire [15:0] witness_session,witness_freeze,witness_offset,witness_count,witness_total;
 wire [7:0] witness_profile,witness_flags;
 wire witness_receiving,witness_verified,witness_exclusive,witness_scrubbed,old_bank,current_bank;wire [7:0] witness_mode;wire [31:0] candidate_crc;
 assign witness_flags={5'd0,old_bank,witness_mode[1:0]};
 logic [7:0] trusted_profile;
 atlas_native_office_open_scope #(.ENTRY_PC(P_INNER_ENTRY),.DONE_PC(P_INNER_DONE),.STOP_PC(P_STOP),.TX_START(P_TX_START),.TX_END(P_TX_END),
   .FAIL_PC(P_FAIL),.ECHO_START(P_ECHO_START),.ECHO_END(P_ECHO_END),.STAGE_READY(P_STAGE_READY),.STAGE_WRITE(P_STAGE_WRITE),
   .CRC_OK(P_CRC_OK),.SCRUB_WORD(P_SCRUB_READ),.SCRUB_DONE(P_SCRUB_END),.OVERLAY_PAGE(2),.OUTER_ENTRY_PC(P_ENTRY),.OUTER_DONE_PC(P_DONE),.OUTER_STOP_PC(P_GATE_STOP),.COUNT_ADDR(P_COUNT_ADDR)) witness(
   .clk(clk),.reset(rst),.cpu_rst(1'b0),.rom_trusted(image_ready&&published_pages==8&&!store_fault&&!selector_fault),.hack_plus(1'b1),.code_protected(1'b1),.owner_live(ram[3610]==OWNER&&ram[3611]==OWNER),.grant_active(echo_active),.irq_context(irq_context),
   .expected_owner(OWNER),.expected_profile(trusted_profile),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.bank_owned(owned),
   .cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),.cpu_pc(pc),.rom_page(sel),.bank_accept(mv&&mr),.bank_write(mw),.bank_addr(ma),
   .mailbox_armed(armed),.mailbox_fenced(fenced),.witness_drained(c_drained),.mailbox_submit_accepted(fileport.allowed_cmd&&dout==2&&mailbox_state==1&&cpu_words==282),
   .mailbox_ack_accepted(fileport.allowed_cmd&&dout==3&&mailbox_state==5&&cpu_words==62),
   .mailbox_state(mailbox_state),.mailbox_words(cpu_words),.mailbox_request_id(req_id),
   .echo_scope(echo_scope),.service_active(service_active),.scope(scope),.witness_request_id(witness_id),.delivered_request_id(delivered_id),.native_version(version),.candidate_crc(candidate_crc),
   .native_session(witness_session),.freeze_epoch(witness_freeze),.profile(witness_profile),.mode(witness_mode),.old_bank(old_bank),.current_bank(current_bank),
   .offset(witness_offset),.count(witness_count),.total(witness_total),.receiving(witness_receiving),.crc_verified(witness_verified),.exclusive(witness_exclusive),.scrubbed(witness_scrubbed));
 atlas_file_guest_mmio fileport(.clk(clk),.rst(rst),.cpu_rst(1'b0),.hack_plus(1'b1),
 .service_active(service_active),.irq_context(irq_context),.cpu_select(file_select),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_wdata(dout),.cpu_rdata(file_data),
 .trusted_live(1'b1),.trusted_arm_valid(arm),.trusted_recovered(1'b1),.trusted_boot(BOOT),.trusted_lease(LEASE),.trusted_owner(OWNER),.trusted_revoke(revoke),.trusted_arm_ready(arm_ready),
 .armed(armed),.state_code(mailbox_state),.fenced(fenced),.req_valid(req_valid),.req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),.cpu_words(cpu_words),
 .host_cmd_valid(host_cmd_valid),.host_cmd(host_cmd),.host_boot(BOOT),.host_lease(LEASE),.host_id(host_id),.host_cmd_ready(host_cmd_ready),
 .host_io_valid(host_io_valid),.host_io_write(host_io_write),.host_wdata(host_wdata),.host_io_ready(host_io_ready),.host_rvalid(host_rvalid),.host_rdata(host_rdata),.host_rejected(host_rejected),.host_words(host_words));
 atlas_file_grant_echo echo(.clk(clk),.rst(rst),.cpu_rst(1'b0),.live(1'b1),.armed(armed),.fenced(fenced),.install(install),
 .transport_boot(req_boot),.transport_lease(req_lease),.transport_owner(req_owner),.offer_boot(BOOT),.offer_lease(LEASE),.offer_owner(OWNER),.offer_epoch(EPOCH),
 .hack_plus(1'b1),.native_scope(echo_scope),.irq_context(irq_context),.cpu_select(echo_select),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_rdata(echo_data),.install_ready(echo_ready),.active(echo_active));
 // HPS-side observation is a separate clock domain. Relative word
 // window only; tags come from the independently observed mailbox.
 logic h_clk=0;always #7 h_clk=~h_clk;
 logic h_access=1,h_live=0;logic [63:0] h_boot=0,h_lease=0;
 logic [15:0] h_owner=0;logic [31:0] h_id=0,h_epoch=0;
 logic [4:0] avs_address=0;logic avs_read=0,avs_write=0;
 logic [31:0] avs_writedata=0,aow_readback=0;wire [31:0] avs_readdata;wire avs_waitrequest,h_drained,c_drained,h_fresh,c_fresh;
 atlas_native_office_open_witness_window aow_window(
  .h_clk(h_clk),.c_clk(clk),.reset(rst),.h_access(h_access),.h_grant_live(h_live),
  .h_boot(h_boot),.h_lease(h_lease),.h_owner(h_owner),.h_request_id(h_id),.h_epoch(h_epoch),
  .avs_address(avs_address),.avs_read(avs_read),.avs_write(avs_write),.avs_byteenable(4'hf),.avs_writedata(avs_writedata),
  .avs_readdata(avs_readdata),.avs_waitrequest(avs_waitrequest),.h_drained(h_drained),.c_drained(c_drained),.h_nonce_fresh(h_fresh),.c_nonce_fresh(c_fresh),
  .c_grant_live(echo_active),.c_mailbox_armed(armed),.c_mailbox_fenced(fenced),.c_boot(req_boot),.c_lease(req_lease),.c_owner(req_owner),
  .c_request_id(req_id),.c_witness_request_id(witness_id),.c_version(version),.c_delivered_id(delivered_id),.c_epoch(EPOCH),
  .c_state(mailbox_state),.c_scope(scope),.c_profile(witness_profile),.c_flags({4'd0,current_bank,old_bank,witness_mode[1:0]}),
  .c_session(witness_session),.c_freeze(witness_freeze),.c_total(witness_total),.c_offset(witness_offset),.c_count(witness_count),
  .c_receiving(witness_receiving),.c_verified(witness_verified),.c_exclusive(witness_exclusive),.c_scrubbed(witness_scrubbed),.c_candidate_crc(candidate_crc));
 task aow_access(input bit write_access,input integer offset,input logic [31:0] value);
  bit finished;begin finished=0;
   fork
    begin
     @(negedge h_clk);#0.1;avs_address=offset;avs_read=!write_access;avs_write=write_access;avs_writedata=value;#0.1;
     demand(!avs_waitrequest,"AOW3 bounded relative bus");aow_readback=avs_readdata;
     @(posedge h_clk);#0.1;avs_read=0;avs_write=0;finished=1;
    end
    begin while(!finished)tick;end
   join
  end
 endtask
 reg [1023:0] romfile,fixture;int f,j,i=0,fixture_bank,expected_len,entry_pc,done_pc,stop_pc,scrub_begin,timer_pc,steps,total=0,retired=0,external_reads=0,word_checks=0,frames=0;
 logic [15:0] w;reg [63:0] op,a,b,c,d;integer rc,event_code=0;
 logic drain_reported=0,injected_scrub=0;
 task tick;begin #1;clk=1;#1;clk=0;#1;total++;end endtask
 task demand(input bit ok,input string text);begin if(ok!==1'b1)$fatal(1,"%s pc %d page %d scope %d mailbox %d id %d",text,pc,sel,scope,mailbox_state,req_id);end endtask
 function automatic bit is_scratch(input integer a);begin is_scratch=a>=3732&&a<3830&&P_SCRATCH_MASK[a-3732];end endfunction
 function automatic bit mutable_ram(input integer a);begin mutable_ram=is_scratch(a)||(a>=3764&&a<=3766)||(a>=3523&&a<=3526)||a==9998||a==21||a==22||a==155||(a>=2800&&a<2917)||(a>=256&&a<256+expected_len)||(a>=4096&&a<4378)||(a>=4380&&a<4442)||(a>=4500&&a<4520)||(a>=5500&&a<5649);end endfunction
 task command(input integer v);begin host_cmd=v;host_cmd_valid=1;#0.1;demand(host_cmd_ready,"actual host command acceptance");tick;host_cmd_valid=0;demand(!host_rejected,"host command rejected");end endtask
 task advance;begin
   run_cpu=1;event_code=0;steps=0;tick;
   while(event_code==0&&steps<4000000&&!fault)begin
     if($test$plusargs("post-commit-scrub")&&sel==2&&pc==scrub_begin&&!injected_scrub)begin
       injected_scrub=1;ram[5500]=1;
     end
     if(req_valid)begin tick;run_cpu=0;event_code=1;frames++;end
     else if(scope==4&&!drain_reported)begin drain_reported=1;run_cpu=0;event_code=2;end
     else if(pc==done_pc)begin
       steps=0;while(scope!=3&&steps<30)begin tick;steps++;end
       demand(ram[2806]==1-fixture_bank&&ram[155]==13&&scope==3&&delivered_id==req_id&&req_id==frames+request_base&&dut.reg_d==1&&mailbox_state==0&&sel==initial_selector&&selector_data==initial_selector&&ram[3526]==0&&ram[3525]==0,"actual delivered success");
       demand({1'b0,window.write_protect,window.bank_index}==initial_bank,"data bank restored");
       demand(!enable_irq||(irq_count>0&&irq_count==irq_returns),"actual precise timer interrupt returns");
       run_cpu=0;event_code=3;
     end else if(sel==2&&pc==stop_pc)begin
       demand(scope==0&&(ram[3809]==2||ram[3809]==4),"actual failstop");
       if($test$plusargs("post-commit-scrub"))demand(injected_scrub&&ram[3809]==4&&ram[2806]==1-fixture_bank,"actual postcommit uncertain publication");run_cpu=0;event_code=4;
     end else begin tick;steps++;end
   end
   demand(event_code!=0&&!fault,"bounded native advance");
   if(event_code==3||event_code==4)begin
     for(j=0;j<4096;j++)begin demand(state[fixture_bank*4096+j]===initial_state[fixture_bank*4096+j],"old state unchanged");demand(state[(2+fixture_bank)*4096+j]===initial_state[(2+fixture_bank)*4096+j],"old frame unchanged");word_checks+=2;end
     for(j=5500;j<P_STAGE_END;j++)begin demand(ram[j]===0,"source scrub");word_checks++;end
     for(j=4096;j<4378;j++)begin demand(ram[j]===0,"request scrub");word_checks++;end
     for(j=4380;j<4442;j++)begin demand(ram[j]===0,"reply scrub");word_checks++;end
     if(event_code==3)begin
      for(j=3732;j<3830;j++)if(is_scratch(j))begin demand(ram[j]===0,"mapped private scrub");word_checks++;end
      for(j=0;j<16384;j++)if(!mutable_ram(j))begin demand(ram[j]===original_ram[j],"non-stage RAM preserved");word_checks++;end
      demand(ram[3764]==original_ram[3764]+1&&ram[3765]==0&&ram[3766]==OWNER,"native owner version highwater");
      for(j=0;j<16384;j++)begin demand(state[j]===expected_state[j],"exact old/new bank contents");word_checks++;end
     end
   end
 end endtask
 always @(posedge clk)begin
   if(rst)begin pending<=0;response<=0;end
   else begin
     if(mv&&mr)begin
       if(ram[3808]!=3||ma[25:12]<208||ma[25:12]>211||ma[25:12]==208+fixture_bank||ma[25:12]==210+fixture_bank)$fatal(1,"native import touched old or unowned bank %h",ma);
       if(mw&&window.write_protect)$fatal(1,"protected bank write");
       if(mw)state[(ma[25:12]-208)*4096+ma[11:0]]<=md;
       pa<=ma;pending<=1;delay_count<=3;external_reads++;
     end
     if(pending)begin
       if(delay_count>0)delay_count<=delay_count-1;
       else begin data<=state[(pa[25:12]-208)*4096+pa[11:0]];pending<=0;response<=1;end
     end
     if(response&&rr)response<=0;
     if(retire)retired<=retired+1;
     if(irq_accept)irq_count<=irq_count+1;
     if(irq_return)irq_returns<=irq_returns+1;
     if($test$plusargs("normal")&&retire&&((sel==2&&pc==P_FAIL)||pc==P_GATE_STOP))$fatal(1,"unexpected native failure pc=%0d A=%h D=%h started=%b bad=%b gate=%h event=%h owner=%h mode=%h bank=%h phase=%h marker=%h operation=%h scope=%h stage=%h",pc,dut.reg_a,dut.reg_d,witness.started,witness.bad,witness.gate_q,witness.event_q,witness.owner_q,witness.mode_q,witness.bank_q,witness.phase_q,witness.marker_q,witness.op_q,scope,witness.stage_words);
     if(we&&!owned)begin
       if(addr==25760)begin demand(!irq_context&&dout<8,"actual overlay selector write");end
       else if(irq_context&&(addr==16'h6423||addr==25715||addr==25717))begin demand((addr==25715&&dout==4)||(addr!=25715&&dout==1),"timer ISR MMIO only");end
       else if(file_select)begin
         if(!service_active)demand(!armed&&addr==26304&&dout==4&&!fileport.allowed_cmd,"denied cleanup only after withdrawal");
       end else begin
         demand(mutable_ram(addr)&&(!irq_context||addr==21||addr==22),"unexpected native private RAM write");
         ram[addr]<=dout;
       end
     end
   end
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("done=%d",done_pc)||!$value$plusargs("stop=%d",stop_pc)||!$value$plusargs("scrub_begin=%d",scrub_begin)||!$value$plusargs("timer=%d",timer_pc))$fatal;
  $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d %d %d %d %d",fixture_bank,expected_len,initial_selector,initial_bank,trusted_profile)!=5)$fatal;
  for(j=0;j<16384;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;ram[j]=w;original_ram[j]=w;end
  for(j=0;j<16384;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;state[j]=w;initial_state[j]=w;end
  for(j=0;j<16384;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;expected_state[j]=w;end
  if($test$plusargs("repeat"))for(j=0;j<16384;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;expected_second[j]=w;end
  $fclose(f);enable_irq=$test$plusargs("timer-irqs");run_cpu=0;rst=1;store_hold=1;repeat(4)tick;rst=0;repeat(2)tick;
  // Unchanged exact ROM, loaded and read back via the actual overlay RTL.
  load_cmd=1;tick;demand(load_active,"overlay begin");
  for(j=0;j<90112;j++)begin load_cmd=2;load_addr=j;load_data=rom[j];tick;end
  demand(written_words==90112&&!store_fault,"overlay written all words");
  for(j=0;j<90112;j++)begin load_cmd=4;load_addr=j;load_data=rom[j];tick;load_cmd=0;tick;demand(verified_data===rom[j],"overlay exact readback");end
  load_cmd=8;tick;load_cmd=0;demand(image_ready&&published_pages==8&&verified_words==90112&&!store_fault,"overlay committed exact image");
  store_hold=0;tick;init_selector=1;tick;init_selector=0;demand(sel==initial_selector&&!selector_fault,"fixture prior selector");
  // Held CPU fixture restores the prior data-bank setting via the real window.
  init_bank=1;tick;tick;init_bank=0;tick;demand({1'b0,window.write_protect,window.bank_index}==initial_bank,"fixture prior data bank");
  // Cold gate entry is a test-only architectural PC seed. No ROM word
  // has been changed and no simulated guest instruction enters the gate.
  force dut.reg_pc=entry_pc[14:0];tick;release dut.reg_pc;tick;demand(pc==entry_pc,"fixture cold entry");total=0;
  rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  while(rc==5)begin
    event_code=0;aow_readback=0;
    case(op)
      0:begin BOOT=a;LEASE=b;OWNER=c[15:0];#0.1;demand(arm_ready,"fresh arm");arm=1;tick;arm=0;end
      4:begin demand(a==BOOT&&b==LEASE&&c==req_id,"exact host tag");host_id=c;tick;end
      5:command(a);
      6:begin host_io_write=0;host_io_valid=1;#0.1;demand(host_io_ready,"host read");tick;host_io_valid=0;end
      7:begin host_io_write=1;host_io_valid=1;host_wdata=a;#0.1;demand(host_io_ready,"host write");tick;host_io_valid=0;end
      8:begin revoke=1;tick;revoke=0;end
      10:begin tick;@(negedge h_clk);h_boot=req_boot;h_lease=req_lease;h_owner=req_owner;h_id=req_id;h_live=armed&&!fenced;h_epoch=EPOCH;end
      14:advance;
      15:begin EPOCH=a;#0.1;demand(echo_ready,"fresh echo");install=1;tick;install=0;demand(echo_active,"installed echo");end
      16:aow_access(0,a,0);
      17:aow_access(1,a,b);
      18:begin h_access=a[0];tick;end
      19:begin tick;aow_readback={26'd0,!witness.started,(h_fresh&&c_fresh),(!echo_active&&!armed),c_drained,h_drained,1'b1};end
      20:begin
        demand($test$plusargs("repeat")&&!armed&&!fenced&&mailbox_state==0&&!echo_active&&h_drained&&c_drained&&!witness.started&&ram[3526]==0&&ram[3525]==0&&ram[155]==13,"completed grant drained before fixture reentry");
        // Explicit cold fixture: ordinary renderer completion is covered by
        // the linked GUI scheduler model, not this bank-only RTL backend.
        // Keep the actual published pair and persistent highwater.
        ram[155]=14;fixture_bank=ram[2806];request_base=req_id;frames=0;drain_reported=0;word_checks=0;run_cpu=0;
        for(j=0;j<16384;j++)begin original_ram[j]=ram[j];initial_state[j]=state[j];expected_state[j]=expected_second[j];end
        force dut.reg_pc=entry_pc[14:0];tick;release dut.reg_pc;tick;
        demand(pc==entry_pc,"same-ROM fresh cold entry");
      end
      default:$fatal(1,"fixture operation");
    endcase
    $display("R %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",
      mailbox_state,armed,fenced,req_valid,req_id,req_boot,req_lease,req_owner,1'b0,host_rejected,1'b0,16'd0,host_rvalid,host_rdata,cpu_words,host_words,arm_ready,
      scope,event_code,pc,total,word_checks,version,witness_session,witness_freeze,witness_profile,{4'd0,current_bank,old_bank,witness_mode[1:0]},witness_offset,witness_count,witness_total,
      witness_receiving,witness_verified,witness_exclusive,witness_scrubbed,witness_id,delivered_id,(op==16||op==17||op==19?aow_readback:candidate_crc),irq_count,irq_returns);
    $fflush();rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  end
  $finish;
 end
endmodule
