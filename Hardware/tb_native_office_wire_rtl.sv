`timescale 1ns/1ps
// Actual synchronous CPU, overlay instruction selection fixture, real
// CPU bank bridge/window and delayed read-only state bank backend.
// Local RAM/state at entry is exported from actual linked instruction
// model launch/key execution; boot trampoline and HPS ACK are fixtures.
module tb_native_office_wire_rtl #(
 parameter integer P_ENTRY=-1,P_DONE=-1,P_STOP=-1,P_TX_START=-1,P_TX_END=-1,
 P_FAIL=-1,P_ECHO_START=-1,P_ECHO_END=-1,P_SCRUB_START=-1,P_SCRUB_READ=-1,P_SCRUB_END=-1,
 parameter integer P_CHUNK_START=6012,P_STAGE_END=6268
);
 logic clk=0,rst=1;

 wire [14:0] pc;
 wire [15:0] addr,dout,bank_data;
 wire we,retire,ri,wi,valid,hold,owned,fault;logic run_cpu=0;
 wire [15:0] file_data,echo_data;wire file_select=addr>=26304&&addr<=26309;wire echo_select=addr>=26320&&addr<=26327;
 logic [15:0] rom[0:32767],ram[0:16383],state[0:8191];
 logic [15:0] insn;
 always_ff @(posedge clk)insn<=rom[pc];
 wire [15:0] local_data=addr<16384?ram[addr]:file_select?file_data:echo_select?echo_data:16'hxxxx;
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(hold||!run_cpu),.instruction(insn),.mem_in(owned?bank_data:local_data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.mem_write_intent(wi),.instruction_valid(valid),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 wire qv,qr,qw,sv,sr,se;wire [15:0] qa,qd,sd;
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(1'b0),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(dout),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 wire mv,mr,mw,rv,rr,re;wire [25:0] ma;wire [15:0] md,rd;
 logic pending=0;logic [25:0] pa;logic response=0;logic [15:0] data;int delay_count=0;
 assign mr=!pending&&!response;assign rv=response;assign rd=data;assign re=0;
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd),.mem_rsp_error(re));
 // The actual guest frontend and transport, grant echo, and independent
 // retired metadata monitor are all RTL, not a model MMIO callback.
 localparam [63:0] BOOT=64'h1111222233334444,LEASE=64'h5555666677778888;
 localparam [15:0] OWNER=77;localparam [31:0] EPOCH=3;
 logic arm=0,install=0,host_cmd_valid=0,host_io_valid=0,host_io_write=0;
 logic [2:0] host_cmd=0;logic [15:0] host_wdata=0;logic [31:0] host_id=0;
 wire armed,fenced,req_valid,arm_ready,echo_ready,echo_active,host_cmd_ready,host_io_ready,host_rvalid,host_rejected;
 wire [2:0] mailbox_state;wire [15:0] host_rdata,req_owner;
 wire [31:0] req_id;wire [63:0] req_boot,req_lease;wire [8:0] cpu_words,host_words;
 wire echo_scope,service_active;
 wire [2:0] scope;wire [31:0] witness_id,delivered_id,version;
 wire [15:0] witness_session,witness_freeze,witness_offset,witness_count,witness_total;
 wire [7:0] witness_profile,witness_flags;
 wire witness_marker,witness_frozen,witness_exclusive,witness_scrubbed;
 logic [7:0] trusted_profile;
 atlas_native_office_wire_scope #(.ENTRY_PC(P_ENTRY),.DONE_PC(P_DONE),.STOP_PC(P_STOP),.TX_START(P_TX_START),.TX_END(P_TX_END),
   .FAIL_PC(P_FAIL),.ECHO_START(P_ECHO_START),.ECHO_END(P_ECHO_END),.SCRUB_START(P_SCRUB_START),.SCRUB_READ(P_SCRUB_READ),.SCRUB_END(P_SCRUB_END),.CHUNK_START(P_CHUNK_START),.STAGE_END(P_STAGE_END)) witness(
   .clk(clk),.reset(rst),.cpu_rst(1'b0),.rom_trusted(1'b1),.hack_plus(1'b1),.code_protected(1'b1),.owner_live(1'b1),.grant_active(echo_active),.irq_context(1'b0),
   .expected_owner(OWNER),.expected_profile(trusted_profile),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.bank_owned(owned),
   .cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),.cpu_pc(pc),
   .mailbox_armed(armed),.mailbox_fenced(fenced),.mailbox_submit_accepted(fileport.allowed_cmd&&dout==2&&mailbox_state==1&&cpu_words==282),
   .mailbox_ack_accepted(fileport.allowed_cmd&&dout==3&&mailbox_state==5&&cpu_words==62),
   .mailbox_state(mailbox_state),.mailbox_words(cpu_words),.mailbox_request_id(req_id),
   .echo_scope(echo_scope),.service_active(service_active),.scope(scope),.witness_request_id(witness_id),.delivered_request_id(delivered_id),.native_version(version),
   .native_session(witness_session),.freeze_epoch(witness_freeze),.profile(witness_profile),.flags(witness_flags),
   .offset(witness_offset),.count(witness_count),.total(witness_total),.marker(witness_marker),.frozen(witness_frozen),.exclusive(witness_exclusive),.scrubbed(witness_scrubbed));
 atlas_file_guest_mmio fileport(.clk(clk),.rst(rst),.cpu_rst(1'b0),.hack_plus(1'b1),
 .service_active(service_active),.irq_context(1'b0),.cpu_select(file_select),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_wdata(dout),.cpu_rdata(file_data),
 .trusted_live(1'b1),.trusted_arm_valid(arm),.trusted_recovered(1'b1),.trusted_boot(BOOT),.trusted_lease(LEASE),.trusted_owner(OWNER),.trusted_revoke(1'b0),.trusted_arm_ready(arm_ready),
 .armed(armed),.state_code(mailbox_state),.fenced(fenced),.req_valid(req_valid),.req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),.cpu_words(cpu_words),
 .host_cmd_valid(host_cmd_valid),.host_cmd(host_cmd),.host_boot(BOOT),.host_lease(LEASE),.host_id(host_id),.host_cmd_ready(host_cmd_ready),
 .host_io_valid(host_io_valid),.host_io_write(host_io_write),.host_wdata(host_wdata),.host_io_ready(host_io_ready),.host_rvalid(host_rvalid),.host_rdata(host_rdata),.host_rejected(host_rejected),.host_words(host_words));
 atlas_file_grant_echo echo(.clk(clk),.rst(rst),.cpu_rst(1'b0),.live(1'b1),.armed(armed),.fenced(fenced),.install(install),
 .transport_boot(req_boot),.transport_lease(req_lease),.transport_owner(req_owner),.offer_boot(BOOT),.offer_lease(LEASE),.offer_owner(OWNER),.offer_epoch(EPOCH),
 .hack_plus(1'b1),.native_scope(echo_scope),.irq_context(1'b0),.cpu_select(echo_select),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_rdata(echo_data),.install_ready(echo_ready),.active(echo_active));
 reg [1023:0] romfile,fixture;int f,cases,i,j,kind,num,fixture_bank,expected_len,entry_pc,done_pc,stop_pc,tx_start,tx_end,fail_pc,echo_start,echo_end,scrub_begin,steps,total=0,retired=0,external_reads=0,word_checks=0,frames=0;
 logic injected_scrub=0;logic [15:0] expected[0:2819],reply[0:619];logic [15:0] w;
 task tick;begin #1;clk=1;#1;clk=0;#1;total++;end endtask
 task demand(input bit ok,input string text);begin if(ok!==1'b1)$fatal(1,"%s case %d pc %d mailbox %d id %d",text,i,pc,mailbox_state,req_id);end endtask
 task wait_req;begin
  steps=0;while(!req_valid&&pc!=stop_pc&&steps<4000000&&!fault)begin tick;steps++;end
  demand(req_valid&&!fault,"actual native request");tick;
 end endtask
 task command(input integer v);begin host_cmd=v;host_cmd_valid=1;#0.1;demand(host_cmd_ready,"actual host command acceptance");tick;host_cmd_valid=0;demand(!host_rejected,"host command rejected");end endtask
 task receive_frame(input integer block_no);begin
  wait_req;host_id=req_id;
  demand(scope==(block_no==9?2:1)&&witness_id==req_id&&version==7&&witness_session==6&&witness_freeze==6&&witness_profile==trusted_profile&&witness_flags==2+4*fixture_bank,"retired native office role witness");
  demand(witness_offset==(block_no==9?witness_total:512*block_no)&&witness_count==(block_no==9?0:((witness_total-512*block_no<512)?witness_total-512*block_no:512)),"retired native source offset/count");
  if(block_no==9)begin
    demand(witness_scrubbed&&!witness_marker&&!witness_frozen&&witness_exclusive,"verified release witness");
    demand(ram[3780]==0&&ram[3732]==0&&ram[3776]==0,"native scrub before release");
    for(j=5500;j<P_STAGE_END;j++)demand(ram[j]===0,"release source scrub");
  end else begin demand(witness_marker&&witness_frozen&&witness_exclusive&&!witness_scrubbed,"verified held chunk witness");demand(ram[3780]==1&&ram[3732]==1&&ram[3776]!=0,"actual held native chunk");end
  command(1);
  for(j=0;j<282;j++)begin
   host_io_write=0;host_io_valid=1;#0.1;demand(host_io_ready,"actual host read ready");tick;host_io_valid=0;
   demand(host_rvalid&&host_rdata===expected[282*block_no+j],"exact actual emitted ADC1 word");word_checks++;
  end
  command(2);
  for(j=0;j<62;j++)begin host_io_write=1;host_io_valid=1;host_wdata=reply[62*block_no+j];#0.1;demand(host_io_ready,"actual host write ready");tick;host_io_valid=0;end
  command(3);frames++;
 end endtask
 always @(posedge clk)begin
   if(rst)begin pending<=0;response<=0;end
   else begin
     if(mv&&mr)begin
       if(mw||ma[25:12]!=208+fixture_bank||!window.write_protect||ma[11:0]<70||ma[11:0]>=expected_len)$fatal(1,"native lease bank access %h",ma);
       pa<=ma;pending<=1;delay_count<=3;external_reads++;
     end
     if(pending)begin
       if(delay_count>0)delay_count<=delay_count-1;
       else begin data<=state[(pa[25:12]-208)*4096+pa[11:0]];pending<=0;response<=1;end
     end
     if(response&&rr)response<=0;
     if(retire)retired++;
     if(we&&!owned)begin
       if(file_select)begin demand(service_active,"actual CPU file MMIO outside scope");end
       else begin
         demand((addr>=3732&&addr<=3851)||(addr>=4096&&addr<4378)||(addr>=4380&&addr<4442)||(addr>=4500&&addr<4520)||(addr>=5500&&addr<P_STAGE_END),"unexpected native private RAM write");
         ram[addr]<=dout;
       end
     end
   end
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("done=%d",done_pc)||!$value$plusargs("stop=%d",stop_pc)||!$value$plusargs("tx_start=%d",tx_start)||!$value$plusargs("tx_end=%d",tx_end)||!$value$plusargs("fail=%d",fail_pc)||!$value$plusargs("echo_start=%d",echo_start)||!$value$plusargs("echo_end=%d",echo_end)||!$value$plusargs("scrub_begin=%d",scrub_begin))$fatal;
  $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",cases)!=1)$fatal;
  for(i=0;i<cases;i++)begin
   if($fscanf(f,"%d %d %d %d",kind,num,fixture_bank,expected_len)!=4)$fatal;
   for(j=0;j<16384;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;ram[j]=w;end
   for(j=0;j<8192;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;state[j]=w;end
   for(j=0;j<2820;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;expected[j]=w;end
   for(j=0;j<620;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;reply[j]=w;end
   trusted_profile=ram[3782][7:0];run_cpu=0;injected_scrub=0;rst=1;tick;rst=0;#0.1;demand(arm_ready,"trusted fresh transport");arm=1;tick;arm=0;
   demand(echo_ready,"trusted echo install");install=1;tick;install=0;demand(echo_active,"actual echo active");
   run_cpu=1;
   for(int b=0;b<num;b++)receive_frame(b);
   steps=0;while(pc!=(kind==0?done_pc:stop_pc)&&steps<4000000&&!fault)begin
     if(kind==4&&pc==scrub_begin&&!injected_scrub)begin ram[5501]=1;injected_scrub=1;end
     if(kind!=0&&req_valid)$fatal(1,"unexpected frame after injected failure");
     if(kind!=0&&pc==done_pc)$fatal(1,"unexpected success after injected failure");
     tick;steps++;
   end
   demand(pc==(kind==0?done_pc:stop_pc)&&!fault,"native complete/failstop");
   for(j=5500;j<P_STAGE_END;j++)begin demand(ram[j]===0,"actual source/chunk scrub");word_checks++;end
   for(j=4096;j<4378;j++)begin demand(ram[j]===0,"actual request scrub");word_checks++;end
   for(j=4380;j<4442;j++)begin demand(ram[j]===0,"actual reply scrub");word_checks++;end
   for(j=3810;j<3852;j++)begin demand(ram[j]===0,"actual wire scratch scrub");word_checks++;end
   if(kind==0)begin
    demand(ram[3809]==1&&ram[3780]==0&&mailbox_state==0&&req_id==10,"native success/real mailbox ACK");
    repeat(8)tick;demand(scope==3&&delivered_id==10&&witness_scrubbed&&!witness_exclusive,"verified exact native delivered return");
   end
   else if(kind==4)demand(injected_scrub&&ram[3809]==2&&mailbox_state==0&&req_id==9,"scrub fault stopped before release; idle requires outer revoke");
   else demand(ram[3809]==2&&mailbox_state==6&&!armed,"actual fault fenced");
  end
  $fclose(f);$display("PASS native Office CPU/guest frontend RTL wire %0d cases, %0d frames, %0d clocks, %0d retires, %0d ext reads, %0d checks",cases,frames,total,retired,external_reads,word_checks);$finish;
 end
endmodule
