`timescale 1ns/1ps
// Replays actual linked instruction-model retired events and sampled
// real RTL mailbox state; ROM/CPU-local owner binding is a fixture.
module tb_atlas_native_doc_wire_scope_trace;
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1;
 logic owner_live=1,grant_active=1,irq_context=0;logic [15:0] expected_owner=8;
 logic cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0,bank_owned=0;
 logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;logic [14:0] cpu_pc=0;logic [2:0] selected_page=3;
 logic mailbox_armed=1,mailbox_fenced=0,mailbox_submit_accepted=0,mailbox_ack_accepted=0;
 logic [2:0] mailbox_state=0;logic [8:0] mailbox_words=0;logic [31:0] mailbox_request_id=0;
 wire echo_scope,service_active;wire [2:0] scope;wire [31:0] native_version,delivered_request_id,witness_request_id;
 wire [15:0] native_owner,active_mode,active_bank,snapshot_owner,snapshot_mode,snapshot_bank,snapshot_length;
 wire marker,frozen,exclusive,scrubbed;
 atlas_native_doc_wire_scope dut(.*);
 always #5 clk=~clk;
 integer fd,n,lines=0,checks=0,role_count=0,delivered_count=0,expected_roles=4,expected_delivered=4;
 integer r,p,pg,w,q,ad,wd,rd,st,ww,id,arm,fence,sub,ack,expect_scope,expect_svc,expect_echo,ver,mode,bank,len;
 reg [4095:0] fname;
 task tick;begin @(posedge clk);#1;@(negedge clk);#1;end endtask
 task chk(input bit ok,input string what);begin
 if(ok!==1'b1)begin $display("FAIL trace line=%d pc=%d page=%d %s actual scope=%d wanted=%d svc=%b echo=%b bad=%b scrub=%b zero/read=%d/%d",
 lines,cpu_pc,selected_page,what,scope,expect_scope,service_active,echo_scope,dut.bad,dut.scrub_ok,dut.zero_count,dut.read_count);$fatal(1);end checks=checks+1;end endtask

`ifdef NATIVE_DOC_WITNESS_CDC
 // Actual scope outputs and exact real mailbox state from the trace are
 // the CPU-side witness. HPS live association is independently supplied
 // by a fixture, not derived as an authorization from the queried fields.
 logic h_clk=0;
 always #7 h_clk=~h_clk;
 localparam [63:0] BOOT=64'h1111222233334444,LEASE=64'h5555666677778888;
 logic h_live=0,h_valid=0,h_ready_reply=0;
 logic [31:0] h_id=0,h_nonce=0;
 wire h_ready,h_valid_reply,h_ok,h_drained,c_drained;
 wire [31:0] h_echo_nonce;
 wire [345:0] h_sample;
 integer coherent_queries=0;
 atlas_native_doc_witness_cdc coherent(
  .h_clk(h_clk),.c_clk(clk),.reset(reset),.h_grant_live(h_live),.h_boot(BOOT),.h_lease(LEASE),.h_owner(16'd8),.h_request_id(h_id),
  .h_req_valid(h_valid),.h_req_ready(h_ready),.query_boot(BOOT),.query_lease(LEASE),.query_owner(16'd8),
  .query_request_id(h_id),.query_nonce(h_nonce),.h_rsp_valid(h_valid_reply),.h_rsp_ready(h_ready_reply),
  .h_rsp_ok(h_ok),.h_rsp_nonce(h_echo_nonce),.h_rsp_sample(h_sample),.h_drained(h_drained),.c_drained(c_drained),
  .c_grant_live(grant_active&&owner_live),.c_mailbox_armed(mailbox_armed),.c_mailbox_fenced(mailbox_fenced),
  .c_boot(BOOT),.c_lease(LEASE),.c_owner(expected_owner),.c_native_owner(native_owner),
  .c_request_id(mailbox_request_id),.c_witness_request_id(witness_request_id),.c_version(native_version),
  .c_delivered_id(delivered_request_id),.c_state(mailbox_state),.c_scope(scope),.c_mode(active_mode),.c_bank(active_bank),
  .c_snapshot_owner(snapshot_owner),.c_snapshot_mode(snapshot_mode),.c_snapshot_bank(snapshot_bank),.c_length(snapshot_length),
  .c_marker(marker),.c_frozen(frozen),.c_exclusive(exclusive),.c_scrubbed(scrubbed)
 );
 task query_coherent;reg [345:0] expected;reg [3:0] expected_flags;integer timeout;begin
  // The retired trace is paused here; never replay a retirement edge.
  cpu_retire=0;cpu_mem_write=0;cpu_read_intent=0;mailbox_submit_accepted=0;mailbox_ack_accepted=0;
  // Check independent trace role/version and actual metadata in the
  // sampled HPS-domain response, not a reconstruction in the wrapper.
  expected_flags=expect_scope==1?4'b1110:expect_scope==2?4'b0011:expect_scope==3?4'b0001:{2'b00,exclusive,1'b1};
  expected={BOOT,LEASE,16'd8,id[31:0],ver[31:0],expect_scope[2:0],mode[15:0],bank[15:0],expected_flags,
   expect_scope==1?16'd8:16'd0,expect_scope==1?mode[15:0]:16'd0,expect_scope==1?bank[15:0]:16'd0,
   expect_scope==1?len[15:0]:16'd0,expect_scope==3?id[31:0]:32'd0,st[2:0]};
  @(negedge h_clk);#0.1;h_live=arm&&!fence;h_id=id;h_nonce=h_nonce+1;
  timeout=0;while(!h_ready&&timeout<100)begin @(negedge h_clk);#0.1;timeout=timeout+1;end
  chk(h_ready,"CDC witness ready");h_valid=1;@(posedge h_clk);#0.1;h_valid=0;
  timeout=0;while(!h_valid_reply&&timeout<100)begin @(negedge h_clk);#0.1;timeout=timeout+1;end
  chk(h_valid_reply&&h_echo_nonce==h_nonce,"CDC response identity");
  chk(h_ok==(expect_scope!=0),"CDC exact native scope authority");
  chk(h_sample==(expect_scope!=0?expected:346'd0),"CDC exact coherent native witness");
  @(negedge h_clk);#0.1;h_ready_reply=1;@(posedge h_clk);#0.1;h_ready_reply=0;
  coherent_queries=coherent_queries+1;
  @(negedge clk);#1;
 end endtask
`endif
 initial begin
 if(!$value$plusargs("trace=%s",fname))$fatal(1,"trace required");fd=$fopen(fname,"r");if(!fd)$fatal(1,"trace open");
 if($value$plusargs("roles=%d",expected_roles))begin end
 if($value$plusargs("deliveries=%d",expected_delivered))begin end
 tick;reset=0;
 while(!$feof(fd))begin
  n=$fscanf(fd,"%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d\n",r,p,pg,w,q,ad,wd,rd,st,ww,id,arm,fence,sub,ack,expect_scope,expect_svc,expect_echo,ver,mode,bank,len);
  if(n==22)begin
   lines=lines+1;cpu_retire=r;cpu_pc=p;selected_page=pg;cpu_mem_write=w;cpu_read_intent=q;cpu_addr=ad;cpu_wdata=wd;cpu_rdata=rd;
   mailbox_state=st;mailbox_words=ww;mailbox_request_id=id;mailbox_armed=arm;mailbox_fenced=fence;mailbox_submit_accepted=sub;mailbox_ack_accepted=ack;
   #1;
   if(expect_svc>=0)chk(service_active==expect_svc,"pre-retire native MMIO scope");
   if(expect_echo>=0)chk(echo_scope==expect_echo,"pre-retire echo scope");
   tick;
   if(expect_scope>=0)begin
    chk(scope==expect_scope,"post-retire role");
    if(expect_scope!=0)begin
     chk(native_version==ver&&native_owner==8&&active_mode==mode&&active_bank==bank&&witness_request_id==id&&id!=0,"exact native metadata");
     if(expect_scope==1)begin chk(marker&&frozen&&exclusive&&!scrubbed&&snapshot_owner==8&&snapshot_mode==mode&&snapshot_bank==bank&&snapshot_length==len,"capture metadata");role_count=role_count+1;end
     if(expect_scope==2||expect_scope==4)chk(scrubbed&&!marker&&!frozen&&snapshot_owner==0&&snapshot_length==0&&delivered_request_id==0,"released or draining metadata");
     if(expect_scope==3)begin chk(!exclusive&&scrubbed&&delivered_request_id==id&&id!=0,"retained delivered metadata");delivered_count=delivered_count+1;end
    end
`ifdef NATIVE_DOC_WITNESS_CDC
    query_coherent;
`endif
   end
  end else if(n!=-1)$fatal(1,"malformed trace %0d",n);
 end
 $fclose(fd);chk(role_count==expected_roles&&delivered_count==expected_delivered,"exact capture and delivery counts");
`ifdef NATIVE_DOC_WITNESS_CDC
 $display("PASS %0d actual linked native/RTL mailbox trace events, %0d witness checks, %0d coherent queries",lines,checks,coherent_queries);
`else
 $display("PASS %0d actual linked native/RTL mailbox trace events, %0d witness checks",lines,checks);
`endif
 $finish;
 end
endmodule
