`timescale 1ns/1ps
// Distinct ATB2 crossed relative bus -> ATO2 -> actual eight-page CPU.
// Standalone offline binding; no production top or physical map.
module tb_atlas_overlay_register_cdc_v2 #(parameter integer H_HALF=7, D_HALF=11);
 logic clk=0,h_clk=0,h_run=1;always #(D_HALF) clk=~clk;always #(H_HALF) if(h_run)h_clk=~h_clk;
 logic rst=1,reset=1,lease_request=0,avs_read=0,avs_write=0,allow_core=1;
 wire lease_valid,h_protocol_fault,h_armed,h_drained,d_drained,d_session_ready;
 logic [5:0] avs_address=0;logic [3:0] avs_byteenable=15;logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;wire avs_waitrequest;
 wire req_valid,req_ready,rsp_valid,rsp_ready,core_req_ready;
 wire [3:0] req_opcode,rsp_code,phase;
 wire [31:0] req_epoch,req_sequence,rsp_epoch,rsp_sequence,capability,current_epoch,next_sequence;
 wire [3:0] req_pages,published_pages;
 wire [16:0] req_address,written_words,verified_words;
 wire [15:0] req_word,rsp_word;
 wire [31:0] retires,bank_switches,irq_entries,irq_returns;
 wire [15:0] signature0,signature1,signature2,signature_done;wire overlay_trap;
 wire [255:0] req_digest,verified_digest;
 wire host_hold,image_ready,cpu_blocked,load_active,verify_pending,loader_fault;
 wire [31:0] core_capability;logic wrong_profile=0;
 assign capability=wrong_profile?32'h41544f31:core_capability;
 assign req_ready=core_req_ready&&allow_core;
 wire[5:0] d_address;wire d_read,d_write;
 wire[3:0] d_be;wire[31:0] d_wdata,d_rdata;wire direct_wait;
 logic stall_seen=0;
 wire stall=(d_read||d_write)&&!stall_seen;
 always @(posedge clk)begin
   if(reset||!(d_read||d_write))stall_seen<=0;
   else stall_seen<=stall;
 end
 atlas_overlay_register_cdc cdc(
   .h_clk(h_clk),.d_clk(clk),.reset(reset),.lease_request(lease_request),
   .h_avs_address(avs_address),.h_avs_read(avs_read),.h_avs_write(avs_write),
   .h_avs_byteenable(avs_byteenable),.h_avs_writedata(avs_writedata),
   .h_avs_readdata(avs_readdata),.h_avs_waitrequest(avs_waitrequest),
   .h_protocol_fault(h_protocol_fault),.h_armed(h_armed),.h_drained(h_drained),
   .d_drained(d_drained),.d_session_ready(d_session_ready),.target_lease_valid(lease_valid),
   .d_avs_address(d_address),.d_avs_read(d_read),.d_avs_write(d_write),
   .d_avs_byteenable(d_be),.d_avs_writedata(d_wdata),.d_avs_readdata(d_rdata),
   .d_avs_waitrequest(stall||direct_wait));
 atlas_overlay_register_bridge_v2 bridge(
   .avs_address(d_address),.avs_read(d_read&&!stall),.avs_write(d_write&&!stall),
   .avs_byteenable(d_be),.avs_writedata(d_wdata),.avs_readdata(d_rdata),
   .avs_waitrequest(direct_wait),.*);
 // The original, independently tested native CPU/ATO2 slice is unchanged.
 atlas_overlay2_cosim_top native_top(.reset(rst),.lease_valid(lease_valid),
   .req_valid(req_valid&&allow_core),.req_ready(core_req_ready),.capability(core_capability),.*);
 localparam logic[31:0] GO=32'h474f2121,CLR=32'h434c5221,ACK=32'h41434b21;
 integer checks=0,transactions=0,cycles=0,bus_reads=0,bus_writes=0;
 logic [255:0] pin;
 logic [15:0] expected[0:90111];string image_path;
 integer accepted=0,acked=0,retired_before=0;
 logic [31:0] v,x,epoch,seq,old_epoch;
 function automatic logic [15:0] pattern(input integer i);pattern=expected[i];endfunction
 task tick;@(posedge clk);#1;endtask
 task ck(input logic yes,input string msg);
   if(yes!==1'b1)$fatal(1,"%s phase=%0d epoch=%0d seq=%0d written=%0d verified=%0d",msg,phase,current_epoch,next_sequence,written_words,verified_words);else checks++;
 endtask
 task host_complete(output logic[31:0] value);
   integer n;
   begin
     n=0;
     @(posedge h_clk);
     while(avs_waitrequest&&n<200)begin @(posedge h_clk);n++;end
     ck(!avs_waitrequest&&!h_protocol_fault,"exact host-side completion");
     value=avs_readdata;
     @(negedge h_clk);avs_read=0;avs_write=0;avs_byteenable=15;
   end
 endtask
 task wr(input logic[5:0] address,input logic[31:0] d,input logic[3:0] be=15);
   logic[31:0] unused;
   begin @(negedge h_clk);avs_address=address;avs_writedata=d;avs_byteenable=be;avs_write=1;avs_read=0;
     host_complete(unused);bus_writes++;
   end
 endtask
 task rd(input logic[5:0] address,output logic[31:0] value);
   begin @(negedge h_clk);avs_address=address;avs_read=1;avs_write=0;avs_byteenable=15;
     host_complete(value);bus_reads++;
   end
 endtask
 task grant;
   begin @(negedge clk);lease_request=1;
     repeat(20)tick();ck(lease_valid&&d_session_ready,"trusted fresh lease");
   end
 endtask
 task cycle_reset;
   begin @(negedge clk);lease_request=0;reset=1;repeat(5)tick();
     @(negedge clk);reset=0;repeat(20)tick();ck(d_session_ready&&!lease_valid,"fresh idle transport and no lease");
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

 integer target_reads=0,target_writes=0,stalled_cycles=0;
 integer reads0,writes0,devreads0,devwrites0;
 integer abort_phase=0,abort_base=0,abandoned_reset_writes=0,abandoned_fault_writes=0,abandoned_running_reads=0;
 // Independent exact payload audit: source and target counters have
 // separate clocks, and the request mailbox permits only one outstanding
 // source capture. Compare the canonical full 44-bit access, not just
 // the counts or the eventual typed operation.
 logic audit=0;logic [43:0] audit_payload;
 integer audit_source=0,audit_target=0;
 always @(posedge h_clk)begin
   if(audit&&cdc.h_req_valid&&cdc.h_req_ready)begin
     ck(audit_source==audit_target,"no overlapping source access");
     audit_payload={avs_address,avs_read,avs_write,avs_byteenable,avs_write?avs_writedata:32'b0};
     audit_source++;
   end
 end
 logic last_stall=0;logic[43:0] last_access=0;
 always @(posedge clk)begin cycles++;
   if(req_valid&&req_ready)accepted++;
   if(rsp_valid&&rsp_ready)acked++;
   if(last_stall&&d_session_ready&&!reset)ck({d_address,d_read,d_write,d_be,d_wdata}==last_access,"stable target payload across waitrequest");
   last_stall=(d_read||d_write)&&stall&&!reset;
   last_access={d_address,d_read,d_write,d_be,d_wdata};
   if((d_read||d_write)&&stall)stalled_cycles++;
   if(d_read&&!stall)target_reads++;if(d_write&&!stall)target_writes++;
   if(abort_phase==1&&(d_read||d_write)&&!stall)ck(0,"reset-aborted strobe reached target");
   if(abort_phase==2&&(d_read||d_write)&&!stall)
     ck(d_write&&!d_read&&d_address==16&&d_be==15&&d_wdata==1,"only original abandoned access can reach target");
   if(abort_phase==3&&(d_read||d_write)&&!stall)ck(0,"running reset-aborted read reached target");
   if(audit&&(d_read||d_write)&&!stall&&!direct_wait)begin
     ck(audit_source==audit_target+1&&{d_address,d_read,d_write,d_be,d_wdata}===audit_payload,"exact 44-bit payload at destination acceptance");
     audit_target++;
   end
   if(!rst&&!cpu_blocked)ck(lease_valid&&phase==5&&image_ready&&!load_active,"never runs before matching RUN ack");
 end
 initial begin
   if(!$value$plusargs("PIN=%h",pin)||!$value$plusargs("IMAGE=%s",image_path))$fatal;
   $readmemh(image_path,expected);
   repeat(5)tick();@(negedge clk);rst=0;reset=0;
   repeat(20)tick();ck(d_session_ready&&!lease_valid&&h_armed,"fresh reset no implicit lease");
   rd(0,v);ck(v==32'h41544232,"relative capability through CDC");
   rd(2,v);ck(v==32'h41544f32,"actual ATO2 capability through CDC");
   // Back-to-back master reads without an idle cycle in between.
   @(negedge h_clk);avs_address=0;avs_read=1;
   @(posedge h_clk);while(avs_waitrequest)@(posedge h_clk);
   ck(avs_readdata==32'h41544232,"first continuous bus access");bus_reads++;
   @(negedge h_clk);avs_address=2;
   host_complete(v);bus_reads++;ck(v==32'h41544f32,"next contiguous access distinct");
   @(negedge h_clk);avs_address=0;avs_read=1;avs_byteenable=4'b0011;
   host_complete(v);bus_reads++;ck(v==0,"partial read cannot return privileged fields");
   rd(1,v);ck(!v[0]&&v[5],"status readable before lease");
   // Old host armed register must not become fresh proof if that clock
   // remains stopped for an entire coordinated reset episode.
   @(negedge h_clk);h_run=0;
   @(negedge clk);reset=1;lease_request=0;repeat(5)tick();
   @(negedge clk);reset=0;repeat(20)tick();
   @(negedge clk);lease_request=1;repeat(20)tick();
   ck(!d_session_ready&&!lease_valid,"stopped host clock cannot reactivate stale armed level");
   @(negedge clk);lease_request=0;h_run=1;repeat(20)tick();
   ck(d_session_ready&&h_armed&&!lease_valid,"stopped host recovers only after fresh local reset and idle");

   // An old high lease request held across reset is not a fresh grant.
   @(negedge clk);lease_request=1;reset=1;repeat(5)tick();
   @(negedge clk);reset=0;repeat(20)tick();
   ck(d_session_ready&&!lease_valid,"held pre-reset grant cannot reactivate");
   @(negedge clk);lease_request=0;repeat(3)tick();
   grant();rd(1,v);ck(v[0]&&v[4]&&v[5]&&!v[6],"initial trusted held profile");
   wr(16,1,4'b0011);rd(14,v);ck(v==0,"partial writes cannot stage");
   wr(28,GO);rd(1,v);ck(v[3]&&!v[1]&&!v[2],"incomplete submit error");
   wr(29,CLR);rd(1,v);ck(!v[3],"clear staging");
   // Wide profile fields cannot be folded into the narrow format.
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
   wr(36,0,4'b0011);rd(14,v);ck(v==0,"partial dedicated word cannot stage");wr(29,CLR);
   // Full staged HALT held back by actual valid/ready test fixture.
   rd(3,epoch);rd(4,seq);stage(1,0,epoch,seq,0,0,0);
   @(negedge clk);allow_core=0;
   wr(28,GO);repeat(4)tick();
   ck(req_valid&&req_epoch==epoch&&req_sequence==seq&&req_opcode==1,"request immutable under backpressure");
   wr(19,32'h10000);wr(36,32'hbeef);wr(28,GO);
   ck(req_valid&&req_opcode==1&&req_epoch==epoch&&req_address==0&&req_word==0&&cpu_blocked,"busy staging and duplicate GO cannot overwrite");
   @(negedge clk);allow_core=1;response(epoch+1,seq,0,0,1);
   ck(phase==0&&current_epoch==epoch+1&&!image_ready,"HALT epoch");
   // Dual read/write reaches bridge once and is rejected, not a valid write.
   @(negedge h_clk);avs_address=16;avs_writedata=1;avs_read=1;avs_write=1;
   host_complete(v);bus_reads++;bus_writes++;
   ck(v==0,"dual request read zero");rd(14,v);ck(v==0,"dual write no stage");
   wr(29,CLR);
   // Held bus data cannot replay after a coordinated reset.
   @(negedge h_clk);abort_phase=1;abort_base=target_writes;avs_address=16;avs_write=1;avs_writedata=1;
   @(posedge h_clk);#1;reset=1;lease_request=0;
   repeat(5)tick();@(negedge clk);reset=0;
   repeat(20)tick();ck(!h_armed&&!d_session_ready&&!lease_valid&&avs_waitrequest,"stale held strobe blocked after reset");
   @(negedge h_clk);avs_write=0;
   repeat(20)tick();ck(h_armed&&d_session_ready&&!lease_valid,"fresh idle re-arms transport");
   abandoned_reset_writes=target_writes-abort_base;ck(abandoned_reset_writes==0,"reset-aborted write never reached target");abort_phase=0;
   rd(14,v);ck(v==0,"stale request never staged");
   grant();
   // A bad master changes an in-flight bus request: latch fault, no response
   // may be presented for the replacement. Device revokes on synchronized fault.
   @(negedge h_clk);abort_phase=2;abort_base=target_writes;avs_address=16;avs_write=1;avs_writedata=1;
   @(posedge h_clk);@(negedge h_clk);avs_writedata=2;
   repeat(10)tick();ck(h_protocol_fault&&!lease_valid&&cpu_blocked&&avs_waitrequest,"protocol fault revokes and never acknowledges replacement");
   @(negedge h_clk);avs_write=0;repeat(3)tick();
   abandoned_fault_writes=target_writes-abort_base;ck(abandoned_fault_writes<=1&&bridge.stage_mask==0,"at most one original abandoned write, staging revoked");abort_phase=0;
   cycle_reset();grant();
   // Revoke a staged command, then prove a held grant cannot be reused.
   rd(3,epoch);rd(4,seq);stage(1,0,epoch,seq,0,0,0);
   @(negedge clk);lease_request=0;repeat(3)tick();rd(14,v);ck(v==0&&!lease_valid,"lease loss clears staging");
   @(negedge clk);lease_request=1;repeat(20)tick();ck(!lease_valid,"lease regrant requires coordinated fresh reset");
   cycle_reset();grant();
   command(1,0,0,0,0,0,0);
   command(2,9,0,0,pin,2,0);ck(phase==6&&cpu_blocked&&!image_ready,"invalid ninth page rejected");
   command(1,0,0,0,0,0,0);
   command(2,8,0,0,pin,0,0);command(3,0,17'd90112,0,0,2,0);
   ck(phase==6&&cpu_blocked&&!image_ready,"physical capacity boundary not wrapped");
   reads0=bus_reads;writes0=bus_writes;devreads0=target_reads;devwrites0=target_writes;
   audit=1;
   command(1,0,0,0,0,0,0);load_full();
   rd(3,epoch);rd(4,seq);stage(6,0,epoch,seq,0,0,0);wr(28,GO);await_reply();
   repeat(10)tick();ck(cpu_blocked&&phase==4&&retires==0,"RUN reply alone cannot retire");
   response(epoch,seq,0,0,1);
   ck(phase==5&&!cpu_blocked&&image_ready,"one exact RUN after explicit matching ACK");
   ck(bus_reads-reads0==target_reads-devreads0&&bus_writes-writes0==target_writes-devwrites0,
      "exact one target transfer per completed access across full image");
   ck(audit_source==audit_target&&audit_target==bus_reads-reads0+bus_writes-writes0,"exact audit count for first image");
   audit=0;
   repeat(1000)tick();
   ck(bank_switches==8&&signature0==255&&signature1==255&&signature2==0&&signature_done==0&&!overlay_trap&&retires>0,
      "actual native eight-bank program signatures");
   $display("native signatures retires=%0d switches=%0d masks=%0d/%0d",retires,bank_switches,signature0,signature1);
   // Staging after RUN does not cause a second release; revoke while host
   // read/write is in flight, then query actual held/unpublished state.
   @(negedge h_clk);abort_phase=3;abort_base=target_reads;avs_address=1;avs_read=1;
   @(posedge h_clk);#1;reset=1;lease_request=0;
   repeat(5)tick();ck(cpu_blocked&&!image_ready&&!lease_valid,"reset revokes running image");
   @(negedge h_clk);avs_read=0;
   @(negedge clk);reset=0;repeat(20)tick();abandoned_running_reads=target_reads-abort_base;ck(abandoned_running_reads==0,"running reset-aborted read never reached target");abort_phase=0;
   rd(1,v);ck(!v[0]&&v[5]&&!v[6],"fresh host status held/unpublished");
   grant();
   retired_before=retires;audit=1;
   command(1,0,0,0,0,0,0);load_full();
   rd(3,epoch);rd(4,seq);stage(6,0,epoch,seq,0,0,0);wr(28,GO);await_reply();
   ck(retires==retired_before,"second full upload and RUN reply held CPU");
   wr(33,epoch);wr(34,seq);
   @(negedge h_clk);avs_address=35;avs_writedata=ACK;avs_write=1;avs_read=0;
   fork
     begin host_complete(v);bus_writes++;end
     begin
       wait(d_write&&d_address==35&&!stall);
       @(negedge clk);lease_request=0;#1;
       ck(!rsp_ready&&host_hold&&cpu_blocked,"lease loss overrides exact CDC-arrived RUN ACK");
     end
   join
   repeat(4)tick();rd(1,v);ck(!v[0]&&!v[1]&&!v[2]&&v[5]&&!v[6],"RUN never released across destination-side lease loss");
   ck(retires==retired_before,"no actual native retirement on revoked matching ACK");
   ck(audit_source==audit_target,"all received access payloads match across both images");audit=0;
   cycle_reset();rd(14,v);ck(v==0&&cpu_blocked,"fresh reset flushed final staging");
   ck(accepted==transactions+1&&acked==transactions,"exactly one accepted but revoked RUN, no duplicate consumption");
   $display("exact payload audit: %0d source/%0d target",audit_source,audit_target);
   $display("final correspondence host %0d/%0d device %0d/%0d stalls %0d",bus_reads,bus_writes,target_reads,target_writes,stalled_cycles);
   ck(stalled_cycles>100&&target_reads==bus_reads&&target_writes==bus_writes+abandoned_fault_writes,
      "exact full correspondence including original unacknowledged effect");
   $display("abandoned accesses reset-write=%0d malformed-original-write=%0d running-reset-read=%0d",abandoned_reset_writes,abandoned_fault_writes,abandoned_running_reads);
   $display("PASS ATB2 async native register path %0d checks, %0d typed replies, %0d host reads/%0d writes, %0d target reads/%0d writes, %0d stalled cycles, %0d device cycles",checks,transactions,bus_reads,bus_writes,target_reads,target_writes,stalled_cycles,cycles);
   $finish;
 end
 initial begin #(64'd30000000000);$fatal(1,"CDC regression timeout");end
endmodule
