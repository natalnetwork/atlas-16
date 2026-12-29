`timescale 1ns/1ps
// Tagged ingress gate with real packet_mmio, controlled exact reply peer.
module tb_ne2000_service_authority;
logic clk=0,rst=1;
wire ingress_fence,service_authorized;
always #5 clk=~clk;
logic [63:0] provisioned_lifetime=64'h1234567890abcdef;
logic [63:0] current_session=64'h200000009;
logic current_session_valid=1,external_fence=1,grant_valid=1;
logic [63:0] grant_lifetime=64'h1234567890abcdef,grant_expected_lease=0,grant_session=64'h200000009;
wire grant_ready,authority_fault,lease_exhausted;
wire [63:0] boot_lifetime,lease_token,authorized_session,last_lease;
atlas_ne2000_service_authority #(.LEASE_LIMIT(64'd5)) authority(.*);
logic req_valid=0,req_write=0;
logic [5:0] req_offset=0;logic [31:0] req_wdata=0;logic [3:0] req_byteenable=15;
logic [63:0] req_lifetime=0,req_lease=0,req_session=0;
wire req_ready,req_denied;
logic rsp_ready=0;logic [63:0] rsp_lifetime=0,rsp_lease=0,rsp_session=0;
wire rsp_valid,rsp_error;wire[31:0]rsp_rdata;
wire adapter_fence,gate_busy;
wire down_req_valid,down_req_write,down_req_ready,down_rsp_valid,down_rsp_error,down_rsp_ready;
wire [5:0] down_req_offset;wire [31:0] down_req_wdata,down_rsp_rdata;wire [3:0] down_req_byteenable;
atlas_ne2000_packet_ingress_gate gate(.*);
wire h_req_valid,h_rsp_ready;wire[182:0]h_req_payload;
logic held=0;logic[185:0]reply=0;wire h_req_ready=!held,h_rsp_valid=held,h_drained=!held;
atlas_ne2000_packet_mmio dut(.clk(clk),.rst(rst),.ingress_fence(adapter_fence),.service_authorized(service_authorized),
 .lease_token(lease_token),.authorized_session(authorized_session),.bus_req_valid(down_req_valid),.bus_req_ready(down_req_ready),
 .bus_req_write(down_req_write),.bus_req_offset(down_req_offset),.bus_req_wdata(down_req_wdata),.bus_req_byteenable(down_req_byteenable),
 .bus_rsp_valid(down_rsp_valid),.bus_rsp_ready(down_rsp_ready),.bus_rsp_error(down_rsp_error),.bus_rsp_rdata(down_rsp_rdata),
 .h_req_valid(h_req_valid),.h_req_ready(h_req_ready),.h_req_payload(h_req_payload),.h_rsp_valid(h_rsp_valid),.h_rsp_ready(h_rsp_ready),
 .h_rsp_payload(reply),.h_drained(h_drained));
integer checks=0,accepted=0,consumed=0,packets=0,acks=0;
`define CK(c) begin checks++;if(!(c))$fatal(1,"check failed line %0d",`__LINE__);end
always @(posedge clk)begin
 if(rst)begin held<=0;reply<=0;end
 else begin
  if(h_req_valid&&h_req_ready)begin held<=1;reply<={h_req_payload[182:32],1'b1,32'h1234abcd,2'b0};packets++;end
  if(h_rsp_valid&&h_rsp_ready)begin held<=0;acks++;end
  if(down_req_valid&&down_req_ready)accepted++;
  if(down_rsp_valid&&down_rsp_ready)consumed++;
 end
end
task tick;@(posedge clk);#1;endtask
task tags;
 req_lifetime=boot_lifetime;req_lease=lease_token;req_session=authorized_session;
 rsp_lifetime=boot_lifetime;rsp_lease=lease_token;rsp_session=authorized_session;
endtask
task begin_access(input bit wr,input[5:0]off,input[31:0]data);
 @(negedge clk);tags();req_valid=1;req_write=wr;req_offset=off;req_wdata=data;req_byteenable=15;rsp_ready=0;#1;
 `CK(req_ready&&!req_denied&&down_req_valid)
 tick();@(negedge clk);req_valid=0;#1;`CK(gate_busy&&rsp_valid&&down_rsp_valid)
endtask
task finish_access(input bit err,input[31:0]data);
 `CK(rsp_valid&&(rsp_error==err)&&(rsp_rdata===data))
 rsp_ready=1;#1;`CK(down_rsp_ready) tick();@(negedge clk);rsp_ready=0;#1;`CK(!gate_busy&&!rsp_valid)
 tick();
endtask
task do_access(input bit wr,input[5:0]off,input[31:0]data,input bit err,input[31:0]expected);
 begin_access(wr,off,data);finish_access(err,expected);
endtask

task low_arm;
 @(negedge clk);grant_valid=0;tick();
endtask
task matching_fields;
 grant_lifetime=provisioned_lifetime;grant_expected_lease=last_lease;grant_session=current_session;
endtask
task allocate(input[63:0] expected);
 low_arm();@(negedge clk);matching_fields();grant_valid=1;#1;
 `CK(grant_ready&&ingress_fence&&!service_authorized)
 tick();`CK(last_lease==expected&&lease_token==expected&&ingress_fence&&!service_authorized)
 tick();`CK(service_authorized&&!ingress_fence&&!adapter_fence)
 @(negedge clk);grant_valid=0;tick();
endtask
task refused_grant(input integer which);
 integer prior;
 low_arm();@(negedge clk);matching_fields();grant_valid=1;
 case(which)0:grant_lifetime^=64'h100000000;1:grant_expected_lease^=64'h100000000;2:grant_session^=64'h100000000;endcase
 prior=last_lease;#1;`CK(!grant_ready&&ingress_fence)
 tick();`CK(last_lease==prior&&!service_authorized)
 @(negedge clk);matching_fields();#1;`CK(!grant_ready) // held rejected attempt cannot turn into a grant
 tick();`CK(last_lease==prior)
 low_arm();
endtask
task fence_now;
 @(negedge clk);external_fence=1;#1;
 `CK(ingress_fence&&!service_authorized&&adapter_fence&&!down_req_valid&&!rsp_valid)
 tick();`CK(!gate_busy)
 @(negedge clk);external_fence=0;tick();`CK(ingress_fence&&!service_authorized)
endtask
reg [191:0] request;
integer prev;
initial begin
 repeat(3)tick();
 @(negedge clk);rst=0;external_fence=0;#1;
 `CK(ingress_fence&&!service_authorized&&!grant_ready&&last_lease==0)
 repeat(3)tick();`CK(last_lease==0&&!service_authorized&&!grant_ready)
 for(integer i=0;i<3;i++)refused_grant(i);
 allocate(1);
 `CK(boot_lifetime==64'h1234567890abcdef&&authorized_session==64'h200000009)
 do_access(0,0,0,0,32'h4e4f3031);
 // Held bus read is hidden combinationally by trusted fence and never consumed.
 begin_access(0,0,0);prev=consumed;external_fence=1;rsp_ready=1;#1;
 `CK(ingress_fence&&adapter_fence&&!service_authorized&&!rsp_valid&&!down_rsp_ready&&rsp_rdata==0)
 tick();`CK(consumed==prev&&!gate_busy&&last_lease==1)
 // Held grant during fence cannot allocate when fence is removed.
 @(negedge clk);matching_fields();grant_valid=1;rsp_ready=0;tick();
 @(negedge clk);external_fence=0;#1;`CK(!grant_ready&&!service_authorized)
 repeat(3)tick();`CK(last_lease==1&&!grant_ready&&ingress_fence)
 allocate(2);
 // Stale full lease tag cannot pass even under active replacement.
 @(negedge clk);tags();req_lease=1;req_valid=1;#1;`CK(req_denied&&!req_ready&&!down_req_valid)
 tick();@(negedge clk);req_valid=0;
 // An accepted true packet envelope remains after fence; replacement capture/ACK exactly once.
 request={9'b0,3'd7,authorized_session,64'h1122334455667788,4'd0,16'h1234,32'habcd1234};
 do_access(1,0,1,0,0);for(integer i=0;i<6;i++)do_access(1,6'h10+i,request[i*32+:32],0,0);
 do_access(1,0,2,0,0);repeat(4)tick();`CK(packets==1&&held&&acks==0)
 fence_now();`CK(held&&acks==0)
 allocate(3);
 do_access(1,0,3,0,0);do_access(0,6'h20,0,0,32'd26);
 for(integer i=0;i<6;i++)do_access(0,6'h21+i,0,0,request[i*32+:32]);
 for(integer i=0;i<6;i++)begin reg[191:0] padded;padded={6'b0,reply};do_access(0,6'h27+i,0,0,padded[i*32+:32]);end
 do_access(1,0,4,0,0);for(integer i=0;i<6;i++)do_access(1,6'h10+i,request[i*32+:32],0,0);
 do_access(1,0,5,0,0);`CK(acks==1&&!held&&packets==1)
 // Source validity withdrawal is immediate, no new lease implicitly minted.
 @(negedge clk);current_session_valid=0;#1;`CK(ingress_fence&&!service_authorized&&adapter_fence)
 tick();@(negedge clk);current_session_valid=1;repeat(2)tick();`CK(ingress_fence&&last_lease==3)
 allocate(4);
 // Session change cannot be hidden behind a held request.
 @(negedge clk);current_session++;tags();req_valid=1;#1;
 `CK(ingress_fence&&!service_authorized&&req_denied&&!down_req_valid)
 tick();@(negedge clk);req_valid=0;tick();`CK(last_lease==4&&!service_authorized)
 allocate(5);
 `CK(lease_exhausted&&service_authorized&&last_lease==5)
 do_access(0,0,0,0,32'h4e4f3031);
 fence_now();low_arm();@(negedge clk);matching_fields();grant_valid=1;#1;`CK(!grant_ready&&lease_exhausted)
 repeat(2)tick();`CK(last_lease==5&&!service_authorized)
 // Regression while inactive is a sticky fault even without an attempted grant.
 @(negedge clk);current_session--;#1;`CK(authority_fault&&ingress_fence)
 tick();@(negedge clk);current_session++;repeat(2)tick();`CK(authority_fault&&!grant_ready)
 // New coordinated boot may allocate; lifetime mismatch cannot be cleared with old value.
 @(negedge clk);rst=1;provisioned_lifetime++;external_fence=1;grant_valid=0;repeat(2)tick();
 @(negedge clk);rst=0;external_fence=0;repeat(3)tick();`CK(!authority_fault&&last_lease==0&&boot_lifetime==provisioned_lifetime)
 allocate(1);@(negedge clk);provisioned_lifetime++;#1;`CK(authority_fault&&!service_authorized&&adapter_fence)
 tick();@(negedge clk);provisioned_lifetime--;repeat(2)tick();`CK(authority_fault&&ingress_fence)
 // Valid zero session also fails closed, not treated as temporary withdrawal.
 @(negedge clk);rst=1;provisioned_lifetime+=2;external_fence=1;grant_valid=0;repeat(2)tick();
 @(negedge clk);rst=0;external_fence=0;repeat(2)tick();
 @(negedge clk);current_session=0;#1;`CK(authority_fault&&ingress_fence)
 tick();@(negedge clk);current_session=64'h20000000b;repeat(2)tick();`CK(authority_fault&&!grant_ready)
 $display("PASS managed packet authority + actual adapter %0d checks, %0d accesses, %0d replies, %0d packet/%0d ACK",checks,accepted,consumed,packets,acks);$finish;
end
initial begin #1000000;$fatal(1,"watchdog");end
endmodule
