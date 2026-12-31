`timescale 1ns/1ps
// Actual synchronous CPU, overlay instruction selection fixture, real
// CPU bank bridge/window and delayed read-only state bank backend.
// Local RAM/state at entry is exported from actual linked instruction
// model launch/key execution; boot trampoline and HPS ACK are fixtures.
module tb_native_document_wire_live_cosim;
 logic clk=0,rst=1;
 logic [2:0] sel;
 wire [14:0] pc;
 wire [15:0] addr,dout,bank_data;
 wire we,retire,ri,wi,valid,hold,owned,fault;logic run_cpu=0;
 wire [15:0] file_data,echo_data;wire file_select=addr>=26304&&addr<=26309;wire echo_select=addr>=26320&&addr<=26327;
 logic [15:0] rom[0:90111],ram[0:16383],state[0:8191];
 logic [15:0] insn;
 always_ff @(posedge clk)insn<=rom[pc+(pc>=24576?8192*int'(sel):0)];
 wire [15:0] local_data=addr<16384?ram[addr]:addr==25760?{13'd0,sel}:addr==25712?16'd1:addr==25713?16'd4:addr==25716?16'd0:addr==25722?16'(timer_pc):file_select?file_data:echo_select?echo_data:16'hxxxx;
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(hold||!run_cpu),.instruction(insn),.mem_in(owned?bank_data:local_data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.mem_write_intent(wi),.instruction_valid(valid),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 wire qv,qr,qw,sv,sr,se;wire [15:0] qa,qd,sd;
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(1'b0),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(dout),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 wire mv,mr,mw,rv,rr,re;wire [25:0] ma;wire [15:0] md,rd;
 logic pending=0;logic [25:0] pa;logic response=0;logic [15:0] data;int delay_count=0;
 assign mr=!pending&&!response;assign rv=response;assign rd=data;assign re=0;
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
 // The actual guest frontend and transport, grant echo, and independent
 // retired metadata monitor are all RTL, not a model MMIO callback.
 logic [63:0] boot=0,lease=0;
 logic [15:0] owner=8;logic [31:0] epoch=1;logic revoke=0;
 logic arm=0,install=0,host_cmd_valid=0,host_io_valid=0,host_io_write=0;
 logic [2:0] host_cmd=0;logic [15:0] host_wdata=0;logic [31:0] host_id=0;
 wire armed,fenced,req_valid,arm_ready,echo_ready,echo_active,host_cmd_ready,host_io_ready,host_rvalid,host_rejected;
 wire [2:0] mailbox_state;wire [15:0] host_rdata,req_owner;
 wire [31:0] req_id;wire [63:0] req_boot,req_lease;wire [8:0] cpu_words,host_words;
 wire echo_scope,service_active;wire [2:0] scope;
 wire [31:0] native_version,delivered_request_id,witness_request_id;
 wire [15:0] native_owner,active_mode,active_bank,snapshot_owner,snapshot_mode,snapshot_bank,snapshot_length;
 wire marker,frozen,exclusive,scrubbed;
 atlas_file_guest_mmio fileport(.clk(clk),.rst(rst),.cpu_rst(1'b0),.hack_plus(1'b1),
 .service_active(service_active),.irq_context(1'b0),.cpu_select(file_select),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_wdata(dout),.cpu_rdata(file_data),
 .trusted_live(1'b1),.trusted_arm_valid(arm),.trusted_recovered(1'b1),.trusted_boot(boot),.trusted_lease(lease),.trusted_owner(owner),.trusted_revoke(revoke),.trusted_arm_ready(arm_ready),
 .armed(armed),.state_code(mailbox_state),.fenced(fenced),.req_valid(req_valid),.req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),.cpu_words(cpu_words),
 .host_cmd_valid(host_cmd_valid),.host_cmd(host_cmd),.host_boot(boot),.host_lease(lease),.host_id(host_id),.host_cmd_ready(host_cmd_ready),
 .host_io_valid(host_io_valid),.host_io_write(host_io_write),.host_wdata(host_wdata),.host_io_ready(host_io_ready),.host_rvalid(host_rvalid),.host_rdata(host_rdata),.host_rejected(host_rejected),.host_words(host_words));
 atlas_file_grant_echo echo(.clk(clk),.rst(rst),.cpu_rst(1'b0),.live(1'b1),.armed(armed),.fenced(fenced),.install(install),
 .transport_boot(req_boot),.transport_lease(req_lease),.transport_owner(req_owner),.offer_boot(boot),.offer_lease(lease),.offer_owner(owner),.offer_epoch(epoch),
 .hack_plus(1'b1),.native_scope(echo_scope),.irq_context(1'b0),.cpu_select(echo_select),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_rdata(echo_data),.install_ready(echo_ready),.active(echo_active));
 atlas_native_doc_wire_scope witness(.clk(clk),.reset(rst),.cpu_rst(1'b0),.rom_trusted(1'b1),.hack_plus(1'b1),.code_protected(1'b1),
 .owner_live(1'b1),.grant_active(echo_active),.irq_context(1'b0),.expected_owner(owner),
 .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.bank_owned(owned),.cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),.cpu_pc(pc),.selected_page(sel),
 .mailbox_armed(armed),.mailbox_fenced(fenced),.mailbox_submit_accepted(fileport.allowed_cmd&&dout==2&&mailbox_state==1&&cpu_words==282),
 .mailbox_ack_accepted(fileport.allowed_cmd&&dout==3&&mailbox_state==5&&cpu_words==62),
 .mailbox_state(mailbox_state),.mailbox_words(cpu_words),.mailbox_request_id(req_id),
 .echo_scope(echo_scope),.service_active(service_active),.scope(scope),.native_version(native_version),.delivered_request_id(delivered_request_id),.witness_request_id(witness_request_id),
 .native_owner(native_owner),.active_mode(active_mode),.active_bank(active_bank),.snapshot_owner(snapshot_owner),.snapshot_mode(snapshot_mode),.snapshot_bank(snapshot_bank),.snapshot_length(snapshot_length),
 .marker(marker),.frozen(frozen),.exclusive(exclusive),.scrubbed(scrubbed));
 // The HPS clock runs independently whenever simulation time advances.
 // Its direct-port AFSB status association is observed separately by the
 // host fixture, while ADW1 itself uses the actual dual-clock path.
 logic h_clk=0;always #7 h_clk=~h_clk;
 logic h_access=1,h_live=0;logic [63:0] h_boot=0,h_lease=0;
 logic [15:0] h_owner=0;logic [31:0] h_id=0;
 logic [4:0] avs_address=0;logic avs_read=0,avs_write=0;
 logic [31:0] avs_writedata=0;wire [31:0] avs_readdata;wire avs_waitrequest,h_drained,c_drained;
 atlas_native_doc_witness_window witness_window(
  .h_clk(h_clk),.c_clk(clk),.reset(rst),.h_access(h_access),.h_grant_live(h_live),
  .h_boot(h_boot),.h_lease(h_lease),.h_owner(h_owner),.h_request_id(h_id),
  .avs_address(avs_address),.avs_read(avs_read),.avs_write(avs_write),.avs_byteenable(4'hf),.avs_writedata(avs_writedata),
  .avs_readdata(avs_readdata),.avs_waitrequest(avs_waitrequest),.h_drained(h_drained),.c_drained(c_drained),
  .c_grant_live(echo_active),.c_mailbox_armed(armed),.c_mailbox_fenced(fenced),.c_boot(req_boot),.c_lease(req_lease),.c_owner(req_owner),
  .c_native_owner(native_owner),.c_request_id(req_id),.c_witness_request_id(witness_request_id),.c_version(native_version),.c_delivered_id(delivered_request_id),
  .c_state(mailbox_state),.c_scope(scope),.c_mode(active_mode),.c_bank(active_bank),.c_snapshot_owner(snapshot_owner),
  .c_snapshot_mode(snapshot_mode),.c_snapshot_bank(snapshot_bank),.c_length(snapshot_length),.c_marker(marker),.c_frozen(frozen),.c_exclusive(exclusive),.c_scrubbed(scrubbed));
 reg [1023:0] romfile,fixture;int f,i=0,j,initial_sel,fixture_bank,fixture_mode,expected_len,timer_pc,entry_pc,done_pc,stop_pc,drain_pc,steps,total=0,retired=0,external_reads=0,word_checks=0;
 logic [15:0] w;
 reg [63:0] op,a,b,c,d;integer rc,event_code=0;
 logic [31:0] adw_readback=0;
 task tick;begin #1;clk=1;#1;clk=0;#1;total++;end endtask
 task demand(input bit ok,input string text);begin if(ok!==1'b1)$fatal(1,"%s pc %d page %d role %d mailbox %d id %d",text,pc,sel,scope,mailbox_state,req_id);end endtask
 task host_command(input integer v);begin host_cmd=v;host_cmd_valid=1;#0.1;demand(host_cmd_ready,"actual host command acceptance");tick;host_cmd_valid=0;demand(!host_rejected,"host command rejected");end endtask
 task advance_native;bit was_paused;begin
  // If the previous host observation held the CPU at the drain PC,
  // resume retirement instead of returning the same one-cycle event.
  was_paused=!run_cpu&&pc==drain_pc;run_cpu=1;event_code=0;tick;steps=0;
  if(was_paused)begin while(pc==drain_pc&&steps<30)begin tick;steps++;end demand(pc!=drain_pc,"resume after actual paused drain PC");end
  steps=0;
  while(event_code==0&&steps<4000000&&!fault)begin
   if(req_valid)begin tick;event_code=1;end
   else if(pc==drain_pc&&scope==4)begin run_cpu=0;event_code=2;end
   else if(pc==done_pc)begin
    demand(dut.reg_d==1&&ram[3526]==0&&sel==initial_sel&&mailbox_state==0,"native success/real mailbox ACK");
    steps=0;while(scope!=3&&steps<30)begin tick;steps++;end
    demand(scope==3&&delivered_request_id==req_id&&req_id==3&&scrubbed&&!exclusive,"actual retired success delivery");
    run_cpu=0;event_code=3;
   end else if(pc==stop_pc)begin
    demand(mailbox_state==6&&!armed&&scope==0&&ram[3526]==10,"actual fault fences and never returns");
    run_cpu=0;event_code=4;
   end else begin tick;steps++;end
  end
  demand(event_code!=0&&!fault,"bounded native advancement");
  if(event_code==3||event_code==4)begin
   for(j=5500;j<6012;j++)begin demand(ram[j]===0,"actual source scrub");word_checks++;end
   for(j=3773;j<3807;j++)begin demand(ram[j]===0,"native wire scratch scrub");word_checks++;end
   for(j=4096;j<4378;j++)begin demand(ram[j]===0,"native request scrub");word_checks++;end
   for(j=4380;j<4442;j++)begin demand(ram[j]===0,"native reply scrub");word_checks++;end
   for(j=4500;j<4520;j++)begin demand(ram[j]===0,"native transport scratch scrub");word_checks++;end
  end
 end endtask
 task adw_access(input bit write_access,input integer offset,input logic [31:0] value);
  bit finished;begin finished=0;
   // CPU advances during every ordered HPS access, even if the native
   // retirement had been halted at the explicit test boundary.
   fork
    begin
     @(negedge h_clk);#0.1;avs_address=offset;avs_read=!write_access;avs_write=write_access;avs_writedata=value;#0.1;
     demand(!avs_waitrequest,"ADW1 bounded relative bus");adw_readback=avs_readdata;
     @(posedge h_clk);#0.1;avs_read=0;avs_write=0;finished=1;
    end
    begin while(!finished)tick;end
   join
  end
 endtask
 always @(posedge clk)begin
   if(rst)begin pending<=0;response<=0;end
   else begin
     if(mv&&mr)begin
       if(mw||ma[25:12]!=208+fixture_bank||!window.write_protect||ma[11:0]>=1088)$fatal(1,"native lease bank access %h",ma);
       pa<=ma;pending<=1;delay_count<=3;external_reads++;
     end
     if(pending)begin
       if(delay_count>0)delay_count<=delay_count-1;
       else begin data<=state[(pa[25:12]-208)*4096+pa[11:0]];pending<=0;response<=1;end
     end
     if(response&&rr)response<=0;
     if(retire)retired++;
     if(we&&!owned)begin
       if(addr==25760)begin if(dout>7)$fatal(1,"selector range");sel<=dout[2:0];end
       else if(file_select)begin
         // On a host-side revoke the native failure epilogue may still
         // attempt its fixed CANCEL. The actual frontend MUST deny it
         // when no grant remains; no other out-of-scope access is legal.
         if(!service_active)demand(fenced&&!armed&&addr==26304&&dout==4&&!fileport.allowed_cmd&&!fileport.put_word&&!fileport.fetch_word,"out-of-scope CPU command must be denied cleanup only");
       end
       else begin
         demand(addr==2805||addr==2806||(addr>=3523&&addr<=3526)||(addr>=3732&&addr<=3806)||
          (addr>=4096&&addr<4378)||(addr>=4380&&addr<4442)||(addr>=4500&&addr<4520)||
          (addr>=5500&&addr<=6011)||addr==9998,"unexpected native private RAM write");
         ram[addr]<=dout;
       end
     end
   end
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("done=%d",done_pc)||!$value$plusargs("stop=%d",stop_pc)||!$value$plusargs("drain=%d",drain_pc)||!$value$plusargs("timer=%d",timer_pc))$fatal;
  $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f)$fatal;
  if($fscanf(f,"%d %d %d %d",initial_sel,fixture_bank,fixture_mode,expected_len)!=4)$fatal;
  for(j=0;j<16384;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;ram[j]=w;end
  for(j=0;j<8192;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;state[j]=w;end
  $fclose(f);
  // Only test bootstrap; no change to the actual linked native gate.
  rom[0]=16'd17767;rom[1]=16'hec10;rom[2]=16'd25648;rom[3]=16'he308;
  rom[4]=16'(fixture_mode);rom[5]=16'hec10;rom[6]=16'd2805;rom[7]=16'he308;
  rom[8]=16'(fixture_bank);rom[9]=16'hec10;rom[10]=16'd2806;rom[11]=16'he308;
  rom[12]=16'(entry_pc);rom[13]=16'hea87;
  run_cpu=0;sel=initial_sel;rst=1;repeat(12)tick;rst=0;repeat(12)tick;
  rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  while(rc==5)begin
   event_code=0;adw_readback=0;
   case(op)
    0:begin boot=a;lease=b;owner=c[15:0];#0.1;demand(arm_ready,"fresh transport arm");arm=1;tick;arm=0;end
    4:begin demand(a==boot&&b==lease&&c==req_id,"exact actual host tag");host_id=c;tick;end
    5:host_command(a);
    6:begin host_io_write=0;host_io_valid=1;#0.1;demand(host_io_ready,"actual host read ready");tick;host_io_valid=0;end
    7:begin host_io_write=1;host_io_valid=1;host_wdata=a;#0.1;demand(host_io_ready,"actual host write ready");tick;host_io_valid=0;end
    8:begin revoke=1;tick;revoke=0;end
    10:begin tick; // actual independently observed mailbox status
     @(negedge h_clk);h_boot=req_boot;h_lease=req_lease;h_owner=req_owner;h_id=req_id;h_live=armed&&!fenced;
    end
    14:advance_native;
    15:begin epoch=a;#0.1;demand(echo_ready,"trusted echo install");install=1;tick;install=0;demand(echo_active,"actual grant echo");end
    16:adw_access(0,a,0);
    17:adw_access(1,a,b);
    18:begin h_access=a[0];tick;end
    default:$fatal(1,"bad fixture operation");
   endcase
   $display("R %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",
     mailbox_state,armed,fenced,req_valid,req_id,req_boot,req_lease,req_owner,1'b0,host_rejected,1'b0,16'd0,host_rvalid,host_rdata,cpu_words,host_words,arm_ready,
     adw_readback,scope,event_code,pc,total,word_checks);
   $fflush();
   rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  end
  $finish;
 end
endmodule
