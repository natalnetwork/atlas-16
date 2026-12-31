`timescale 1ns/1ps
// DOS2k: one real synchronous CPU and instruction overlay, protected
// directory reads and actual retired file MMIO. The initial completed
// app proof and the external boot/lease association are fixture inputs.
module tb_atlas_app_begin_transport #(parameter integer CRC_PRESENT=0,CRC_PARALLEL=0,CRC_FAULT=0,BULK_PRESENT=0,H_HALF=2,ASYNC_PRESENT=0,DISPATCH_PRESENT=0,APP_BANKED=0,APP_SAVE=0,APP_STREAM=0,APP_HPS_GRANT=0,APP_NATIVE_WITNESS=0,W_ECHO_BEGIN=0,W_ECHO_END=0,W_Y_ECHO_BEGIN=0,W_Y_ECHO_END=0,W_PENDING_PC=0);
 localparam integer N=90112, AW=$clog2(N+1);
 logic clk=0,rst=1,cpu_rst=1,host_hold=1,run_cpu=0,publishing=0,calling=0,owner_proven=0;
 logic [4:0] cmd=0;logic [AW-1:0] load_addr=0;logic [15:0] load_data=0;
 wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
 wire [AW-1:0] written,verified;wire [3:0] published;wire [2:0] selected;
 wire [15:0] selector,inst,addr,alu,bank_data;wire [14:0] pc;
 wire hold,owned,fault,valid,ri,wi,retire,we;
 wire qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;
 wire [15:0] qa,qd,sd,md;wire [25:0] ma;
 reg [15:0] image[0:N-1],ram[0:16383],records[0:4095],appmem[0:16383];
 logic app_loaded=0,app_running=0,file_started=0,grant_install=0;
 logic text_open=0;integer text_count=0,text_commits=0,code_writes=0,echo_reads=0,proof_sel=0;
 reg [63:0] offer_boot=0,offer_lease=0;reg [15:0] offer_owner=0;reg [31:0] offer_epoch=0;
 integer y_echo_start=-1,y_echo_end=-1,arm_count=0,expected_type=2,event_text_base=0,event_x_base=0;
 integer echo_fault=0,reply_pc,restore_app_pc,toggle_pc,x_restore_pc=-1,x_selector=-1,x_switches=0;logic fault_touched=0;
 integer app_first_pc,app_loaded_pc,app_started_pc,app_render_pc,app_key_pc,app_key_done_pc,native_call_pc,echo_start_pc,echo_end_pc,app_trap_pc,typed_trap_pc,loader_trap_pc,owner_trap_pc,app_error_pc;
 reg saved_mem_write;reg [15:0] saved_mem_data;
 reg [1023:0] romfile;
 reg pending=0,rv_q=0;reg [15:0] rd_q=0;reg [25:0] saved_addr;
 integer delay_count=0,clocks=0,reads=0,retired=0,checks=0,owner_commit=0;
 integer witness_checks=0;
 integer entry_pc,return_pc,read_pc,commit_pc,timer_pc,call_pc,done_pc,trap_pc,page_pc,ret_pc;
 integer pending_pc=-1,resume_pc=-1,pending_write_pc=-1,tick_before;
 logic async_timer_req=0,timer_enabled=1;
 integer kernel_pc=-1,kernel_return_pc=-1,sleep_clocks=0,watchdog_wakes=0,irq_wakes=0,other_wakes=0,dispatch_returns=0;
 logic commissioning=0,freeze_timer_event=0,timer_disable_fault=0;
 wire sleep_hold,watchdog_wake,real_irq,real_return,real_timer_ok;
 wire [14:0] real_vector;wire [15:0] real_timer_data,real_irq_data;
 integer count,owner,mode,sel,k,n,rc,oldreads,oldsel;
 integer guest_cmds=0,guest_writes=0,guest_fetches=0,guest_reads=0,file_switches=0,irq_count=0,irq_returns=0;
 logic inject_irq=0;integer crc_pc,tx_pc,reply_crc_pc,semantic_pc,request_crc_retires=0,reply_crc_retires=0;
 integer irq_pc,soft_req_pc=-1,soft_reply_pc=-1,hw_start_pc=-1,hw_end_pc=-1;
 integer crc_words=0,crc_controls=0,crc_status_reads=0,crc_cap_reads=0,crc_result_reads=0,crc_sessions=0,crc_busy_ticks=0,crc_software_fallbacks=0,crc_hw_retires=0;
 integer crc_input_index=0,crc_input_mode=0,crc_irq_busy=0;reg[15:0]crc_last_cap=0,crc_last_cap_alu=0;
 reg [63:0] op,a,b,c;
 reg [31:0] data;
 reg h_clk=0,h_access=1,h_rd=0,h_wr=0,h_done=0,live_wait=0;
 reg [7:0] h_addr=0;reg [3:0] h_be=15;reg [31:0] h_data=0;
 wire [31:0] h_readback;wire h_wait;
 reg [4:0] g_addr=0;reg g_rd=0,g_wr=0,g_done=0;
 reg [3:0] g_be=15;reg [31:0] g_data=0;
 wire [31:0] g_readback;wire g_wait;

 generate if(BULK_PRESENT)begin:hclock
   always #H_HALF h_clk=~h_clk;
 end endgenerate
 reg live=0,recovered=0,arm=0,revoke=0;
 reg [63:0] live_boot=0,live_lease=0,hboot=0,hlease=0;
 reg [15:0] live_owner=0,hwd=0;
 reg [31:0] hid=0;
 reg hc=0,hio=0,hiow=0;
 reg [2:0] hcmd=0;
 wire armed,req_valid,arm_ready,fenced,hrdy,hcmd_ready,hrvalid,hrej;
 wire [63:0] boot,lease;wire [15:0] owner_tag,hrd,mmio_data;
 wire [31:0] rid;wire [2:0] state;
 wire [8:0] cpu_words,host_words;
 wire select=addr>=16'h66c0&&addr<=16'h66c7;
 wire witness_owner_live,witness_service,witness_echo,witness_pending;
 wire fixture_owner_live=owner_proven&&ram[3521]==2&&ram[3254]==1&&ram[3527]==live_owner
     &&ram[3610]==live_owner&&ram[3611]==live_owner&&ram[3529]==ram[2805]&&ram[9926]==0;
 wire owner_live=APP_NATIVE_WITNESS?witness_owner_live:fixture_owner_live;
 wire fixture_service=calling&&ram[3526]==6&&ram[3525]==12&&selected==5&&pc>=24576&&owner_live;
 wire service=APP_NATIVE_WITNESS?witness_service:fixture_service;
 wire irq_context,irq_forward,irq_accept,irq_return_commit;
 wire crc_select=addr>=16'h66c8&&addr<=16'h66cf;
 wire [15:0] crc_raw,crc_data;wire crc_clean,crc_busy;
 generate if(CRC_PRESENT)begin:crc_hw
    atlas_reflected_file_crc #(.PARALLEL(CRC_PARALLEL)) crc(.clk(clk),.rst(rst||cpu_rst),.trusted_live(live&&owner_live),.service_active(service),.irq_context(irq_context),.select(crc_select),.retire(retire),.read_intent(ri),.write_intent(wi),.offset(addr[2:0]),.wdata(alu),.rdata(crc_raw));
    assign crc_clean=!crc.active&&!crc.fault&&!crc.busy&&crc.accepted==0&&crc.mode==0;
    assign crc_busy=crc.busy;
    // Faults confined to the fixture's observed register path. Actual
    // candidate datapath and control logic remain the tested source.
    assign crc_data=CRC_FAULT==1&&addr==16'h66c8 ? 16'hc319 :
      CRC_FAULT==2&&addr==16'h66ca&&crc.accepted==1 ? crc_raw^16'h0080 :
      CRC_FAULT==3&&addr==16'h66cc&&crc.mode==2 ? crc_raw^16'h0001 :
      CRC_FAULT==4&&addr==16'h66cc&&crc.mode==1 ? crc_raw^16'h0001 :
      CRC_FAULT==5&&addr==16'h66ca ? 16'h0008 :
      CRC_FAULT==6&&addr==16'h66ca&&crc.accepted==1 ? {crc_raw[15:2],2'b10} :
      CRC_FAULT==7&&addr==16'h66ca&&crc_sessions>=4&&crc_input_mode==2&&crc_clean ? 16'h0008 :
      crc_raw;
 end else begin:crc_nohw
    assign crc_raw=0;assign crc_data=0;assign crc_clean=1;assign crc_busy=0;
 end endgenerate
 wire timer_sel=addr>=16'h6420&&addr<=16'h6423;
 wire irq_sel=addr>=16'h6470&&addr<=16'h647f;
 wire fixture_pending_scope=calling&&owner_live&&ram[3526]==6&&ram[3525]==12&&ram[3616]==1&&ram[3617]==4&&ram[3524]=={13'd0,selected};
 wire pending_scope=APP_NATIVE_WITNESS?witness_pending:fixture_pending_scope;
 generate if(DISPATCH_PRESENT)begin:dispatch_hw
  wire timer_event;
  timer tim(.clk(clk),.rst(rst||cpu_rst),.reg_addr(timer_disable_fault?2'd2:(rst||cpu_rst?2'b00:addr[1:0])),.reg_wdata(timer_disable_fault?16'd0:alu),.reg_write((we&&timer_sel)||timer_disable_fault),.reg_rdata(real_timer_data),.irq_event(timer_event));
  atlas_irq_controller irq(.clk(clk),.rst(rst||cpu_rst),.hack_plus(1'b1),
    .source_events({5'd0,((timer_event&&!freeze_timer_event)||async_timer_req),2'd0}),
    .mmio_write(we&&irq_sel),.mmio_offset(addr[3:0]),.mmio_wdata(alu),.mmio_rdata(real_irq_data),
    .irq_valid(real_irq),.irq_source(),.irq_vector(real_vector),.irq_accept(irq_accept),
    .in_service(),.active_source(),.return_request(real_return),.return_commit(irq_return_commit));
  assign real_timer_ok=tim.enable&&tim.reload==49999&&irq.enable&&irq.mask==4&&irq.vectors[2]==timer_pc;
  atlas_file_wait_gate wait_gate(.clk(clk),.rst(rst||cpu_rst),.enabled(1'b1),.scope(pending_scope),
    .at_pending(pc==pending_pc),.irq_context(irq_context),.irq_valid(irq_forward),.live(live&&owner_live&&armed&&!fenced),
    .timer_ok(real_timer_ok),.state(state),.hold(sleep_hold),.watchdog_wake(watchdog_wake));
 end else begin:no_dispatch
  assign real_timer_data=0;assign real_irq_data=0;assign real_irq=0;assign real_return=0;assign real_vector=0;
  assign real_timer_ok=0;assign sleep_hold=0;assign watchdog_wake=0;
 end endgenerate
 wire echo_select=addr>=16'h66d0&&addr<=16'h66d7;
 wire fixture_echo_scope=calling&&owner_proven&&ram[3640]==3&&ram[3653]==(APP_STREAM?expected_type:(APP_SAVE?5:2))&&ram[3654]==1&&
  ((!file_started&&ram[3659]==0&&pc>=echo_start_pc&&pc<echo_end_pc&&(!APP_BANKED||(selected==7&&ram[3526]==9&&ram[3525]==17)))||
   ((APP_SAVE||APP_STREAM)&&ram[3659]==1&&pc>=y_echo_start&&pc<y_echo_end&&selected==7&&ram[3526]==9&&((file_started&&ram[3525]==18)||(APP_STREAM&&!file_started&&expected_type==6&&ram[3525]==21))));
 wire echo_scope=APP_NATIVE_WITNESS?witness_echo:fixture_echo_scope;
 generate if(APP_NATIVE_WITNESS)begin:derived_scope
  atlas_file_native_scope #(.ECHO_BEGIN_PC(W_ECHO_BEGIN),.ECHO_END_PC(W_ECHO_END),.Y_ECHO_BEGIN_PC(W_Y_ECHO_BEGIN),.Y_ECHO_END_PC(W_Y_ECHO_END),.PENDING_PC(W_PENDING_PC)) witness(
   .clk(clk),.reset(rst),.cpu_rst(cpu_rst),.rom_trusted(ready&&!load_fault&&!sel_fault&&!irq_fault),.hack_plus(1'b1),.irq_context(irq_context),
   .cpu_retire(retire),.cpu_mem_write(we),.bank_owned(owned),.cpu_addr(addr),.cpu_wdata(alu),.expected_owner(live_owner),
   .cpu_pc(pc),.selected_page(selected),.native_owner_valid(),.native_owner(),.owner_live(witness_owner_live),.service_active(witness_service),.echo_scope(witness_echo),.pending_scope(witness_pending));
 end else begin:fixture_scope
  assign witness_owner_live=0;assign witness_service=0;assign witness_echo=0;assign witness_pending=0;
 end endgenerate
 wire echo_ready,echo_active;wire [15:0] echo_raw;
 wire [15:0] echo_data=(echo_fault==4&&echo_reads>=5)?16'd0:echo_raw;
 generate if(!APP_HPS_GRANT)begin:fixture_grant
 atlas_file_grant_echo echo(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.live(live&&owner_live),.armed(armed),.fenced(fenced),.install(grant_install),
  .transport_boot(boot),.transport_lease(lease),.transport_owner(owner_tag),.offer_boot(offer_boot),.offer_lease(offer_lease),.offer_owner(offer_owner),.offer_epoch(offer_epoch),
  .hack_plus(1'b1),.native_scope(echo_scope),.irq_context(irq_context),.cpu_select(echo_select),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_rdata(echo_raw),.install_ready(echo_ready),.active(echo_active));
 assign g_readback=0;assign g_wait=0;
 end else begin:actual_grant
 assign echo_ready=0;
 end endgenerate
 wire [15:0] local_data=addr<16384 ? ram[addr] : echo_select?echo_data:addr==24709?16'h8000:addr==24705?(text_open?16'd3:16'd1):addr==24707?text_count[15:0]: (addr==16'h64a0 ? selector : addr==16'h6481 ? 16'd1 : DISPATCH_PRESENT&&timer_sel ? real_timer_data : DISPATCH_PRESENT&&irq_sel ? real_irq_data : addr==16'h6470 ? 16'd1 : addr==16'h6471 ? 16'd4 : addr==16'h647a ? timer_pc[15:0] : addr==16'h6474 ? {15'd0,irq_context} : ASYNC_PRESENT&&addr==16'h6421 ? 16'd49999 : ASYNC_PRESENT&&addr==16'h6422 ? {15'd0,timer_enabled} : select ? mmio_data : crc_select ? crc_data : 16'd0);
 wire irq_req=DISPATCH_PRESENT?real_irq:((inject_irq&&calling&&run_cpu&&selected==5&&pc==irq_pc&&!irq_context)||
              (ASYNC_PRESENT&&async_timer_req&&calling&&run_cpu&&pc==pending_pc&&!irq_context));
 wire irq_return=DISPATCH_PRESENT?real_return:(we&&addr==16'd25717&&alu==1);
 atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),.selector_write(we&&addr==16'h64a0),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.selector_fault(sel_fault),.irq_context_valid(irq_context),.irq_request(irq_req),.irq_vector(DISPATCH_PRESENT?real_vector:timer_pc[14:0]),.irq_forward(irq_forward),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(hold||!run_cpu||sleep_hold),.instruction(inst),.mem_in(owned?bank_data:local_data),.mem_out(alu),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(DISPATCH_PRESENT?real_vector:timer_pc[14:0]),.irq_accept(irq_accept),.irq_return_request(irq_return),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),.instruction_valid(valid&&run_cpu),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd_q),.mem_rsp_error(re));
 assign mr=!pending&&!rv_q&&clocks%3!=0;assign rv=rv_q;assign re=0;
 generate if(!BULK_PRESENT)begin:word_guest
 atlas_file_guest_mmio dut(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),.service_active(service),.irq_context(irq_context),
 .cpu_select(select),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_wdata(alu),.cpu_rdata(mmio_data),
 .trusted_live(live&&owner_live),.trusted_arm_valid(arm),.trusted_recovered(recovered),.trusted_boot(live_boot),.trusted_lease(live_lease),.trusted_owner(live_owner),.trusted_revoke(revoke),.trusted_arm_ready(arm_ready),
 .armed(armed),.state_code(state),.fenced(fenced),.req_valid(req_valid),.req_boot(boot),.req_lease(lease),.req_owner(owner_tag),.req_id(rid),.cpu_words(cpu_words),
 .host_cmd_valid(hc),.host_cmd(hcmd),.host_boot(hboot),.host_lease(hlease),.host_id(hid),.host_cmd_ready(hcmd_ready),
 .host_io_valid(hio),.host_io_write(hiow),.host_wdata(hwd),.host_io_ready(hrdy),.host_rvalid(hrvalid),.host_rdata(hrd),.host_rejected(hrej),.host_words(host_words));
 end else begin:bulk_guest
 assign hrdy=0;assign hrvalid=0;assign hrd=0;assign hrej=0;assign host_words=0;assign hcmd_ready=0;assign arm_ready=0;
 if(!APP_HPS_GRANT)begin:direct_bulk
 atlas_file_hps_bulk_mmio dut(.h_clk(h_clk),.cpu_clk(clk),.reset(rst),.cpu_rst(cpu_rst),.h_access(h_access),
 .owner_live(live&&owner_live),.owner_recovered(recovered),.owner_boot(live_boot),.owner_lease(live_lease),.owner_id(live_owner),
 .avs_address(h_addr),.avs_read(h_rd),.avs_write(h_wr),.avs_byteenable(h_be),.avs_writedata(h_data),.avs_readdata(h_readback),.avs_waitrequest(h_wait),
 .hack_plus(1'b1),.service_active(service),.irq_context(irq_context),
 .cpu_select(select),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_wdata(alu),.cpu_rdata(mmio_data),
 .armed(armed),.state_code(state),.fenced(fenced),.req_valid(req_valid),.req_boot(boot),.req_lease(lease),.req_owner(owner_tag),.req_id(rid),.cpu_words(cpu_words));
 end else begin:authenticated_bulk
 atlas_file_authenticated_mmio dut(.h_clk(h_clk),.cpu_clk(clk),.reset(rst),.cpu_rst(cpu_rst),.h_access(h_access),
 .owner_live(live&&owner_live),.owner_recovered(recovered),.owner_boot(live_boot),.owner_lease(live_lease),.owner_id(live_owner),
 .avs_address(h_addr),.avs_read(h_rd),.avs_write(h_wr),.avs_byteenable(h_be),.avs_writedata(h_data),.avs_readdata(h_readback),.avs_waitrequest(h_wait),
 .grant_address(g_addr),.grant_read(g_rd),.grant_write(g_wr),.grant_byteenable(g_be),.grant_writedata(g_data),.grant_readdata(g_readback),.grant_waitrequest(g_wait),
 .hack_plus(1'b1),.service_active(service),.irq_context(irq_context),
 .cpu_select(select),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_wdata(alu),.cpu_rdata(mmio_data),
 .echo_select(echo_select),.echo_scope(echo_scope),.echo_rdata(echo_raw),.grant_active(echo_active),
 .armed(armed),.state_code(state),.fenced(fenced),.req_valid(req_valid),.req_boot(boot),.req_lease(lease),.req_owner(owner_tag),.req_id(rid),.cpu_words(cpu_words));
 end
 end endgenerate
 task ck(input logic ok,input string msg);begin checks++;if(ok!==1'b1)$fatal(1,"%s pc=%0d bank=%0d gate=%0d state=%0d",msg,pc,selected,ram[3526],state);end endtask
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 // HPS bus advances its own clock while the actual CPU domain is
 // ticking. In the live-wait profile the retired guest executes
 // during the bridge polls; no fake storage wall-clock time is added.
 task bulk_tick;begin
  run_cpu=live_wait&&calling&&pc!=done_pc&&pc!=trap_pc&&pc!=app_trap_pc&&pc!=typed_trap_pc&&(!ASYNC_PRESENT||DISPATCH_PRESENT||pc!=pending_pc)&&!fault;
  tick;run_cpu=0;
 end endtask
 task hbus(input logic writing,input [7:0] address,input [31:0] value,input [3:0] be);begin
  ck(BULK_PRESENT!=0,"bulk fixture only");h_done=0;
  fork
   begin
    @(negedge h_clk);h_addr=address;h_data=value;h_be=be;h_rd=!writing;h_wr=writing;#1;
    for(integer j=0;h_wait&&j<500;j++)begin @(negedge h_clk);#1;end
    ck(!h_wait,"bounded HPS bus wait");if(!writing)data=h_readback;
    @(posedge h_clk);#1;h_rd=0;h_wr=0;h_done=1;
   end
   begin while(!h_done)bulk_tick;end
  join
 end endtask
 task grantbus(input logic writing,input [4:0] address,input [31:0] value,input [3:0] be);begin
  ck(APP_HPS_GRANT!=0,"actual grant HPS bus only");g_done=0;
  fork
   begin
    @(negedge h_clk);g_addr=address;g_data=value;g_be=be;g_rd=!writing;g_wr=writing;#1;
    ck(!g_wait,"grant register never stalls");if(!writing)data=g_readback;
    @(posedge h_clk);#1;g_rd=0;g_wr=0;g_done=1;
   end
   begin while(!g_done)bulk_tick;end
  join
 end endtask
 task command(input [4:0] v,input [AW-1:0] x,input [15:0] d);begin cmd=v;load_addr=x;load_data=d;tick;end endtask
 task load;begin command(1,0,0);for(integer j=0;j<N;j++)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loaded");end
 for(integer j=0;j<N;j++)begin command(4,j,image[j]);ck(pending_verify,"verify pending");command(0,0,0);ck(verified==j+1&&!pending_verify&&!ready,"verified");end
 command(8,0,0);ck(ready&&blocked&&published==8&&!load_fault,"explicit eight pages");cmd=0;host_hold=0;cpu_rst=0;end endtask
 task start(input integer entry);begin ck(!run_cpu&&!hold&&!pending&&!rv_q&&!irq_context,"drained fixture PC placement");cpu.reg_pc=entry;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;end endtask
 task setup;begin
    owner_proven=0;live=0;cpu_rst=1;tick;cpu_rst=0;store.bank=sel;window.bank_index=14'h567;window.write_protect=1;
    for(integer j=0;j<16384;j++)ram[j]=0;
    for(integer j=0;j<4096;j++)records[j]=0;for(integer j=0;j<16384;j++)appmem[j]=16'hdead;
    app_loaded=0;app_running=0;file_started=0;text_open=0;text_count=0;text_commits=0;code_writes=0;echo_reads=0;arm_count=0;echo_fault=0;fault_touched=0;x_switches=0;x_selector=-1;
    if(DISPATCH_PRESENT)begin ram[16]=5633;freeze_timer_event=0;end
    ram[244]=6912+9*count;ram[245]=count;ram[20]=2;ram[155]=14;ram[44]=12;ram[189]=1;ram[31]=2;ram[92]=1;ram[131]=1788;
    ram[3610]=0;ram[3611]=owner-1;ram[2785]=0;ram[2802]=mode;ram[2805]=0;ram[9664]=(mode==1?1:3);
    ram[3521]=4;ram[3522]=count;ram[3250]=16'h1234;ram[3251]=16'h5678;ram[3252]=16'h9abc;ram[3253]=16'hdef0;
    for(integer j=0;j<4;j++)ram[3255+j]=ram[3250+j];ram[3254]=0;ram[3528]=0;
 end endtask
 always @(posedge clk)begin
   clocks++;
   if(rst)begin pending<=0;rv_q<=0;end else begin
    if(mv&&mr)begin
      if(ma[25:12]==218)begin
       ck(publishing&&!mw&&window.write_protect,"only protected native owner record read");
       ck(selected==4&&pc==read_pc+2&&ram[3521]==4&&ram[3254]==6&&ram[3525]==11&&ma[11:0]==reads-oldreads&&ma[11:0]<16*count,"ordered native proof");
       reads++;
      end else begin
       ck(app_running&&app_loaded&&ma[25:12]>=208&&ma[25:12]<=211,"actual app DDR bank");
       ck(ma[11:0]<(ma[25:12]<210?64+256:3764),"bounded app extent");
       ck(!mw||(!window.write_protect&&(ma[25:12]==208+1-ram[2806]||ma[25:12]==210+1-ram[2806])),"inactive app state/frame only");
      end
      saved_addr<=ma;saved_mem_write<=mw;saved_mem_data<=md;pending<=1;delay_count<=2+clocks%3;
    end
    if(pending)begin if(delay_count>0)delay_count<=delay_count-1;else begin
      pending<=0;rv_q<=1;
      if(saved_addr[25:12]==218)rd_q<=records[saved_addr[11:0]];
      else begin
       rd_q<=appmem[(saved_addr[25:12]-208)*4096+saved_addr[11:0]];
       if(saved_mem_write)appmem[(saved_addr[25:12]-208)*4096+saved_addr[11:0]]<=saved_mem_data;
      end
    end end
    if(rv&&rr)rv_q<=0;
   end
   if(crc_busy)crc_busy_ticks++;
   if(DISPATCH_PRESENT&&run_cpu&&sleep_hold)begin
     ck(pc==pending_pc&&!retire&&!we&&pending_scope,"actual idle: no CPU retire or write");sleep_clocks++;
   end
   if(DISPATCH_PRESENT&&run_cpu&&retire&&pc==pending_pc)begin
     if(watchdog_wake)watchdog_wakes++;
     else if(irq_forward)irq_wakes++;else other_wakes++;
   end
   if(irq_accept)begin irq_count++;if(crc_busy)crc_irq_busy++;inject_irq<=0;async_timer_req<=0;end
   if(irq_return_commit)irq_returns++;
   if(APP_NATIVE_WITNESS&&owner_proven&&run_cpu&&retire)begin
     ck(witness_owner_live==fixture_owner_live,"derived witness agrees with independent observation of actual RAM");witness_checks++;
     if(select||crc_select)begin ck(witness_service==(fixture_service&&!irq_context),"derived FILE scope");witness_checks++;end
     if(echo_select&&(ri||wi))begin ck(witness_echo==(fixture_echo_scope&&!irq_context),"derived echo scope");witness_checks++;end
     if(pc==pending_pc)begin ck(witness_pending==(fixture_pending_scope&&!irq_context),"derived pending scope");witness_checks++;end
   end
   if(run_cpu&&retire)begin
     retired++;
     if(pc==entry_pc&&publishing)proof_sel=selected;
     if(calling&&!file_started&&echo_fault==5&&pc==echo_end_pc&&!fault_touched)begin
       ram[3631]<=ram[3631]^1;fault_touched=1;
     end
     if(calling&&file_started&&echo_fault==7&&pc==reply_pc&&!fault_touched)begin
       ram[3672]<=ram[3672]^1;fault_touched=1;
     end
     if(calling&&pc==native_call_pc&&!file_started)begin
       ck(ram[3659]==1&&ram[3616]==1&&ram[3640]==3&&text_commits==(APP_STREAM?event_text_base+1:2)&&echo_reads==16+(APP_STREAM?18*(arm_count-1):0)&&(!APP_BANKED||(x_switches==(APP_STREAM?event_x_base+2:2)&&ram[3526]==0)),"actual prepared app/echo handoff to private transport");
       file_started=1;oldsel=selected;file_switches=0;
     end
     if(echo_select&&(ri||wi))begin ck(!wi&&echo_scope&&!irq_context&&cpu_words==0&&state==0,"read-only echo solely in scoped ROM");echo_reads++;if(echo_fault==6&&echo_reads==5&&!fault_touched)begin live<=0;fault_touched=1;end end
     if(calling&&selected==5&&pc>=crc_pc&&pc<tx_pc)request_crc_retires++;
     if(calling&&selected==5&&pc>=reply_crc_pc&&pc<semantic_pc)reply_crc_retires++;
     if(calling&&selected==5&&(pc==soft_req_pc||pc==soft_reply_pc))crc_software_fallbacks++;
     if(calling&&selected==5&&hw_start_pc>=0&&pc>=hw_start_pc&&pc<hw_end_pc)crc_hw_retires++;
     if(crc_select&&(ri||wi))begin
       ck(service&&!owned&&!hold&&!irq_context&&!(ri&&wi),"only retired native bank5 CRC access");
       if(wi)begin
         ck(CRC_PRESENT&&(addr==16'h66c9||addr==16'h66cb),"only present CRC control or data written");
         if(addr==16'h66c9)begin
            crc_controls++;
            if(alu==1||alu==2)begin crc_sessions++;crc_input_index=0;crc_input_mode=alu;end
         end else begin
            ck((crc_input_mode==1&&crc_input_index<280&&ram[4500]==4096+crc_input_index)||
               (crc_input_mode==2&&crc_input_index<60&&ram[4500]==4380+crc_input_index),"exact CRC input pointer and mode");
            ck(alu===ram[ram[4500]],"CRC input exact native staged word");
            crc_input_index++;crc_words++;
         end
       end else case(addr[2:0])
          0:begin crc_cap_reads++;crc_last_cap=crc_data;crc_last_cap_alu=alu;end 2:crc_status_reads++;4,5:crc_result_reads++;default:$fatal(1,"unexpected CRC read");
       endcase
     end
     ck(inst===image[pc+(pc>=24576?8192*selected:0)],"exact linked instruction");
     if(irq_context&&(ri||wi))ck(addr==21||addr==22||addr==25635||addr==25715||addr==25717,"timer IRQ cannot touch file scratch or endpoint");
     if(select&&(ri||wi))begin
       ck(service&&!owned&&!hold&&!irq_context&&!(ri&&wi),"only retired native bank5 private MMIO");
       ck(crc_clean,"no live CRC state during file transfer");
       if(wi)case(addr[2:0])0:guest_cmds++;2:guest_writes++;3:guest_fetches++;default:$fatal(1,"bad write");endcase
       if(ri&&addr[2:0]==4)guest_reads++;
     end
   end
   if(run_cpu&&we&&!owned)begin
     if(addr<16384)begin
       if(app_running&&!file_started&&addr>=3624&&addr<3639)ck(calling&&text_commits==(APP_STREAM?event_text_base+1:2)&&(ram[3640]==4||(APP_STREAM&&expected_type==6&&ram[3640]==3)),"descriptor from real completed event only");
       if(app_running&&!file_started&&addr>=3618&&addr<3624)ck(calling&&text_commits==(APP_STREAM?event_text_base+1:2)&&ram[3640]==3,"echo after local preparation");
       if(addr==3616&&alu==1)begin ck(calling&&ram[3659]==1&&ram[3640]==3&&echo_reads==16+18*arm_count&&echo_active,"ARM published after coherent trusted echo");arm_count++;end
       if(app_running&&!app_loaded&&((addr>=14752&&addr<16384)||(addr>=2368&&addr<2784)))begin ck(addr==(code_writes<1632?14752+code_writes:2368+code_writes-1632)&&alu===ram[4096+code_writes],"actual verified app code copy");code_writes++;end
       if(publishing&&selected==4&&pc>=commit_pc&&pc<=commit_pc+21)begin
         case(owner_commit)
         0:ck(addr==3527&&alu==owner&&pc==commit_pc+3,"native owner first");
         1:ck(addr==3529&&alu==mode&&pc==commit_pc+7,"mode second");
         2:ck(addr==3342&&alu==count&&pc==commit_pc+11,"count third");
         3:ck(addr==3528&&alu==0&&pc==commit_pc+13,"request withdrawn");
         4:ck(addr==3341&&alu==1&&pc==commit_pc+15,"mount prepared");
         5:ck(addr==3254&&alu==1&&pc==commit_pc+17,"lease prepared");
         6:ck(addr==3521&&alu==2&&pc==commit_pc+21&&reads-oldreads==16*count,"owner result last");
         default:$fatal(1,"extra owner store");
         endcase
         owner_commit++;
       end
       if(calling&&file_started)begin
         ck((DISPATCH_PRESENT&&pc>=call_pc&&pc<call_pc+4&&addr==155)||(irq_context&&(addr==21||addr==22))||(addr>=3616&&addr<=3639)||(addr>=4096&&addr<4378)||(addr>=4380&&addr<4442)||
            (addr>=4500&&addr<4520)||(addr>=4736&&addr<5248)||(addr>=3640&&addr<=3731)||(addr>=3523&&addr<=3526)||addr==9998,"bounded file-private RAM writes");
         if(addr==3617&&alu!=0)begin
       if(ASYNC_PRESENT&&alu==4)ck(selected==oldsel&&ram[3526]==6&&ram[3525]==12&&ram[3524]==oldsel&&ram[3616]==1&&ram[3639]==0,"pending only after restore with exact private gate");
       else ck(selected==oldsel&&ram[3526]==0&&ram[3525]==0&&ram[3524]==0&&ram[3616]==0&&ram[3639]==0,"result published only after restore and scrub");
      end
       end
       ram[addr]<=alu;
     end else if(addr==16'h64a0)begin
       if(calling&&APP_BANKED&&ram[3526]==9)begin
         if(x_switches%2==0)begin ck(alu==7,"checked cold bank7 entry");x_selector=selected;end
         else ck(selected==7&&pc==x_restore_pc&&alu==x_selector,"checked cold bank7 restoration");
         x_switches++;
       end else if(calling&&file_started)begin
         ck((alu==5&&selected==oldsel)||((pc==ret_pc||(ASYNC_PRESENT&&pc==pending_write_pc))&&selected==5&&alu==oldsel),"only checked bank5 and restore");
         file_switches++;
       end
     end else if(addr==24704)begin
       ck(app_running&&!irq_context,"native text command");
       if(alu==1)begin ck(!text_open,"stage new text");text_open=1;text_count=0;end
       else if(alu==2)begin ck(text_open&&text_count==3604,"complete native text acceptance");text_open=0;text_commits++;end
       else if(alu==3)text_open=0;else ck(0,"unknown text command");
     end else if(addr==24706)begin ck(app_running&&text_open&&text_count<3604&&alu==16'h1e20,"exact blank frame");text_count++;end
     else ck((DISPATCH_PRESENT&&commissioning&&(timer_sel||irq_sel))||(calling&&(select||crc_select)&&service&&!ri)||(irq_context&&(addr==25635||addr==25715||addr==25717)),"no other MMIO write");
   end
   if(!retire)ck(!we,"no nonretired write");
 end
 initial begin
   if(!$value$plusargs("app_first=%d",app_first_pc)||!$value$plusargs("app_loaded=%d",app_loaded_pc)||!$value$plusargs("app_started=%d",app_started_pc)
       ||!$value$plusargs("app_render=%d",app_render_pc)||!$value$plusargs("app_key=%d",app_key_pc)||!$value$plusargs("app_key_done=%d",app_key_done_pc)
       ||!$value$plusargs("app_reply=%d",reply_pc)||!$value$plusargs("app_restore=%d",restore_app_pc)||!$value$plusargs("app_toggle=%d",toggle_pc)||!$value$plusargs("native_call=%d",native_call_pc)||!$value$plusargs("echo_start=%d",echo_start_pc)||!$value$plusargs("echo_end=%d",echo_end_pc)
       ||!$value$plusargs("app_trap=%d",app_trap_pc)||!$value$plusargs("typed_trap=%d",typed_trap_pc)||!$value$plusargs("loader_trap=%d",loader_trap_pc)||!$value$plusargs("owner_trap=%d",owner_trap_pc)||!$value$plusargs("app_error=%d",app_error_pc))$fatal(1,"app arguments");
   if(APP_BANKED&&!$value$plusargs("x_restore=%d",x_restore_pc))$fatal(1,"banked restore PC");
   if((APP_SAVE||APP_STREAM)&&(!$value$plusargs("y_echo_start=%d",y_echo_start)||!$value$plusargs("y_echo_end=%d",y_echo_end)))$fatal(1,"save echo PCs");
   if(DISPATCH_PRESENT&&(!$value$plusargs("kernel=%d",kernel_pc)||!$value$plusargs("kernel_return=%d",kernel_return_pc)))$fatal(1,"kernel entry required");
   if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("return=%d",return_pc)||!$value$plusargs("read=%d",read_pc)||!$value$plusargs("commit=%d",commit_pc)||!$value$plusargs("timer=%d",timer_pc)||!$value$plusargs("call=%d",call_pc)||!$value$plusargs("done=%d",done_pc)||!$value$plusargs("trap=%d",trap_pc)||!$value$plusargs("page=%d",page_pc)||!$value$plusargs("ret=%d",ret_pc)||!$value$plusargs("crc=%d",crc_pc)||!$value$plusargs("txpc=%d",tx_pc)||!$value$plusargs("replycrc=%d",reply_crc_pc)||!$value$plusargs("semantic=%d",semantic_pc))$fatal(1,"arguments");
   if(ASYNC_PRESENT&&(!$value$plusargs("pending=%d",pending_pc)||!$value$plusargs("resume=%d",resume_pc)||!$value$plusargs("pendwrite=%d",pending_write_pc)))$fatal(1,"async arguments");
   irq_pc=crc_pc;
   if(!$value$plusargs("irqpc=%d",irq_pc))if(ASYNC_PRESENT&&(!$value$plusargs("pending=%d",pending_pc)||!$value$plusargs("resume=%d",resume_pc)||!$value$plusargs("pendwrite=%d",pending_write_pc)))$fatal(1,"async arguments");
   irq_pc=crc_pc;
   if(!$value$plusargs("soft_req=%d",soft_req_pc))soft_req_pc=-1;
   if(!$value$plusargs("soft_reply=%d",soft_reply_pc))soft_reply_pc=-1;
   if(!$value$plusargs("hw_start=%d",hw_start_pc))hw_start_pc=-1;
   if(!$value$plusargs("hw_end=%d",hw_end_pc))hw_end_pc=-1;
   $readmemh(romfile,image);for(k=0;k<16384;k++)ram[k]=0;tick;if(BULK_PRESENT)repeat(8*H_HALF)tick;rst=0;load;
   rc=$fscanf(32'h80000000,"%h %h %h %h",op,a,b,c);
   while(rc==4)begin
     data=0;
     case(op)
       0:begin live=1;live_boot=a;live_lease=b;live_owner=c[15:0];recovered=c[16];arm=1;tick;end
       1:begin
         ck(calling,"active call");run_cpu=1;n=0;
         while(n<a&&(!b[0]||!req_valid)&&pc!=done_pc&&pc!=trap_pc&&pc!=app_trap_pc&&pc!=typed_trap_pc&&(!ASYNC_PRESENT||pc!=pending_pc)&&!fault)begin tick;n++;end
         run_cpu=0;
         ck(!sel_fault&&!irq_fault&&!load_fault&&!fault,"linked core healthy");
         if(pc==done_pc)begin ck(selected==oldsel&&(ASYNC_PRESENT?(file_switches>=2&&file_switches%2==0):file_switches==2)&&ram[3526]==0&&ram[9998]==0&&irq_count==irq_returns&&crc_clean,"fixed continuation and IRQ restored");calling=0;end
         if(ASYNC_PRESENT&&pc==pending_pc)ck(selected==oldsel&&file_switches>=2&&file_switches%2==0&&ram[3526]==6&&ram[3617]==4&&irq_count==irq_returns&&crc_clean,"protected pending continuation");
         if(pc==trap_pc)data=16'hdead;
       end
       3:begin ck(owner_proven&&!calling&&(pc==return_pc||pc==done_pc)&&state==0,"explicit safe private call");oldsel=selected;file_switches=0;start(call_pc);calling=1;end
       4:begin hboot=a;hlease=b;hid=c[31:0];tick;end
       5:begin hc=1;hcmd=a[2:0];tick;end
       6:begin hio=1;hiow=0;tick;end
       7:begin hio=1;hiow=1;hwd=a[15:0];tick;end
       8:begin live=a[0];revoke=a[4];tick;end
       10:begin ck(a<16384,"fixture read");data=ram[a];end
       13:tick;
       14:$fatal(1,"no fixture typed descriptor injection");
       15:begin ck(!calling&&!publishing&&!armed,"previous transport revoked");count=a;owner=b;mode=c[7:0];sel=c[15:8];setup;end
       16:begin ck(a<5,"header");ram[45+a]=b[15:0];ram[3203+a]=b[15:0];end
       17:begin ck(a<count*16,"record");records[a]=b[15:0];if(a%16<9)ram[6912+(a/16)*9+a%16]=b[15:0];end
       18:begin
         // Initial mount metadata proof is a fixture input, but the
         // app owner came from real START and grant publication follows
         // actual accepted initial text render (not success PC injection).
         ck(app_loaded&&ram[3610]==owner&&ram[2804]==1&&!calling,"actual START before owner proof");
         ram[3521]=4;ram[3522]=count;ram[3254]=6;ram[3528]=owner;
         oldreads=reads;owner_commit=0;start(app_render_pc);publishing=1;app_running=1;
       end
       19:begin ck(publishing,"owner call");run_cpu=1;n=0;
          while(pc!=return_pc&&pc!=owner_trap_pc&&pc!=loader_trap_pc&&!fault&&n<a)begin tick;n++;end
          run_cpu=0;app_running=0;
          ck(pc==return_pc&&selected==proof_sel&&owner_commit==7&&reads-oldreads==16*count&&ram[3521]==2&&ram[3527]==owner&&ram[3254]==1&&ram[3526]==0&&!hold&&!pending&&!rv_q&&text_commits==1,"actual initial renderer and owner publication");
          publishing=0;owner_proven=1;data=1;
       end
       20:begin ck(!calling&&!publishing,"arm actual timer interrupt");if(!DISPATCH_PRESENT)inject_irq=1;end
       21:begin // independently verify complete exclusive span, not just endpoints
         data=1;
         for(integer j=4096;j<4378;j++)if(ram[j]!==0)data=0;
         for(integer j=4736;j<4992;j++)if(ram[j]!==0)data=0;
         for(integer j=4500;j<4520;j++)if(ram[j]!==0)data=0;
         for(integer j=3618;j<3640;j++)if(ram[j]!==0)data=0;
       end
       22:begin ck(!calling&&!publishing&&a==9926,"phase fault fixture");ram[a]=b[15:0];end
       23:begin data=irq_count;ck(irq_count==irq_returns,"matching IRQ exits");end
       24:begin data=(a==0?request_crc_retires[15:0]:request_crc_retires[31:16]);end
       25:begin data=(a==0?reply_crc_retires[15:0]:reply_crc_retires[31:16]);end
       26:begin
         case(a)
           0:data=b?crc_words[31:16]:crc_words[15:0];
           1:data=b?crc_controls[31:16]:crc_controls[15:0];
           2:data=b?crc_status_reads[31:16]:crc_status_reads[15:0];
           3:data=b?crc_cap_reads[31:16]:crc_cap_reads[15:0];
           4:data=b?crc_result_reads[31:16]:crc_result_reads[15:0];
           5:data=b?crc_sessions[31:16]:crc_sessions[15:0];
           6:data=b?crc_busy_ticks[31:16]:crc_busy_ticks[15:0];
           7:data=b?crc_software_fallbacks[31:16]:crc_software_fallbacks[15:0];
           8:data=b?crc_hw_retires[31:16]:crc_hw_retires[15:0];
           9:data=b?crc_irq_busy[31:16]:crc_irq_busy[15:0];
           10:data=b?16'd0:{15'd0,crc_clean};
           11:data=b?16'd0:crc_last_cap;
           12:data=b?16'd0:crc_last_cap_alu;
           default:$fatal(1,"bad CRC counter");
         endcase
       end
       28:hbus(1,a[7:0],b[31:0],c[3:0]);
       29:hbus(0,a[7:0],0,c[3:0]);
       30:begin ck(BULK_PRESENT!=0&&!calling,"explicit independent owner tuple");live=1;live_boot=a;live_lease=b;live_owner=c[15:0];recovered=c[16];tick;end
       31:begin ck(BULK_PRESENT!=0,"live wait profile");live_wait=a[0];end
       32:begin ck(BULK_PRESENT!=0&&a<1000000,"bounded modeled delay");for(integer j=0;j<a;j++)bulk_tick;end
       33:begin ck(BULK_PRESENT!=0,"HPS access");h_access=a[0];tick;end
       34:begin
         // Actual precise timer IRQs at the protected common pending
         // continuation. No direct tick-RAM writes during this delay.
         ck(ASYNC_PRESENT!=0&&calling&&pc==pending_pc&&a<=6000,"bounded native timer delay");
         for(integer j=0;j<a;j++)begin
          tick_before=irq_returns;async_timer_req=1;run_cpu=1;n=0;
          while((irq_returns==tick_before||pc!=pending_pc)&&n<2000)begin tick;n++;end
          run_cpu=0;ck(irq_returns==tick_before+1&&pc==pending_pc&&!irq_context,"real timer return to pending");
         end
       end
       35:begin ck(!DISPATCH_PRESENT&&ASYNC_PRESENT!=0&&calling&&pc==pending_pc,"fixed trusted resume");start(resume_pc);end
       36:begin ck(ASYNC_PRESENT!=0&&!calling&&!publishing,"seed timer before request");ram[21]=a[15:0];ram[22]=b[15:0];end
       37:begin
         ck(ASYNC_PRESENT!=0&&calling&&pc==pending_pc,"controlled pending fault");
         if(a==0)ram[3617]=b[15:0];else if(a==1)store.bank=b[2:0];
         else if(a==2)ram[21]=b[15:0];else if(a==3)ram[22]=b[15:0];
         else if(a==4)begin timer_enabled=b[0];if(DISPATCH_PRESENT)freeze_timer_event=!b[0];end else if(a==5)ram[3527]=b[15:0];
         else if(a==6)ram[4501]=b[15:0];
         else if(a==7&&DISPATCH_PRESENT)freeze_timer_event=b[0];
         else if(a==8&&DISPATCH_PRESENT)begin timer_disable_fault=1;tick;timer_disable_fault=0;end
         else $fatal(1,"unsupported pending fault");
       end
       38:begin ck(ASYNC_PRESENT!=0&&!calling,"timer configuration fixture");timer_enabled=a[0];
         if(DISPATCH_PRESENT&&!a[0])begin timer_disable_fault=1;tick;timer_disable_fault=0;end
       end
       39:begin data=file_switches;end
       40:begin
         ck(DISPATCH_PRESENT&&calling,"autonomous dispatcher run");run_cpu=1;n=0;
         while(n<a&&(!b[0]||!req_valid)&&(!b[1]||pc!=pending_pc)&&pc!=return_pc&&pc!=trap_pc&&pc!=app_trap_pc&&pc!=typed_trap_pc&&!fault)begin tick;n++;end
         run_cpu=0;ck(!sel_fault&&!irq_fault&&!load_fault&&!fault,"dispatcher core healthy");
         if(pc==return_pc)begin
           ck((!file_started||selected==oldsel)&&ram[3526]==0&&ram[9998]==0&&!irq_context&&irq_count==irq_returns&&crc_clean,"actual native dispatcher returned to KEY_POLL");
           calling=0;app_running=0;dispatch_returns++;
         end
         if(pc==trap_pc||pc==app_trap_pc||pc==typed_trap_pc)begin data=16'hdead;calling=0;app_running=0;end
       end
       41:begin
         ck(DISPATCH_PRESENT&&calling&&pc==pending_pc&&a<=6000,"accelerated timer events only at native pending entry");
         for(integer j=0;j<a&&pc==pending_pc;j++)begin
           tick_before=irq_returns;async_timer_req=1;run_cpu=1;n=0;
           while((irq_returns==tick_before||!(pc==pending_pc||pc==return_pc||pc==trap_pc))&&n<100000)begin tick;n++;end
           run_cpu=0;ck(irq_returns>tick_before&&!irq_context&&(pc==pending_pc||pc==return_pc||pc==trap_pc),"actual dispatcher autonomous after injected source");
         end
         if(pc==return_pc)begin calling=0;dispatch_returns++;end
         if(pc==trap_pc)data=16'hdead;
       end
       43:begin ck(DISPATCH_PRESENT&&!calling&&!publishing&&a==3254,"controlled ungranted render fixture");ram[a]=b[15:0];tick;end
       44:begin ck(!app_loaded&&!calling&&!publishing&&a<2048&&c>24&&c<=4096,"fixture only supplies executable file bytes");ram[4096+a]=b[15:0];ram[131]=c[15:0];end
       45:begin
         ck(!app_loaded&&!owner_proven&&!calling,"first app launch");
         commissioning=1;start(kernel_pc);run_cpu=1;n=0;while(pc!=kernel_return_pc&&n<1000)begin tick;n++;end
         run_cpu=0;commissioning=0;ck(pc==kernel_return_pc&&real_timer_ok&&ram[20]==2,"actual kernel timer configuration");
         app_running=1;start(app_first_pc);run_cpu=1;n=0;
         while(pc!=app_loaded_pc&&pc!=loader_trap_pc&&pc!=owner_trap_pc&&pc!=app_error_pc&&n<500000&&!fault)begin tick;n++;end
         run_cpu=0;ck(pc==app_loaded_pc&&ram[2785]==1&&code_writes==ram[131]/2,"real native executable load");
         app_loaded=1;run_cpu=1;n=0;while(pc!=app_started_pc&&pc!=loader_trap_pc&&pc!=owner_trap_pc&&pc!=app_error_pc&&n<1000000&&!fault)begin tick;n++;end
         run_cpu=0;app_running=0;ck(pc==app_started_pc&&ram[2804]==1&&ram[2805]==1&&ram[3610]==owner,"actual native app START");data=1;
       end
       46:begin
         ck(!APP_HPS_GRANT,"no direct grant fixture in actual HPS mode");
         // Coherent fixture input from ACTUAL trusted C bind result;
         // no CDC or physical grant adapter inferred here.
         ck(owner_proven&&!calling&&armed,"trusted host bound transport");
         offer_boot=live_boot;offer_lease=live_lease;offer_owner=live_owner;offer_epoch=a;echo_fault=b;fault_touched=0;
         if(b==1)offer_owner=live_owner+1;
         else if(b==2)offer_lease=live_lease^1;
         else if(b==3)offer_boot=live_boot^1;
         grant_install=1;tick;grant_install=0;#1;data=echo_active;
       end
       47:begin
         ck(owner_proven&&!calling&&pc==return_pc,"native owner idle");
         if(APP_STREAM)expected_type=a;ram[24]=1;ram[156]=0;ram[25]=APP_STREAM?b[15:0]:65;
         app_running=1;start(app_key_pc);run_cpu=1;n=0;
         while(pc!=app_key_done_pc&&pc!=loader_trap_pc&&pc!=owner_trap_pc&&n<1000000&&!fault)begin tick;n++;end
         run_cpu=0;ck(pc==app_key_done_pc&&ram[2804]==1&&ram[3640]==2&&ram[3653]==(APP_STREAM?expected_type:(APP_SAVE?5:2))&&!ram[3616],"actual key event typed capture");
         run_cpu=1;n=0;while(pc!=return_pc&&n<10000)begin tick;n++;end
         run_cpu=0;app_running=0;ck(pc==return_pc&&ram[155]==13,"actual scheduler requests repaint");data=1;
       end
       48:begin
         ck(owner_proven&&!calling&&pc==return_pc&&ram[155]==13&&ram[3640]==2,"actual scheduled renderer");
         event_text_base=text_commits;event_x_base=x_switches;start(app_render_pc);app_running=1;calling=1;file_started=0;
       end
       50:grantbus(1,a[4:0],b[31:0],c[3:0]);
       51:grantbus(0,a[4:0],0,c[3:0]);
       52:begin ck(APP_HPS_GRANT!=0,"actual grant observe only");data=echo_active;end
       53:begin ck(APP_NATIVE_WITNESS!=0,"derived scope check counter");data=witness_checks;end
       49:begin
         // Controlled request enters the actual existing lifecycle
         // handler. A retained transaction must prevent either path.
         ck(!calling&&ram[3659]==2&&pc==return_pc,"native staging transaction active");
         start(a==0?restore_app_pc:toggle_pc);run_cpu=1;n=0;
         while(pc!=app_trap_pc&&n<10000&&!fault)begin tick;n++;end
         run_cpu=0;ck(pc==app_trap_pc&&ram[3659]==2&&ram[3610]==owner&&ram[3254]==1,"teardown/mode change cannot lose transaction");data=1;
       end
       42:begin
         case(a) 0:data=sleep_clocks;1:data=watchdog_wakes;2:data=irq_wakes;3:data=other_wakes;
                 4:data=dispatch_returns;5:data=irq_returns;6:data=pc;default:$fatal(1,"dispatcher counter");
         endcase
       end
       default:$fatal(1,"bad fixture operation");
     endcase
     $display("R %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",state,armed,fenced,req_valid,rid,boot,lease,owner_tag,hrej,hrvalid,hrd,cpu_words,host_words,data,ram[3617],retired,guest_cmds,guest_writes,guest_fetches,guest_reads,clocks);
     $fflush();arm=0;if(!BULK_PRESENT)recovered=0;revoke=0;hc=0;hio=0;
     rc=$fscanf(32'h80000000,"%h %h %h %h",op,a,b,c);
   end
   $finish;
 end
endmodule
