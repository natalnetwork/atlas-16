`timescale 1ns/1ps
module tb_ne2000_bulk_rx_stage;
logic clk=0,rst=1,ingress_fence=1,service_authorized=0;
always #5 clk=~clk;
logic[63:0] boot_lifetime=64'h1111222233334444,lease_token=64'h100000005,authorized_session=64'h200000009;
logic req_valid=0;logic[2:0] req_op=0;
logic[63:0]req_frame_id=0,req_lifetime=0,req_lease=0,req_session=0;
logic[10:0]req_length=0;logic[8:0]req_index=0;logic[31:0]req_wdata=0;logic[3:0]req_be=15;
wire req_ready,req_denied;
logic rsp_ready=0;logic[63:0]rsp_lifetime=0,rsp_lease=0,rsp_session=0;
wire rsp_valid,rsp_error;wire[31:0]rsp_rdata;
wire[1:0] stage_state;
wire[63:0] last_frame_id;
atlas_ne2000_bulk_rx_stage dut(.*);
integer checks=0,reqs=0,replies=0;
`define CK(c) begin checks++;if(!(c))$fatal(1,"check failed line %0d",`__LINE__);end
always @(posedge clk)if(!rst)begin if(req_ready&&req_valid)reqs++;if(rsp_ready&&rsp_valid)replies++;end
task tick;@(posedge clk);#1;endtask
task tags;
 req_lifetime=boot_lifetime;req_lease=lease_token;req_session=authorized_session;
 rsp_lifetime=boot_lifetime;rsp_lease=lease_token;rsp_session=authorized_session;
endtask
task start(input[2:0]op,input[63:0]id,input[10:0]len,input[8:0]idx,input[31:0]data,input[3:0]be);
 @(negedge clk);tags();req_valid=1;req_op=op;req_frame_id=id;req_length=len;req_index=idx;req_wdata=data;req_be=be;rsp_ready=0;#1;
 `CK(req_ready&&!req_denied&&!rsp_valid)
 tick();@(negedge clk);req_valid=0;#1;`CK(rsp_valid&&!req_ready)
endtask
task finish(input bit err,input[31:0] data);
 `CK(rsp_valid&&rsp_error==err&&rsp_rdata===data)
 rsp_ready=1;tick();@(negedge clk);rsp_ready=0;#1;`CK(!rsp_valid)
endtask
task access(input[2:0]op,input[63:0]id,input[10:0]len,input[8:0]idx,input[31:0]data,input[3:0]be,input bit err,input[31:0]want);
 start(op,id,len,idx,data,be);finish(err,want);
endtask
function automatic [31:0] pattern(input integer idx);pattern=32'hcafe1234^((idx+1)*32'h01020407);endfunction
function automatic [31:0] status(input[1:0] state,input[10:0] len,input[8:0] count);status={10'b0,count,len,state};endfunction
integer old;
initial begin
 repeat(3)tick();@(negedge clk);rst=0;tags();req_valid=1;#1;`CK(!req_ready&&req_denied&&!rsp_valid)
 tick();@(negedge clk);req_valid=0;ingress_fence=0;service_authorized=1;repeat(2)tick();
 access(5,0,0,0,0,15,0,0);
 for(integer field=0;field<3;field++)begin
   @(negedge clk);tags();req_valid=1;req_op=0;req_frame_id=1;req_length=60;req_index=0;req_wdata=0;req_be=15;
   case(field)0:req_lifetime^=64'h100000000;1:req_lease^=64'h100000000;2:req_session^=64'h100000000;endcase
   #1;`CK(req_denied&&!req_ready&&!rsp_valid);tick();@(negedge clk);req_valid=0;tick();`CK(stage_state==0&&last_frame_id==0)
 end
 access(0,0,60,0,0,15,1,0);access(0,1,59,0,0,15,1,0);access(0,1,1515,0,0,15,1,0);
 access(0,1,60,0,0,15,0,0);`CK(stage_state==1&&last_frame_id==1)
 access(5,1,0,0,0,15,0,status(1,60,0));
 access(2,1,0,0,0,15,1,0);access(3,1,0,0,0,15,1,0);
 access(1,1,0,1,32'h1234,15,1,0);access(1,1,0,0,32'h1234,7,1,0);
 for(integer i=0;i<15;i++)access(1,1,0,i,pattern(i),15,0,0);
 access(1,1,0,14,0,15,1,0);access(2,1,0,0,0,15,0,0);`CK(stage_state==2)
 access(5,1,0,0,0,15,0,status(2,60,15));
 for(integer i=0;i<15;i++)access(3,1,0,i,0,15,0,pattern(i));
 access(3,1,0,15,0,15,1,0);access(1,1,0,0,0,15,1,0);
 // Held immutable reply hides from wrong reader, and a fence blocks consumption.
 start(3,1,0,3,0,15);old=replies;rsp_lease^=64'h100000000;rsp_ready=1;#1;`CK(!rsp_valid&&rsp_rdata==0)
 tick();`CK(replies==old);@(negedge clk);tags();ingress_fence=1;#1;`CK(!rsp_valid&&!req_ready)
 tick();`CK(stage_state==0&&last_frame_id==1&&replies==old)
 @(negedge clk);ingress_fence=0;rsp_ready=0;repeat(2)tick();
 access(0,1,60,0,0,15,1,0);access(0,2,61,0,0,15,0,0);
 for(integer i=0;i<15;i++)access(1,2,0,i,pattern(i),15,0,0);
 access(1,2,0,15,32'hdeadbeef,3,1,0);access(1,2,0,15,32'hdeadbeef,1,0,0);
 access(2,2,0,0,0,15,0,0);access(3,2,0,15,0,15,0,32'h000000ef);
 access(4,2,0,0,0,15,0,0);
 access(0,3,63,0,0,15,0,0);for(integer i=0;i<15;i++)access(1,3,0,i,pattern(i),15,0,0);
 access(1,3,0,15,32'hdeadbeef,7,0,0);access(2,3,0,0,0,15,0,0);
 access(3,3,0,15,0,15,0,32'h00adbeef);access(4,3,0,0,0,15,0,0);
 access(0,4,60,0,0,15,0,0);access(1,4,0,0,pattern(0),15,0,0);
 // Lost partial upload is not sealed, reads forbidden under new grant.
 @(negedge clk);service_authorized=0;tick();`CK(stage_state==0&&last_frame_id==4)
 @(negedge clk);service_authorized=1;repeat(2)tick();
 access(0,4,60,0,0,15,1,0);access(3,4,0,0,0,15,1,0);
 // Fresh lease resets local frame-id ledger; max length incl exact 2 final lanes.
 @(negedge clk);lease_token++;repeat(2)tick();tags();
 access(0,1,1514,0,0,15,0,0);
 for(integer i=0;i<378;i++)access(1,1,0,i,pattern(i),15,0,0);
 access(1,1,0,378,32'hdeadbeef,15,1,0);
 access(1,1,0,378,32'hdeadbeef,3,0,0);
 access(2,1,0,0,0,15,0,0);
 for(integer i=0;i<378;i++)access(3,1,0,i,0,15,0,pattern(i));
 access(3,1,0,378,0,15,0,32'h0000beef);access(3,1,0,379,0,15,1,0);
 access(4,1,0,0,0,15,0,0);
 $display("PASS local RX block stage %0d checks, %0d requests, %0d replies (one fenced)",checks,reqs,replies);$finish;
end
initial begin #10000000;$fatal(1,"watchdog");end
endmodule
