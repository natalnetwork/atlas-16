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
   end
  end else if(n!=-1)$fatal(1,"malformed trace %0d",n);
 end
 $fclose(fd);chk(role_count==expected_roles&&delivered_count==expected_delivered,"exact capture and delivery counts");
 $display("PASS %0d actual linked native/RTL mailbox trace events, %0d witness checks",lines,checks);$finish;
 end
endmodule
