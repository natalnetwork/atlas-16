`timescale 1ns/1ps
// Real view endpoint plus real managed authority, no external device.
module tb_ne2000_authority_view;
logic clk=0,rst=1,external_fence=1;
always #5 clk=~clk;
logic [63:0] provisioned_lifetime=64'h1234567890abcdef,current_session=64'h200000009;
logic current_session_valid=1,grant_valid=0;
logic [63:0] grant_lifetime=0,grant_expected_lease=0,grant_session=0;
wire grant_ready,authority_fault,lease_exhausted,ingress_fence,service_authorized;
wire [63:0] boot_lifetime,lease_token,authorized_session,last_lease;
atlas_ne2000_service_authority allocator(.*);
logic observer_fence=1,observer_authorized=0;
// Independently injected malformed/returning source for sticky invalidation.
logic source_override=0,override_authorized=0;
logic[63:0] override_lifetime=0,override_lease=0,override_session=0;
logic req_valid=0,req_write=0;
logic [3:0] req_offset=0;
logic [31:0] req_wdata=0;logic [3:0] req_byteenable=15;
wire req_ready,rsp_valid,rsp_error;wire[31:0]rsp_rdata;
logic rsp_ready=0;
atlas_ne2000_authority_view view(.clk(clk),.rst(rst),.observer_fence(observer_fence),
 .observer_authorized(observer_authorized),.source_authorized(source_override?override_authorized:service_authorized),
 .source_lifetime(source_override?override_lifetime:boot_lifetime),.source_lease(source_override?override_lease:lease_token),
 .source_session(source_override?override_session:authorized_session),
 .req_valid(req_valid),.req_write(req_write),.req_offset(req_offset),.req_wdata(req_wdata),.req_byteenable(req_byteenable),
 .req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_rdata(rsp_rdata),.rsp_ready(rsp_ready));
integer checks=0,accepts=0,replies=0;
`define CK(c) begin checks++;if(!(c))$fatal(1,"check failed line %0d",`__LINE__);end
always @(posedge clk)if(!rst)begin if(req_valid&&req_ready)accepts++;if(rsp_valid&&rsp_ready)replies++;end
task tick;@(posedge clk);#1;endtask
task start(input bit wr,input[3:0] off,input[31:0] val,input[3:0] be);
 @(negedge clk);req_valid=1;req_write=wr;req_offset=off;req_wdata=val;req_byteenable=be;rsp_ready=0;#1;
 `CK(req_ready&&!rsp_valid)
 tick();@(negedge clk);req_valid=0;#1;`CK(rsp_valid&&!req_ready)
endtask
task finish(input bit err,input[31:0] val);
 `CK(rsp_valid&&rsp_error==err&&rsp_rdata===val)
 rsp_ready=1;tick();@(negedge clk);rsp_ready=0;#1;`CK(!rsp_valid)
endtask
task access(input bit wr,input[3:0] off,input[31:0] val,input bit err,input[31:0] want);
 start(wr,off,val,15);finish(err,want);
endtask
task grant(input[63:0] expect_lease);
 @(negedge clk);external_fence=0;grant_valid=0;repeat(3)tick();
 @(negedge clk);grant_lifetime=boot_lifetime;grant_expected_lease=last_lease;
 grant_session=current_session;grant_valid=1;#1;`CK(grant_ready)
 tick();@(negedge clk);grant_valid=0;repeat(3)tick();`CK(service_authorized&&lease_token==expect_lease)
endtask
task revoke;
 @(negedge clk);external_fence=1;#1;`CK(!service_authorized)
 tick();`CK(ingress_fence)
endtask
integer old;
initial begin
 repeat(3)tick();@(negedge clk);rst=0;req_valid=1;#1;`CK(!req_ready&&!rsp_valid&&rsp_rdata==0)
 tick();@(negedge clk);req_valid=0;observer_authorized=1;observer_fence=0;tick();
 access(0,0,0,0,32'h4e413031);access(0,1,0,0,0);
 access(0,2,0,1,0);access(1,0,2,1,0);access(1,1,1,1,0);
 start(1,0,1,3);finish(1,0);access(0,1,0,0,0);
 // Coherent inactive view, then invalidation when the allocator grants.
 access(1,0,1,0,1);access(0,1,0,0,1);access(1,0,1,1,0);
 grant(1);access(0,1,0,0,5);access(0,2,0,0,0);access(1,0,2,0,5);
 access(0,1,0,0,0);
 // Capture active exact 64-bit identity, read each low/high word.
 access(1,0,1,0,3);access(0,1,0,0,3);
 access(0,2,0,0,32'h90abcdef);access(0,3,0,0,32'h12345678);
 access(0,4,0,0,1);access(0,5,0,0,0);
 access(0,6,0,0,9);access(0,7,0,0,2);
 access(0,8,0,1,0);
 // Held reply stable, no overtaking; source change during identity read.
 start(0,3,0,15);old=accepts;req_valid=1;req_offset=1;#1;`CK(!req_ready)
 tick();`CK(accepts==old);@(negedge clk);req_valid=0;external_fence=1;#1;
 `CK(!service_authorized&&rsp_valid&&rsp_rdata==32'h12345678)
 tick();finish(0,32'h12345678);
 access(0,1,0,0,5);access(0,7,0,0,0);
 // Grant replacement cannot resurrect previous snapshot.
 grant(2);access(0,1,0,0,5);access(0,4,0,0,0);access(1,0,2,0,5);
 access(1,0,1,0,3);access(0,4,0,0,2);
 // Source invalidates after prior status, at release acceptance edge.
 access(0,1,0,0,3);revoke();access(1,0,2,0,5);
 grant(3);access(1,0,1,0,3);access(0,4,0,0,3);access(1,0,2,0,3);
 // Observer-only fence must not clear actual allocator or alter packet authority.
 access(1,0,1,0,3);start(0,2,0,15);old=replies;observer_fence=1;rsp_ready=1;#1;
 `CK(!rsp_valid&&!req_ready&&rsp_rdata==0&&service_authorized)
 tick();`CK(replies==old&&service_authorized&&lease_token==3)
 @(negedge clk);observer_fence=0;rsp_ready=0;tick();
 access(0,1,0,0,0);access(1,0,1,0,3);
 @(negedge clk);observer_authorized=0;#1;`CK(!req_ready&&!rsp_valid&&service_authorized)
 tick();@(negedge clk);observer_authorized=1;tick();access(0,1,0,0,0);
 access(1,0,1,0,3);access(1,0,2,0,3);
 // Independent source fault: after A->B->A snapshot remains invalid.
 access(1,0,1,0,3);
 @(negedge clk);source_override=1;override_authorized=0;override_lifetime=boot_lifetime;
 override_lease=lease_token;override_session=authorized_session;tick();
 @(negedge clk);override_authorized=1;tick();access(0,1,0,0,5);
 access(0,4,0,0,0);access(1,0,2,0,5);
 access(1,0,1,0,3);
 @(negedge clk);override_lease=lease_token+64'h100000000;#1;
 tick();access(0,1,0,0,5);access(0,5,0,0,0);access(1,0,2,0,5);
 @(negedge clk);override_lease=lease_token;tick();
 // Malformed authorized source cannot expose an apparently active identity.
 @(negedge clk);override_lifetime=0;tick();access(1,0,1,0,5);access(0,1,0,0,5);
 access(1,0,2,0,5);@(negedge clk);source_override=0;tick();
 access(1,0,1,0,3);access(1,0,2,0,3);
 `CK(last_lease==3)
 $display("PASS authority observation real owner %0d checks, %0d requests, %0d replies (one fenced)",checks,accepts,replies);$finish;
end
initial begin #1000000;$fatal(1,"watchdog");end
endmodule
