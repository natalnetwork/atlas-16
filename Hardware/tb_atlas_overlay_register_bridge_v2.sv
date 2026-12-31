`timescale 1ns/1ps
// Relative wide slave -> typed ATO2 -> actual overlay store. No physical map.
module tb_atlas_overlay_register_bridge_v2;
 logic clk=0;always #10 clk=~clk;
 logic rst=1,lease_valid=0,avs_read=0,avs_write=0,allow_core=1;
 logic [5:0] avs_address=0;logic [3:0] avs_byteenable=15;logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;wire avs_waitrequest;
 wire req_valid,req_ready,rsp_valid,rsp_ready,core_req_ready;
 wire [3:0] req_opcode,rsp_code,phase;
 wire [31:0] req_epoch,req_sequence,rsp_epoch,rsp_sequence,capability,current_epoch,next_sequence;
 wire [3:0] req_pages,load_pages,published_pages;
 wire [16:0] req_address,load_addr,written_words,verified_words;
 wire [15:0] req_word,rsp_word,load_data,verified_read_data;
 wire [255:0] req_digest,verified_digest;
 wire host_hold,image_ready,cpu_blocked,load_active,verify_pending,loader_fault;
 wire [4:0] load_cmd;
 assign req_ready=core_req_ready&&allow_core;
 logic wrong_profile=0;
 wire [31:0] core_capability;
 assign capability=wrong_profile?32'h41544f31:core_capability;
 atlas_overlay_register_bridge_v2 bridge(.*);
 atlas_overlay_transport #(.MAX_PAGES(8)) transport(.clk(clk),.rst(rst),.lease_valid(lease_valid),
   .req_valid(req_valid&&allow_core),.req_ready(core_req_ready),.req_opcode(req_opcode),
   .req_epoch(req_epoch),.req_sequence(req_sequence),.req_pages(req_pages),.req_address(req_address),.req_word(req_word),.req_digest(req_digest),
   .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_epoch(rsp_epoch),.rsp_sequence(rsp_sequence),.rsp_code(rsp_code),.rsp_word(rsp_word),
   .capability(core_capability),.current_epoch(current_epoch),.next_sequence(next_sequence),.phase(phase),.verified_digest(verified_digest),
   .host_hold(host_hold),.load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
   .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
   .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),.published_pages(published_pages));
 logic [14:0] pc=0;wire [15:0] instruction;
 logic selector_write=0;logic [15:0] selector_wdata=0;wire [2:0] selected_page;wire selector_fault;
 atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),.host_hold(host_hold),
   .load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(cpu_blocked),
   .load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),.written_words(written_words),
   .verified_words(verified_words),.verified_read_data(verified_read_data),.published_pages(published_pages),.pc(pc),.instruction(instruction),
   .selector_write(selector_write),.selector_wdata(selector_wdata),.selector_rdata(),.selected_page(selected_page),.selector_fault(selector_fault),.irq_context_valid(1'b0),
   .irq_request(1'b0),.irq_vector(15'b0),.irq_forward(),.irq_fault());
 localparam logic[31:0] GO=32'h474f2121,CLR=32'h434c5221,ACK=32'h41434b21;
 integer checks=0,transactions=0,cycles=0,bus_reads=0,bus_writes=0,accepted=0,acked=0;
 logic [255:0] pin;
 logic [31:0] v,x,epoch,seq,old_epoch;
 function automatic logic [15:0] pattern(input integer i);pattern=16'((i*73)^32'h4a11^(i>>3));endfunction
 task tick;@(posedge clk);#1;endtask
 task ck(input logic yes,input string msg);
   if(yes!==1'b1)$fatal(1,"%s phase=%0d epoch=%0d seq=%0d written=%0d verified=%0d",msg,phase,current_epoch,next_sequence,written_words,verified_words);else checks++;
 endtask
 task wr(input logic[5:0] address,input logic[31:0] d,input logic[3:0] be=15);
   begin @(negedge clk);avs_address=address;avs_writedata=d;avs_byteenable=be;avs_write=1;avs_read=0;
     tick();ck(!avs_waitrequest,"relative write accepted");bus_writes++;
     @(negedge clk);avs_write=0;avs_byteenable=15;
   end
 endtask
 task rd(input logic[5:0] address,output logic[31:0] value);
   begin @(negedge clk);avs_address=address;avs_read=1;avs_write=0;avs_byteenable=15;#1;
     value=avs_readdata;tick();ck(!avs_waitrequest,"relative read accepted");bus_reads++;
     @(negedge clk);avs_read=0;
   end
 endtask
 task stage(input logic[3:0] op,input logic[3:0] pages,input logic[31:0] e,s,input logic[16:0] address,input logic[15:0] w,input logic[255:0] digest);
   begin
     wr(16,{24'b0,pages,op});wr(17,e);wr(18,s);wr(19,{15'b0,address});wr(36,{16'b0,w});
     for(integer i=0;i<8;i++)wr(6'(20+i),digest[255-32*i-:32]);
     rd(14,v);ck(v==32'h1fff,"all thirteen staging fields explicit");
   end
 endtask
 task await_reply;
   integer n;
   begin
     n=0;rd(1,v);while(!v[2]&&n<400)begin rd(1,v);n++;end
     ck(v[2]&&v[1],"stable response available, outstanding");
   end
 endtask
 task response(input logic[31:0] e,s,input logic[3:0] code,input logic[15:0] w,input bit bad_ack=0);
   begin
     await_reply();rd(30,v);ck(v==e,"response epoch");rd(31,v);ck(v==s,"response sequence");
     rd(32,v);ck(v=={w,12'b0,code},"response payload");
     if(bad_ack)begin
       wr(33,e^1);wr(34,s);wr(35,ACK);rd(1,v);
       ck(v[2]&&v[3]&&cpu_blocked,"wrong ack cannot consume reply or release CPU");
       rd(32,v);ck(v=={w,12'b0,code},"response stable after rejected ack");
     end
     wr(33,e);wr(34,s);wr(35,ACK);rd(1,v);
     ck(!v[2]&&!v[1]&&!v[3],"reply consumed exactly once, bus error recovered");transactions++;
   end
 endtask
 task command(input logic[3:0] op,input logic[3:0] pages,input logic[16:0] address,input logic[15:0] w,
      input logic[255:0] digest,input logic[3:0] code,input logic[15:0] echo,input bit bad_ack=0);
   logic[31:0] e,s;
   begin rd(3,e);rd(4,s);stage(op,pages,e,s,address,w,digest);wr(28,GO);
     response(op==1&&code==0?e+1:e,s,code,echo,bad_ack);
   end
 endtask
 task load_full;
 begin
   command(2,8,0,0,pin,0,0);ck(phase==1&&load_active,"begin exact eight pages");
   for(integer i=0;i<90112;i++)begin
     command(3,0,17'(i),pattern(i),0,0,0);
     ck(written_words==17'(i+1)&&cpu_blocked&&!image_ready,"exact register-staged write");
     if(i==65534||i==65535||i==90111)begin
       rd(5,v);ck(v==32'(i+1),"wide written boundary through register");
       rd(15,v);ck(v==0,"written count independent of verified");
     end
   end
   for(integer i=0;i<90112;i++)begin
     command(4,0,17'(i),pattern(i),0,0,pattern(i));
     ck(verified_words==17'(i+1)&&cpu_blocked&&!image_ready,"exact actual readback");
     if(i==65534||i==65535||i==90111)begin
       rd(15,v);ck(v==32'(i+1),"wide verified boundary through register");
       rd(5,v);ck(v==90112,"verified count independent of written");
     end
   end
   ck(phase==3&&verified_digest==pin,"independent pinned SHA over register path");
   for(integer i=0;i<8;i++)begin rd(6'(6+i),v);ck(v==pin[255-32*i-:32],"digest words network order");end
   rd(5,v);ck(v==90112,"exact wide written count");rd(15,v);ck(v==90112,"exact wide verified count");
   rd(1,v);ck(v[16:13]==0,"no published pages before COMMIT");
   command(5,0,0,0,0,0,0);ck(phase==4&&image_ready&&cpu_blocked&&published_pages==8,"publish but held");rd(1,v);ck(v[16:13]==8&&!v[17],"all 8 pages visible, no fault");
 end
 endtask

 always @(posedge clk)begin cycles++;
   if(req_valid&&req_ready)accepted++;
   if(rsp_valid&&rsp_ready)acked++;
   if(!rst&&!cpu_blocked)ck(lease_valid&&phase==5&&image_ready&&!load_active,"never runs before matching RUN ack");
 end
`ifdef ATLAS_KIO_CAP_STREAM
 // Actual ATB2/ATO2 relative bus for the separate protected transport
 // test only; lease is mirrored from the independently simulated guard.
 integer stream_op,stream_word,stream_rc;
 logic [31:0] stream_data,stream_reply;
 initial begin
   repeat(3)tick();@(negedge clk);rst=0;repeat(2)tick();
   $display("READY");$fflush();
   stream_rc=$fscanf(32'h80000000,"%d %d %h",stream_op,stream_word,stream_data);
   while(stream_rc==3)begin
     stream_reply=0;
     if(stream_op==1&&stream_word>=0&&stream_word<64)rd(6'(stream_word),stream_reply);
     else if(stream_op==2&&stream_word>=0&&stream_word<64)wr(6'(stream_word),stream_data);
     else if(stream_op==3)begin @(negedge clk);lease_valid=stream_data[0];repeat(3)tick();end
     else $fatal(1,"invalid ATB2 test fixture operation");
     $display("R %08x",stream_reply);$fflush();
     stream_rc=$fscanf(32'h80000000,"%d %d %h",stream_op,stream_word,stream_data);
   end
   $finish;
 end
`else
 initial begin
   if(!$value$plusargs("PIN=%h",pin))$fatal;
   repeat(3)tick();@(negedge clk);rst=0;lease_valid=1;repeat(2)tick();
   rd(0,v);ck(v==32'h41544232,"ATB2 relative capability");rd(2,v);ck(v==32'h41544f32,"real ATO2 capability");
   rd(1,v);ck(v[0]&&v[4]&&v[5]&&!v[6],"initial trusted held profile");
   wr(16,1,4'b0011);rd(14,v);ck(v==0,"partial writes cannot stage");wr(28,GO);rd(1,v);ck(v[3]&&!v[1]&&!v[2],"incomplete submit denied");
   wr(29,CLR);rd(1,v);ck(!v[3],"clear only local staging");
   // Wrong ATO capability cannot confer a valid lease or send commands.
   @(negedge clk);wrong_profile=1;tick();rd(0,v);ck(v==32'h41544232,"distinct ATB2 identity");rd(2,v);ck(v==32'h41544f31,"wrong actual protocol observable");
   wr(16,1);wr(28,GO);rd(1,v);ck(!v[0]&&!v[1]&&!req_valid&&cpu_blocked,"wrong typed profile cannot submit");
   @(negedge clk);wrong_profile=0;repeat(2)tick();
   wr(16,32'h100);rd(14,v);ck(v==0,"reserved CTL bit rejected");wr(29,CLR);
   wr(19,32'h20000);rd(14,v);ck(v==0,"address above 17-bit rejected");wr(29,CLR);
   wr(36,32'h10000);rd(14,v);ck(v==0,"word reserved bits rejected");wr(29,CLR);
   rd(3,epoch);rd(4,seq);wr(16,1);wr(17,epoch);wr(18,seq);wr(19,0);
   for(integer i=0;i<8;i++)wr(6'(20+i),0);
   rd(14,v);ck(v==32'hfff,"missing dedicated word field");
   wr(28,GO);rd(1,v);ck(v[3]&&!v[1]&&!req_valid,"incomplete 13-field submit denied");wr(29,CLR);
   // Full staged HALT held back by real valid/ready test fixture.
   rd(3,epoch);rd(4,seq);stage(1,0,epoch,seq,0,0,0);
   @(negedge clk);allow_core=0;
   wr(28,GO);repeat(4)tick();
   ck(req_valid&&req_epoch==epoch&&req_sequence==seq&&req_opcode==1,"request immutable under backpressure");
   wr(16,6);wr(28,GO);ck(req_valid&&req_opcode==1&&req_epoch==epoch&&cpu_blocked,"busy staging and duplicate GO cannot overwrite");
   @(negedge clk);allow_core=1;response(epoch+1,seq,0,0,1);
   ck(phase==0&&current_epoch==epoch+1&&!image_ready,"HALT epoch");
   // Stage a stale BEGIN after a lease drop: hardware flushes all staging.
   rd(3,epoch);rd(4,seq);stage(2,8,epoch,seq,0,0,pin);old_epoch=epoch;
   @(negedge clk);lease_valid=0;repeat(3)tick();rd(14,v);ck(v==0&&!req_valid&&cpu_blocked,"lease clears unsent staging");
   @(negedge clk);lease_valid=1;repeat(2)tick();
   wr(28,GO);rd(1,v);ck(v[3]&&!v[1]&&current_epoch==old_epoch+1&&!load_active,"stale submit cannot reuse old staged payload");
   wr(29,CLR);stage(2,8,old_epoch,seq,0,0,pin);wr(28,GO);
   response(current_epoch,seq,1,0);ck(!load_active&&cpu_blocked,"stale typed identity ignored");
   command(1,0,0,0,0,0,0);
   command(2,9,0,0,pin,2,0);ck(phase==6&&cpu_blocked&&!image_ready,"invalid ninth page rejected");
   command(1,0,0,0,0,0,0);
   command(2,8,0,0,pin,0,0);command(3,0,17'd90112,pattern(90112),0,2,0);
   ck(phase==6&&cpu_blocked&&!image_ready,"physical capacity boundary not wrapped");
   command(1,0,0,0,0,0,0);
   load_full();
   rd(3,epoch);rd(4,seq);stage(6,0,epoch,seq,0,0,0);wr(28,GO);await_reply();
   repeat(15)tick();ck(cpu_blocked&&phase==4,"reading/timing out RUN does not acknowledge");
   rd(30,v);rd(31,v);rd(32,v);repeat(5)tick();ck(cpu_blocked,"reads cannot release");
   response(epoch,seq,0,0,1);
   ck(phase==5&&!cpu_blocked&&image_ready,"matching explicit ACK releases");
   @(negedge clk);pc=0;tick();ck(instruction==pattern(0),"actual first word");
   for(integer page=0;page<8;page++)begin
     @(negedge clk);pc=0;selector_write=1;selector_wdata=16'(page);tick();
     ck(selected_page==3'(page)&&!selector_fault,"eight actual native bank selectors");
     @(negedge clk);selector_write=0;pc=15'h6000;tick();ck(instruction==pattern(24576+8192*page),"actual first bank word");
     @(negedge clk);pc=15'h7fff;tick();ck(instruction==pattern(24576+8192*page+8191),"actual last bank word");
   end
   @(negedge clk);lease_valid=0;repeat(3)tick();rd(1,v);ck(!v[0]&&!v[1]&&!v[2]&&v[5]&&!v[6],"running image revoked by trusted lease");
   // Revoke an outstanding, backpressured request before it reaches ATO2.
   @(negedge clk);lease_valid=1;allow_core=0;repeat(2)tick();
   rd(3,epoch);rd(4,seq);stage(1,0,epoch,seq,0,0,0);wr(28,GO);
   ck(req_valid&&cpu_blocked,"pending wide request");
   // A mismatched underlying typed capability masks an unaccepted request.
   @(negedge clk);wrong_profile=1;#1;ck(!req_valid,"profile masks pending valid before edge");tick();
   @(negedge clk);wrong_profile=0;rd(14,v);ck(v==0&&!req_valid,"profile loss clears staging");
   rd(3,epoch);rd(4,seq);stage(1,0,epoch,seq,0,0,0);wr(28,GO);
   ck(req_valid&&cpu_blocked,"fresh pending wide request");
   @(negedge clk);lease_valid=0;#1;ck(!req_valid,"lease masks pending valid before edge");repeat(3)tick();
   @(negedge clk);lease_valid=1;allow_core=1;repeat(2)tick();rd(1,v);
   ck(!v[1]&&!v[2]&&cpu_blocked&&!image_ready,"pending request flushed across lease");
   command(1,0,0,0,0,0,0);load_full();
   rd(3,epoch);rd(4,seq);stage(6,0,epoch,seq,0,0,0);wr(28,GO);await_reply();
   wr(33,epoch);wr(34,seq);
   @(negedge clk);lease_valid=0;avs_write=1;avs_address=35;avs_writedata=ACK;#1;
   ck(!rsp_ready&&host_hold&&cpu_blocked,"lease overrides exact ACK combinationally");tick();
   @(negedge clk);avs_write=0;repeat(3)tick();rd(1,v);
   ck(!v[0]&&!v[1]&&!v[2]&&v[5]&&!v[6],"RUN never released across simultaneous lease loss");
   @(negedge clk);rst=1;tick();rd(14,v);ck(v==0&&cpu_blocked,"reset staging empty");
   ck(accepted==transactions+1&&acked==transactions,"exactly one accepted but revoked RUN, no duplicate consumption");
   $display("PASS ATB2 relative register bridge: %0d checks, %0d typed replies, %0d reads/%0d writes, %0d cycles",checks,transactions,bus_reads,bus_writes,cycles);$finish;
 end
`endif
endmodule
