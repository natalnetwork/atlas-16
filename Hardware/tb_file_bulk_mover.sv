`timescale 1ns/1ps
module tb_file_bulk_mover;
 logic clk=0,rst=1;always #5 clk=~clk;
 logic live=1,arm=0,stop=0,start_capture=0,start_reply=0,clear=0;
 logic [63:0] boot=64'h1234567890abcdef,lease=64'h76543210fedcba98;
 logic [15:0] owner=7;logic [31:0] start_id=0;
 logic cv=0,cio=0,ciow=0;logic[2:0] cmd=0;logic[15:0] cwd=0;
 wire armed,req_valid,fenced,crdy,crvalid,crej,ar;
 wire[2:0] st;wire[31:0] id;wire[63:0] rb,rl;wire[15:0] ro,crd;wire[8:0] cw,hw;
 wire hc,hi,hwrite,hready,hcmdready,hrvalid,hreject;
 wire[2:0] hcmd;wire[63:0] hb,hl;wire[31:0] hid;wire[15:0] hwd,hrd;
 wire revoke,cap_we,cap_done,mem_req,published,busy,fault;
 wire[7:0] cap_index;wire[31:0] cap_data;wire[4:0] mem_index;
 logic mem_valid=0,bad_index=0;logic[31:0] mem_data;logic[4:0] mem_id=0;
 logic[31:0] capture[0:140],response[0:30];
 integer writes=0,cap_cycles=0,pub_cycles=0,cycles=0;
 atlas_file_transport t(.clk(clk),.rst(rst),.trusted_arm_valid(arm),.trusted_recovered(1'b1),
  .trusted_boot(boot),.trusted_lease(lease),.trusted_owner(owner),.trusted_arm_ready(ar),.trusted_revoke(revoke||!live||stop),
  .armed(armed),.state_code(st),.fenced(fenced),.req_valid(req_valid),.req_boot(rb),.req_lease(rl),.req_owner(ro),.req_id(id),
  .cpu_cmd_valid(cv),.cpu_cmd(cmd),.cpu_io_valid(cio),.cpu_io_write(ciow),.cpu_wdata(cwd),.cpu_io_ready(crdy),
  .cpu_rvalid(crvalid),.cpu_rdata(crd),.cpu_rejected(crej),.cpu_words(cw),
  .host_cmd_valid(hc),.host_cmd(hcmd),.host_boot(hb),.host_lease(hl),.host_id(hid),.host_cmd_ready(hcmdready),
  .host_io_valid(hi),.host_io_write(hwrite),.host_wdata(hwd),.host_io_ready(hready),.host_rvalid(hrvalid),.host_rdata(hrd),.host_rejected(hreject),.host_words(hw));
 atlas_file_bulk_mover dut(.clk(clk),.rst(rst),.trusted_live(live),.stop(stop),.clear(clear),
  .trusted_boot(boot),.trusted_lease(lease),.trusted_owner(owner),
  .start_capture(start_capture),.start_reply(start_reply),.start_id(start_id),
  .armed(armed),.state_code(st),.req_valid(req_valid),.req_boot(rb),.req_lease(rl),.req_owner(ro),.req_id(id),.cpu_words(cw),.host_words(hw),
  .host_cmd_valid(hc),.host_cmd(hcmd),.host_boot(hb),.host_lease(hl),.host_id(hid),.host_cmd_ready(hcmdready),
  .host_io_valid(hi),.host_io_write(hwrite),.host_wdata(hwd),.host_io_ready(hready),.host_rvalid(hrvalid),.host_rdata(hrd),.host_rejected(hreject),
  .capture_write(cap_we),.capture_index(cap_index),.capture_data(cap_data),.capture_done(cap_done),
  .response_read(mem_req),.response_index(mem_index),.response_valid(mem_valid),.response_read_index(mem_id),.response_data(mem_data),
  .published(published),.busy(busy),.fault(fault),.revoke(revoke));
 always @(posedge clk)begin
  cycles++;
  if(cap_we)begin
   if(cap_index!=writes)$fatal(1,"capture ordering");
   capture[cap_index]<=cap_data;writes++;
  end
  mem_valid<=mem_req; if(mem_req)begin mem_id<=bad_index?mem_index+1:mem_index;mem_data<=response[mem_index];end
 end
 task tick;begin @(posedge clk);#1;end endtask
 task guest_cmd(input [2:0] v);begin @(negedge clk);cv=1;cmd=v;tick;cv=0;end endtask
 task guest_write(input [15:0] v);begin @(negedge clk);cio=1;ciow=1;cwd=v;tick;cio=0;end endtask
 task guest_read(input [15:0] v);begin @(negedge clk);cio=1;ciow=0;tick;if(!crvalid||crd!==v)$fatal(1,"guest reply %h expected %h",crd,v);cio=0;end endtask
 function automatic [15:0] reqword(input integer i);reqword=16'h8001^(i*163);endfunction
 function automatic [15:0] rspword(input integer i);rspword=16'h1234^(i*37);endfunction
 task prepare;begin
  guest_cmd(1);for(integer i=0;i<282;i++)guest_write(reqword(i));guest_cmd(2);if(!req_valid)$fatal(1,"queued");
 end endtask
 initial begin
  repeat(3)tick;@(negedge clk);rst=0;arm=1;tick;arm=0;if(!armed)$fatal(1,"arm");
  for(integer i=0;i<31;i++)response[i]={rspword(2*i+1),rspword(2*i)};
  prepare;@(negedge clk);start_id=id;start_capture=1;cap_cycles=cycles;tick;start_capture=0;
  while(!cap_done&&!fault&&cycles-cap_cycles<2000)tick;
  cap_cycles=cycles-cap_cycles;
  if(fault||!cap_done||writes!=141||hw!=282||st!=3)$fatal(1,"capture completion: %0d %0d %0d %0d",fault,cap_done,writes,hw);
  for(integer i=0;i<141;i++)if(capture[i]!=={reqword(2*i+1),reqword(2*i)})$fatal(1,"capture word %0d",i);
  @(negedge clk);start_reply=1;pub_cycles=cycles;tick;start_reply=0;
  while(!published&&!fault&&cycles-pub_cycles<2000)tick;
  pub_cycles=cycles-pub_cycles;
  if(!published||fault||st!=5||hw!=62)$fatal(1,"publish completion");
  for(integer i=0;i<62;i++)guest_read(rspword(i));guest_cmd(3);if(st!=0)$fatal(1,"guest ACK");
  repeat(2)tick;writes=0;
  prepare;@(negedge clk);start_id=id;start_capture=1;tick;start_capture=0;
  while(writes<20&&!fault)tick;
  @(negedge clk);live=0;tick;
  repeat(3)tick;if(!fault||!revoke||cap_done||published||armed||!fenced||writes>21)$fatal(1,"loss fences");
  @(negedge clk);clear=1;tick;clear=0;if(fault||cap_done||published)$fatal(1,"clear after proven external stop");
  // Wrong request identity must not CLAIM any real request.
  @(negedge clk);live=1;lease=lease+1;arm=1;tick;arm=0;writes=0;
  if(!armed)$fatal(1,"fresh lease");prepare;
  @(negedge clk);start_id=id+1;start_capture=1;tick;start_capture=0;
  repeat(3)tick;if(!fault||armed||writes!=0||st!=0)$fatal(1,"foreign start id");
  @(negedge clk);clear=1;tick;clear=0;
  // A malformed synchronous response-buffer index may not publish.
  @(negedge clk);lease=lease+1;arm=1;tick;arm=0;prepare;
  @(negedge clk);start_id=id;start_capture=1;tick;start_capture=0;
  while(!cap_done&&!fault)tick;
  if(!cap_done||writes!=141)$fatal(1,"second capture");
  @(negedge clk);bad_index=1;start_reply=1;tick;start_reply=0;
  repeat(8)tick;if(!fault||armed||published||!fenced)$fatal(1,"bad reply memory index");
  $display("PASS autonomous capture clocks=%0d response clocks=%0d; partial owner loss, wrong ID and bad response index fenced",cap_cycles,pub_cycles);$finish;
 end
endmodule
