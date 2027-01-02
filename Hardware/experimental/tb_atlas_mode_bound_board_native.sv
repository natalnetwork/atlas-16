`timescale 1ns/1ps
module tb_atlas_mode_bound_board_native;
 logic clk=0;always #10 clk=~clk;
 logic reset=1,board_ready=0,classic_mode=0,native_lease=1,classic_lease=0;
 localparam logic[255:0] PIN=256'hceea12ac28008d5f76e9d0eca2e82b25020157955ad1663c99d50285c70fa931;
 logic[5:0] overlay_address=0;
 logic overlay_read=0,overlay_write=0;
 logic[31:0] overlay_writedata=0;
 wire[31:0] overlay_readdata;
 wire overlay_waitrequest,native_session_active,classic_session_active,native_core_hold,native_rom_trusted,classic_core_hold,classic_rom_trusted;
 wire management_access,owner_enabled,owner_recovered,document_code_policy;
 wire[63:0] owner_boot,owner_lease;
 wire[15:0] owner_id;
 logic trusted_manager_request=0,trusted_owner_request=0;
 wire[4:0] load_cmd;
 wire[3:0] load_pages,published_pages,native_phase;
 wire[16:0] load_addr,written_words,verified_words;
 wire[15:0] load_data,verified_read_data;
 wire image_ready,cpu_blocked,load_active,verify_pending,loader_fault,selector_fault,irq_fault;
 wire[255:0] native_verified_digest;
 wire classic_req_ready,classic_rsp_valid;
 logic[14:0] pc=0;
 wire[15:0] instruction;
 atlas_mode_bound_board_services #(.NATIVE_SHA(PIN)) board(
  .clk(clk),.reset(reset),.board_ready(board_ready),.classic_mode(classic_mode),.native_lease(native_lease),.classic_lease(classic_lease),
  .classic_trusted_digest(256'h1),.overlay_address(overlay_address),.overlay_read(overlay_read),.overlay_write(overlay_write),.overlay_byteenable(4'hf),
  .overlay_writedata(overlay_writedata),.overlay_readdata(overlay_readdata),.overlay_waitrequest(overlay_waitrequest),
  .classic_req_valid(1'b1),.classic_req_ready(classic_req_ready),.classic_req_opcode(4'd1),.classic_req_epoch(32'd0),.classic_req_sequence(32'd0),
  .classic_req_pages(4'd0),.classic_req_address(17'd0),.classic_req_word(16'd0),.classic_req_digest(256'd0),
  .classic_rsp_valid(classic_rsp_valid),.classic_rsp_ready(1'b1),.classic_rsp_epoch(),.classic_rsp_sequence(),.classic_rsp_code(),.classic_rsp_word(),
  .classic_capability(),.classic_current_epoch(),.classic_next_sequence(),.classic_phase(),.classic_verified_digest(),.classic_verified_pin_match(),
  .native_session_active(native_session_active),.classic_session_active(classic_session_active),
  .trusted_manager_request(trusted_manager_request),.trusted_owner_request(trusted_owner_request),.trusted_owner_recovered(1'b1),
  .trusted_owner_boot(64'd1),.trusted_owner_lease(64'd1),.trusted_owner_id(16'd1),
  .afsb_quiescent(1'b1),.afge_quiescent(1'b1),.adw_h_quiescent(1'b1),.adw_c_quiescent_host(1'b1),.document_quiescent(1'b1),.document_code_fault(1'b0),
  .native_core_hold(native_core_hold),.native_rom_trusted(native_rom_trusted),.classic_core_hold(classic_core_hold),.classic_rom_trusted(classic_rom_trusted),
  .management_access(management_access),.owner_enabled(owner_enabled),.owner_recovered(owner_recovered),.document_code_policy(document_code_policy),
  .owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner_id),.load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
  .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
  .selector_fault(selector_fault),.irq_fault(irq_fault),.overlay_trap(1'b0),.written_words(written_words),.verified_words(verified_words),
  .verified_read_data(verified_read_data),.published_pages(published_pages),.native_phase(native_phase),.native_verified_digest(native_verified_digest));
 atlas_instruction_overlay #(.MAX_PAGES(8),.ALLOW_CLASSIC_FLAT(1)) store(
  .clk(clk),.rst(reset),.cpu_reset(1'b0),.hack_plus(!classic_mode),.host_hold(classic_mode?classic_core_hold:native_core_hold),
  .load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
  .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
  .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),.published_pages(published_pages),
  .pc(pc),.instruction(instruction),.selector_write(1'b0),.selector_wdata(16'd0),.selected_page(),.selector_fault(selector_fault),
  .selector_rdata(),.irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0),.irq_forward(),.irq_fault(irq_fault));
 integer checks=0,commands=0;
 task tick;@(posedge clk);#1;endtask
 task ck(input logic yes,input string msg);if(yes!==1'b1)$fatal(1,"%s phase=%d counters=%d/%d",msg,native_phase,written_words,verified_words);else checks++;endtask
 task wr(input logic[5:0] a,input logic[31:0] v);
  @(negedge clk);overlay_address=a;overlay_writedata=v;overlay_write=1;tick;overlay_write=0;
 endtask
 task rd(input logic[5:0] a,output logic[31:0] v);
  @(negedge clk);overlay_address=a;overlay_read=1;#1;v=overlay_readdata;tick;overlay_read=0;
 endtask
 task cmd(input logic[3:0] op,pages,input logic[16:0] addr,input logic[15:0] word_value,input logic[255:0] digest,input logic[15:0] expected);
  logic[31:0] e,s,v,re,rs;
  integer wait_count;
  rd(3,e);rd(4,s);wr(16,{24'd0,pages,op});wr(17,e);wr(18,s);wr(19,{15'd0,addr});wr(36,{16'd0,word_value});
  for(integer i=0;i<8;i++)wr(6'(20+i),digest[255-i*32-:32]);
  wr(28,32'h474f2121);
  v=0;wait_count=0;
  while(!v[2]&&wait_count<300)begin rd(1,v);wait_count++;end
  ck(v[2]&&!v[3]&&v[0]&&!classic_req_ready&&!classic_rsp_valid,"native bridge reply exclusive");
  rd(30,re);rd(31,rs);rd(32,v);
  ck(re==((op==1)?e+1:e)&&rs==s&&v=={expected,16'd0},"native exact bridge reply");
  if(op==6)ck(native_core_hold&&cpu_blocked&&native_rom_trusted,"native proof held until ACK");
  wr(33,re);wr(34,rs);wr(35,32'h41434b21);rd(1,v);ck(!v[2]&&!v[1]&&!v[3],"native reply consumed");commands++;
 endtask
 function automatic logic[15:0] pattern(input integer i);pattern=16'((i*73)^(8*32'h1245)^(i>>3));endfunction
 logic[31:0] v;
 initial begin
  repeat(3)tick;@(negedge clk);reset=0;repeat(2)tick;@(negedge clk);board_ready=1;repeat(3)tick;
  ck(!native_session_active&&native_core_hold,"board ready cannot fabricate fresh lease");
  @(negedge clk);native_lease=0;tick;@(negedge clk);native_lease=1;repeat(3)tick;
  ck(native_session_active&&!classic_session_active,"fresh native board session");
  // A board-ready cycle must not resurrect the existing high lease.
  @(negedge clk);board_ready=0;#1;ck(!native_session_active&&native_core_hold,"ready loss fences lease");tick;
  @(negedge clk);board_ready=1;repeat(3)tick;ck(!native_session_active,"ready restore cannot reuse lease");
  @(negedge clk);native_lease=0;tick;@(negedge clk);native_lease=1;repeat(3)tick;
  rd(0,v);ck(v==32'h41544232,"native ATB2 identity");
  cmd(1,0,0,0,0,0);cmd(2,8,0,0,PIN,0);
  for(integer i=0;i<90112;i++)begin cmd(3,0,17'(i),pattern(i),0,0);ck(cpu_blocked&&written_words==17'(i+1),"write held");end
  for(integer i=0;i<90112;i++)begin cmd(4,0,17'(i),pattern(i),0,pattern(i));ck(cpu_blocked&&verified_words==17'(i+1),"readback held");end
  cmd(5,0,0,0,0,0);ck(native_rom_trusted&&native_core_hold&&document_code_policy,"exact native committed image held");
  cmd(6,0,0,0,0,0);ck(!native_core_hold&&!cpu_blocked&&native_rom_trusted&&classic_core_hold,"native runs");
  tick;ck(instruction==pattern(0),"actual instruction store output");
  @(negedge clk);trusted_manager_request=1;repeat(3)tick;ck(management_access&&!owner_enabled,"fresh native manager");
  @(negedge clk);trusted_owner_request=1;repeat(3)tick;ck(owner_enabled&&owner_recovered&&owner_boot==1&&owner_lease==1&&owner_id==1,"fresh native owner");
  @(negedge clk);classic_mode=1;#1;ck(native_core_hold&&classic_core_hold&&!management_access&&!owner_enabled&&!owner_recovered&&!document_code_policy&&owner_boot==0&&owner_lease==0&&owner_id==0,"Classic immediately fences native authority");
  for(integer i=0;i<64;i++)begin rd(6'(i),v);ck(v==0&&!overlay_waitrequest,"all native register words hidden");end
  ck(!image_ready&&!native_session_active&&!classic_session_active,"revoked native image");
  @(negedge clk);classic_mode=0;repeat(3)tick;ck(!native_session_active&&native_core_hold&&!owner_enabled&&!management_access,"native mode restore cannot revive prior grants");
  $display("PASS shared board ATB2 native %0d checks, %0d commands; Classic fencing and ready-loss",checks,commands);$finish;
 end
 initial begin #180000000;$fatal(1,"timeout");end
endmodule
