`timescale 1ns/1ps
// Offline C driver/clocked RTL adapter co-simulation. A controlled peer
// consumes actual wire offers. Test controls never use physical MMIO.
module tb_ne2000_host_driver_cosim;
 logic clk=0,rst=1,ingress_fence=1,service_authorized=0;
 always #5 clk=~clk;
 logic bus_req_valid=0,bus_req_write=0,bus_rsp_ready=0;
 logic [5:0] bus_req_offset=0;
 logic [31:0] bus_req_wdata=0;
 logic [3:0] bus_req_byteenable=15;
 wire bus_req_ready,bus_rsp_valid,bus_rsp_error;
 wire [31:0] bus_rsp_rdata;
 integer takes=0,replies=0,accepted=0,retired=0;
 always @(posedge clk) if(!rst) begin
   if(bus_req_valid&&bus_req_ready)takes<=takes+1;
   if(bus_rsp_valid&&bus_rsp_ready)replies<=replies+1;
 end
`ifdef ADMIN_MODE
 logic [63:0] boot_lifetime=64'h9876543210abcdef,lease_lifetime=0,lease_generation=0;
 wire owner_fence,offer_valid,offer_ready,retire_valid,retire_ready;
 wire [63:0] access_lifetime,access_generation,offer_epoch,offer_arg,offer_expected_last;
 wire [2:0] offer_op;
 wire [194:0] retire_key,view_key,command;
 wire [63:0] view_lifetime,view_generation,last_id;
 wire [2:0] view_state;
 wire [396:0] view_response;
 wire view_response_valid,ingress_locked,command_valid,response_ready;
 logic command_ready=1,response_valid=0;
 logic [396:0] response=0;
 reg [194:0] last_command;
 atlas_ne2000_admin_mmio dut(.*);
 atlas_ne2000_admin_owner owner(.clk(clk),.rst(rst),.ingress_fence(owner_fence),
   .boot_lifetime(boot_lifetime),.access_lifetime(access_lifetime),.access_generation(access_generation),
   .offer_valid(offer_valid),.offer_ready(offer_ready),.offer_epoch(offer_epoch),.offer_arg(offer_arg),
   .offer_expected_last(offer_expected_last),.offer_op(offer_op),
   .retire_valid(retire_valid),.retire_ready(retire_ready),.retire_key(retire_key),
   .command_valid(command_valid),.command_ready(command_ready),.command(command),
   .response_valid(response_valid),.response_ready(response_ready),.response(response),
   .view_lifetime(view_lifetime),.view_generation(view_generation),.last_id(last_id),
   .view_state(view_state),.view_key(view_key),.view_response(view_response),
   .view_response_valid(view_response_valid),.ingress_locked(ingress_locked));
 always @(posedge clk)if(!rst)begin
   if(command_valid&&command_ready)begin last_command<=command;accepted<=accepted+1;end
   if(retire_valid&&retire_ready)retired<=retired+1;
 end
 task lease_now;lease_lifetime=view_lifetime;lease_generation=view_generation;endtask
 task answer(input bit wrong);
   @(negedge clk);
   response={last_command[194:131],last_command[130:67],last_command[66:3],
       64'hf00dfacebadcafe0,last_command[2:0],2'd2,8'ha5,64'h4433221100aabbcc,64'h3344556677889900};
   if(wrong)response[269]=~response[269];
   response_valid=1;#1;if(!response_ready)$fatal(1,"no live admin command");tick();
   @(negedge clk);response_valid=0;tick();
 endtask
`else
 logic [63:0] lease_token=64'h1111222233334444,authorized_session=64'hfedcba9876543210;
 wire h_req_valid,h_rsp_ready;logic h_req_ready=1,h_rsp_valid=0,h_drained=1;
 wire [182:0] h_req_payload;
 logic [185:0] h_rsp_payload=0;
 reg [182:0] last_request;
 atlas_ne2000_packet_mmio dut(.*);
 always @(posedge clk)if(!rst)begin
   if(h_req_valid&&h_req_ready)begin
     last_request<=h_req_payload;h_req_ready<=0;h_drained<=0;accepted<=accepted+1;
   end
   if(h_rsp_valid&&h_rsp_ready)begin
     h_rsp_valid<=0;h_req_ready<=1;h_drained<=1;retired<=retired+1;
   end
 end
 task lease_now;lease_token++;endtask
 task answer(input bit wrong);
   @(negedge clk);if(h_drained||h_rsp_valid)$fatal(1,"no live packet");
   h_rsp_payload={last_request[182:32],1'b1,32'hdeadbeef,2'd2};
   if(wrong)h_rsp_payload[119]=~h_rsp_payload[119];
   h_rsp_valid=1;tick();repeat(2)tick();
 endtask
 task lose_wire;
   @(negedge clk);h_rsp_valid=0;h_drained=1;h_req_ready=1;repeat(2)tick();
 endtask
`endif
 task tick;@(posedge clk);#1;endtask
 task exchange(input bit wr,input[5:0] off,input[31:0] data,
    output reg err,output reg[31:0] got);
   @(negedge clk);bus_req_valid=0;bus_rsp_ready=0;tick();
   @(negedge clk);bus_req_valid=1;bus_req_write=wr;bus_req_offset=off;bus_req_wdata=data;#1;
   if(!bus_req_ready)$fatal(1,"protected bus not ready");
   tick();if(!bus_rsp_valid)$fatal(1,"missing bus response");
   err=bus_rsp_error;got=bus_rsp_rdata;
   repeat(2)begin tick();if(!bus_rsp_valid||bus_rsp_error!==err||bus_rsp_rdata!==got||bus_req_ready)
      $fatal(1,"unstable bus result");end
   @(negedge clk);bus_req_valid=0;bus_rsp_ready=1;tick();
   if(bus_rsp_valid)$fatal(1,"bus response not consumed");
   @(negedge clk);bus_rsp_ready=0;
 endtask
 integer rc;
 reg [31:0] op,a,d,result;
 reg err;
 initial begin
   repeat(3)tick();
   @(negedge clk);rst=0;service_authorized=1;ingress_fence=0;lease_now();repeat(3)tick();
   rc=$fscanf(32'h80000000,"%h %h %h",op,a,d);
   while(rc==3)begin
     err=0;result=0;
     case(op)
       0,1:exchange(op==1,a[5:0],d,err,result);
       2:answer(a!=0);
       3:begin
         @(negedge clk);ingress_fence=1;repeat(2)tick();
         if(bus_req_ready||bus_rsp_valid)$fatal(1,"fence exposed bus");
         @(negedge clk);ingress_fence=0;lease_now();repeat(3)tick();
       end
       4:case(a)0:result=accepted;1:result=retired;2:result=takes;3:result=replies;
         default:$fatal(1,"unknown counter");
       endcase
`ifndef ADMIN_MODE
       5:lose_wire();
       6:begin @(negedge clk);authorized_session++;repeat(3)tick();end
`endif
       default:$fatal(1,"unknown command");
     endcase
     $display("R %0d %08h",err,result);$fflush();
     rc=$fscanf(32'h80000000,"%h %h %h",op,a,d);
   end
   if(takes!=replies)$fatal(1,"unconsumed bus reply");
   $finish;
 end
endmodule
