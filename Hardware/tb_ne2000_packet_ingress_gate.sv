`timescale 1ns/1ps
// Tagged ingress gate with real packet_mmio, controlled exact reply peer.
module tb_ne2000_packet_ingress_gate;
logic clk=0,rst=1,ingress_fence=1,service_authorized=0;
always #5 clk=~clk;
logic [63:0] boot_lifetime=64'h1234567890abcdef,lease_token=64'h100000005,authorized_session=64'h200000009;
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
task grant_owner;
 @(negedge clk);ingress_fence=0;service_authorized=1;tags();repeat(4)tick();`CK(!adapter_fence&&!gate_busy)
endtask
task wrong_tag(input int field);
 integer prior;
 @(negedge clk);tags();req_valid=1;req_write=1;req_offset=0;req_wdata=7;rsp_ready=0;
 case(field)0:req_lifetime^=64'h100000000;1:req_lease^=64'h100000000;2:req_session^=64'h100000000;endcase
 prior=accepted;#1;`CK(req_denied&&!req_ready&&!down_req_valid)
 repeat(3)tick();`CK(accepted==prior&&!rsp_valid&&packets==0)
 @(negedge clk);req_valid=0;tags();tick();
endtask
reg[191:0]request;
integer prev;
initial begin
 repeat(3)tick();@(negedge clk);rst=0;tags();req_valid=1;#1;`CK(adapter_fence&&!req_ready&&req_denied&&!down_req_valid)
 tick();@(negedge clk);req_valid=0;grant_owner();
 for(integer i=0;i<3;i++)wrong_tag(i);
 // Exact owner can see data; each wrong response tag hides and cannot consume.
 begin_access(0,0,0);prev=consumed;
 // A second exact owner request cannot overtake the held read response.
 req_valid=1;req_write=1;req_offset=0;req_wdata=7;#1;`CK(!req_ready&&!down_req_valid)
 tick();@(negedge clk);req_valid=0;
 for(integer i=0;i<3;i++)begin
   tags();case(i)0:rsp_lifetime^=64'h100000000;1:rsp_lease^=64'h100000000;2:rsp_session^=64'h100000000;endcase
   rsp_ready=1;#1;`CK(!rsp_valid&&!rsp_error&&rsp_rdata==0&&!down_rsp_ready)
   tick();`CK(consumed==prev&&gate_busy)
   @(negedge clk);rsp_ready=0;
 end
 tags();#1;finish_access(0,32'h4e4f3031);
 // Held reply cannot be consumed after same-identity fence, even before edge.
 begin_access(0,0,0);prev=consumed;ingress_fence=1;rsp_ready=1;#1;
 `CK(adapter_fence&&!rsp_valid&&!down_rsp_ready&&rsp_rdata==0)
 tick();`CK(consumed==prev&&!gate_busy)
 @(negedge clk);rsp_ready=0;ingress_fence=0;repeat(4)tick();`CK(adapter_fence)
 // Same lifetime/session recurring with greater lease is a new grant.
 @(negedge clk);lease_token++;tags();repeat(4)tick();`CK(!adapter_fence)
 do_access(0,0,0,0,32'h4e4f3031);
 // Old or lower lease denied even if provider claims authorization.
 @(negedge clk);lease_token--;tags();repeat(4)tick();`CK(adapter_fence)
 @(negedge clk);lease_token+=2;tags();repeat(4)tick();`CK(!adapter_fence)
 // Session cannot change while repeating a lease, nor regress with higher lease.
 @(negedge clk);authorized_session++;tags();repeat(4)tick();`CK(adapter_fence)
 @(negedge clk);lease_token++;tags();repeat(4)tick();`CK(!adapter_fence)
 @(negedge clk);lease_token++;authorized_session--;tags();repeat(4)tick();`CK(adapter_fence)
 @(negedge clk);authorized_session++;tags();repeat(4)tick();`CK(!adapter_fence)
 // A new boot lifetime, even with same lease/session, fences the real
 // staged packet adapter. Staging a partial request cannot cross it.
 do_access(1,0,1,0,0);do_access(1,6'h10,32'hdeadbeef,0,0);
 @(negedge clk);boot_lifetime^=64'h2000000000000000;tags();#1;`CK(adapter_fence)
 repeat(4)tick();`CK(!adapter_fence)
 do_access(1,0,2,1,0);`CK(packets==0)
 // Invalid zero identity, and observed service withdrawal, fail closed.
 @(negedge clk);lease_token=0;tags();repeat(4)tick();`CK(adapter_fence)
 @(negedge clk);lease_token=64'h100000010;tags();repeat(4)tick();`CK(!adapter_fence)
 @(negedge clk);service_authorized=0;#1;`CK(adapter_fence)
 repeat(2)tick();@(negedge clk);service_authorized=1;tags();repeat(4)tick();`CK(adapter_fence)
 @(negedge clk);lease_token++;tags();repeat(4)tick();`CK(!adapter_fence)
 // Caller byte-enable is preserved; the real adapter refuses partial words.
 @(negedge clk);tags();req_valid=1;req_write=0;req_offset=0;req_byteenable=3;#1;`CK(req_ready&&down_req_valid&&down_req_byteenable==3)
 tick();@(negedge clk);req_valid=0;#1;finish_access(1,0);
 // Actual retained owner survives a later fence; new grant reads the exact
 // reply/history, but neither gate nor replacement invents a local ACK.
 request={9'b0,3'd7,authorized_session,64'h1122334455667788,4'd0,16'h1234,32'habcd1234};
 do_access(1,0,1,0,0);for(integer i=0;i<6;i++)do_access(1,6'h10+i,request[i*32+:32],0,0);
 do_access(1,0,2,0,0);repeat(4)tick();`CK(packets==1&&held&&acks==0)
 @(negedge clk);ingress_fence=1;#1;`CK(adapter_fence&&!rsp_valid&&!down_req_valid)
 repeat(2)tick();@(negedge clk);lease_token++;tags();ingress_fence=0;repeat(4)tick();`CK(!adapter_fence&&held&&acks==0)
 do_access(1,0,3,0,0);do_access(0,6'h20,0,0,32'd26); // REPLY + response valid + request history
 for(integer i=0;i<6;i++)do_access(0,6'h21+i,0,0,request[i*32+:32]);
 for(integer j=0;j<6;j++)begin
   reg[191:0] padded; padded={6'b0,reply};do_access(0,6'h27+j,0,0,padded[j*32+:32]);end
 do_access(1,0,4,0,0);for(integer i=0;i<6;i++)do_access(1,6'h10+i,request[i*32+:32],0,0);
 do_access(1,0,5,0,0);`CK(acks==1&&!held)
 $display("PASS tagged packet ingress + actual adapter %0d checks, %0d downstream requests, %0d consumed bus replies, %0d packet/ACK",checks,accepted,consumed,packets);$finish;
end
initial begin #1000000;$fatal(1,"watchdog");end
endmodule
