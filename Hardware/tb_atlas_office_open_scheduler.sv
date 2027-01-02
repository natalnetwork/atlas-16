`timescale 1ns/1ps
// Source-only CPU-domain post-rearm admission unit; no physical MMIO.
module tb_atlas_office_open_scheduler;
 localparam READ_PC=1195,ENTRY_PC=22990,BASE=26345;
 logic clk=0;always #5 clk=~clk;
 logic reset=1,core_live=1,post_rearmed=1,gate_free=1,grant_live=1,dispatch_selected=1;
 logic closure=1,offer_valid=0,withdrawn=0,drained=0,delivered=0;
 logic [225:0] ctx,offer_ctx,delivery_ctx;
 logic [127:0] grant,offer_grant,delivery_grant;
 logic retire=0,ri=0,wi=0,irq=0;logic [14:0] pc=0;logic [2:0] page=0;logic [15:0] addr=0;
 wire ready,accepted,permit,entry,active,fault,revoke;wire[15:0] rd;
 atlas_office_open_scheduler #(.READ_PC(READ_PC),.ENTRY_PC(ENTRY_PC),.BASE(BASE),.WAIT_LIMIT(8)) dut(
  .clk(clk),.reset(reset),.core_live(core_live),.post_rearmed(post_rearmed),.gate_free(gate_free),
  .result_closed(closure),.grant_live(grant_live),.dispatch_selected(dispatch_selected),.live_context(ctx),.live_grant(grant),
  .offer_valid(offer_valid),.offer_context(offer_ctx),.offer_grant(offer_grant),.offer_ready(ready),.offer_accepted(accepted),
  .cpu_retire(retire),.cpu_ri(ri),.cpu_wi(wi),.irq_context(irq),.cpu_pc(pc),.cpu_page(page),.cpu_addr(addr),.cpu_rdata(rd),
  .entry_permit(permit),.entry_accepted(entry),.operation_active(active),.delivered(delivered),.delivery_context(delivery_ctx),.delivery_grant(delivery_grant),
  .withdrawn(withdrawn),.drained(drained),.fault(fault),.revoke_request(revoke));
 integer checks=0;
 task tick;begin @(negedge clk);#1;end endtask
 task ck(input bit x,input string s);begin if(x!==1'b1)$fatal(1,"%s phase=%d pc=%d fault=%b",s,dut.state,pc,fault);checks++;end endtask
 function automatic [225:0] id(input int serial,input int ticket,input bit bank,input bit save);
  id={64'd1,64'd88,16'd8,8'd2,8'd2,bank,save,32'(serial),32'(ticket)};
 endfunction
 function automatic [127:0] g(input int lease,input int ep,input int ver);g={64'(lease),32'(ep),32'(ver)};endfunction
 task fresh;begin
  reset=1;tick;reset=0;core_live=1;post_rearmed=1;gate_free=1;grant_live=1;dispatch_selected=1;closure=1;
  withdrawn=0;drained=0;delivered=0;offer_valid=0;retire=0;ri=0;wi=0;irq=0;pc=0;page=0;addr=0;
  ctx=id(1,1,0,0);offer_ctx=ctx;delivery_ctx=ctx;grant=g(1,1,1);offer_grant=grant;delivery_grant=grant;tick;
  ck(ready&&!fault&&!active&&rd==0,"fresh idle");
 end endtask
 task offer;begin offer_valid=1;#1;ck(ready,"idle accept boundary");tick;offer_valid=0;ck(accepted&&!fault&&!active,"exact offer accepted");end endtask
 task fetch(input integer p,input bit r,input bit w,input bit do_retire,input integer a,input integer pg);
 begin pc=p;ri=r;wi=w;retire=do_retire;addr=a;page=pg;#1;end endtask
 task claim;begin
  fetch(READ_PC,1,0,0,BASE,0);ck(rd==0,"stalled read cannot consume or report ready");tick;ck(!active&&!fault,"no stalled consumption");
  fetch(READ_PC,1,0,1,BASE,0);ck(rd==1,"exact protected retired read");tick;
  ck(rd==0&&!active&&!fault,"read consumed once");
  fetch(READ_PC+1,0,0,1,0,0);tick;ck(!fault&&!entry&&!active,"exact immediate branch address");
  fetch(READ_PC+2,0,0,1,0,0);tick;ck(!fault&&!entry&&!active,"exact immediate branch instruction");
  fetch(ENTRY_PC,0,0,1,0,0);ck(permit&&!active,"only exact entry permitted before retirement");tick;ck(entry&&active&&!fault,"exact entry retirement");retire=0;tick;ck(!entry&&active,"one entry pulse");
 end endtask
 task finish_job;begin
  ctx[65]=~ctx[65];gate_free=1;delivery_ctx=offer_ctx;delivery_grant=offer_grant;delivered=1;tick;delivered=0;
  ck(active&&!fault&&!ready,"delivery is not withdrawal");
  grant_live=0;withdrawn=1;drained=0;tick;ck(active&&!ready,"no reuse before drain");
  drained=1;tick;ck(!active&&!fault&&ready,"joint completion and drain");
 end endtask
 initial begin
  fresh;fetch(ENTRY_PC,0,0,1,0,0);tick;ck(!permit&&!entry&&!active&&!fault,"unclaimed entry not authorized");
  fetch(0,0,0,0,0,0);offer;claim;finish_job;
  // Same boot, monotone distinct serial/ticket/lease/epoch/version, bank toggled.
  ctx=id(2,2,1,0);offer_ctx=ctx;grant=g(2,2,2);offer_grant=grant;grant_live=1;withdrawn=0;drained=0;
  offer;claim;finish_job;
  ctx=id(2,2,0,0);offer_ctx=ctx;grant=g(3,3,3);offer_grant=grant;grant_live=1;withdrawn=0;drained=0;
  offer_valid=1;tick;ck(fault&&revoke&&!accepted&&!active,"spent serial/ticket rejected");
  fresh;ctx[64]=1;offer_ctx=ctx;offer_valid=1;tick;ck(fault&&revoke&&!accepted,"SAVE refused");
  fresh;offer_ctx[82]=~offer_ctx[82];offer_valid=1;tick;ck(fault&&!accepted,"wrong owner");
  fresh;offer_grant[31:0]=2;offer_valid=1;tick;ck(fault&&!accepted,"wrong version");
  fresh;post_rearmed=0;offer_valid=1;tick;ck(fault&&!accepted,"not actually rearmed");
  fresh;closure=0;offer_valid=1;tick;ck(fault&&!accepted,"result not closed");
  fresh;dispatch_selected=0;offer_valid=1;tick;ck(fault&&!accepted,"no C selected job");
  fresh;offer;fetch(READ_PC,1,0,1,BASE+1,0);ck(rd==0,"wrong address denied");tick;ck(!fault&&!entry,"wrong address no claim");
  fetch(READ_PC,1,0,1,BASE,1);ck(rd==0,"overlay page denied");tick;ck(!entry,"wrong page no claim");
  fresh;offer;fetch(READ_PC,1,1,1,BASE,0);ck(rd==0,"RMW denied");tick;ck(!entry,"RMW no claim");
  fresh;offer;irq=1;fetch(READ_PC,1,0,1,BASE,0);ck(rd==0,"IRQ denied");tick;ck(!entry,"interrupt no claim");
  fresh;offer;grant_live=0;tick;ck(fault&&revoke&&!entry,"loss before claim");
  fresh;offer;fetch(READ_PC,1,0,1,BASE,0);tick;fetch(READ_PC+2,0,0,1,0,0);tick;ck(fault&&!entry,"skip immediate A denied");
  fresh;offer;fetch(READ_PC,1,0,1,BASE,0);tick;fetch(READ_PC+1,0,0,1,0,0);tick;fetch(ENTRY_PC,0,0,1,0,0);tick;ck(fault&&!entry,"skip branch denied");
  fresh;offer;fetch(READ_PC,1,0,1,BASE,0);tick;grant_live=0;tick;ck(fault&&!entry,"loss during branch");
  fresh;offer;repeat(9)tick;ck(fault&&revoke&&!active,"bounded wait timeout");
  fresh;offer;claim;delivered=1;tick;ck(fault&&revoke,"unchanged native bank cannot deliver");
  fresh;offer;claim;ctx[65]=1;delivered=1;delivery_ctx[0]=~delivery_ctx[0];tick;ck(fault&&revoke,"wrong delivery identity");
  fresh;offer;claim;grant_live=0;tick;ck(fault&&revoke,"withdrawal before delivery");
  fresh;offer;claim;finish_job;ctx=id(1,2,1,0);offer_ctx=ctx;grant=g(2,2,2);offer_grant=grant;grant_live=1;withdrawn=0;drained=0;
  offer_valid=1;tick;ck(fault&&!accepted,"serial highwater independent of ticket");
  fresh;offer;claim;finish_job;ctx=id(2,1,1,0);offer_ctx=ctx;grant=g(2,2,2);offer_grant=grant;grant_live=1;withdrawn=0;drained=0;
  offer_valid=1;tick;ck(fault&&!accepted,"ticket highwater independent of serial");
  fresh;offer;claim;finish_job;ctx=id(2,2,1,0);offer_ctx=ctx;grant=g(1,2,2);offer_grant=grant;grant_live=1;withdrawn=0;drained=0;
  offer_valid=1;tick;ck(fault&&!accepted,"lease highwater");
  fresh;offer;claim;finish_job;ctx=id(2,2,1,0);offer_ctx=ctx;grant=g(2,1,2);offer_grant=grant;grant_live=1;withdrawn=0;drained=0;
  offer_valid=1;tick;ck(fault&&!accepted,"epoch highwater");
  fresh;offer;claim;finish_job;ctx=id(2,2,1,0);offer_ctx=ctx;grant=g(2,2,1);offer_grant=grant;grant_live=1;withdrawn=0;drained=0;
  offer_valid=1;tick;ck(fault&&!accepted,"version highwater");
  fresh;offer;claim;finish_job;ctx=id(2,2,1,0);ctx[97:82]=9;offer_ctx=ctx;grant=g(2,2,2);offer_grant=grant;grant_live=1;withdrawn=0;drained=0;
  offer_valid=1;tick;ck(fault&&!accepted,"new owner requires coordinated reset");
  fresh;ctx[73:66]=1;offer_ctx=ctx;offer_valid=1;tick;ck(fault&&!accepted,"text mode cannot use GUI scheduler");
  fresh;ctx[81:74]=4;offer_ctx=ctx;offer_valid=1;tick;ck(fault&&!accepted,"unsupported profile refused");
  fresh;offer;claim;ctx[97:82]=9;tick;ck(fault&&revoke,"owner loss during operation");
  fresh;offer;claim;ctx[65]=1;delivered=1;tick;delivered=0;grant=g(2,2,2);tick;ck(fault&&revoke,"grant changes before withdrawal");
  $display("PASS source-only exact scheduler handoff %0d checks",checks);$finish;
 end
endmodule
