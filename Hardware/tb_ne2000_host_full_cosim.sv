`timescale 1ns/1ps
// Production C host driver -> both actual relative ports -> retained owner,
// real CDC mailboxes, supervisor, NIC RX/TX, guest register interface.
// Only authority/proof and guest stimulus are test fixture functions.
module tb_ne2000_host_full_cosim #(parameter integer SOURCE_BUDGET=16384);
logic clk=0,h_clk=0,a_clk=0,rst=1,peer_reset_confirmed=0;
always #5 clk=~clk;
always #7 h_clk=~h_clk;
always #11 a_clk=~a_clk;
logic hps_reset_active=0,service_loss=0;
logic a_ingress_fence=1,a_service_authorized=0;
logic [63:0] boot_lifetime=64'h1234567890abcdef,a_lease_lifetime=0,a_lease_generation=0;
logic a_bus_req_valid=0,a_bus_req_write=0,a_bus_rsp_ready=0;
logic [5:0] a_bus_req_offset=0;
logic [31:0] a_bus_req_wdata=0;
logic [3:0] a_bus_req_byteenable=15;
wire a_bus_req_ready,a_bus_rsp_valid,a_bus_rsp_error;
wire [31:0] a_bus_rsp_rdata;
wire [63:0] trusted_lifetime,trusted_generation;
`ifdef ATLAS_MANAGED_INGRESS
wire h_ingress_fence,h_service_authorized;
wire [63:0] h_lease_token,h_authorized_session,h_boot_lifetime,h_last_lease;
logic h_external_fence=1,h_current_session_valid=0,h_grant_valid=0;
logic [63:0] h_provisioned_lifetime=64'h1234567890abcdef,h_current_session=0;
logic [63:0] h_grant_lifetime=0,h_grant_expected_lease=0,h_grant_session=0;
wire h_grant_ready,h_authority_fault,h_lease_exhausted;
`else
logic h_ingress_fence=1,h_service_authorized=0;
logic [63:0] h_lease_token=64'h1111222233334444,h_authorized_session=0;
`endif
logic h_bus_req_valid=0,h_bus_req_write=0,h_bus_rsp_ready=0;
logic [5:0] h_bus_req_offset=0;
logic [31:0] h_bus_req_wdata=0;
logic [3:0] h_bus_req_byteenable=15;
wire h_bus_req_ready,h_bus_rsp_valid,h_bus_rsp_error;
wire [31:0] h_bus_rsp_rdata;
wire h_drained,host_fault;
logic req_valid=0,req_write=0,req_word=0,rsp_ready=0;
logic [4:0] req_port=0;
logic [15:0] req_wdata=0;
wire req_ready,rsp_valid,rsp_error,irq;
wire [15:0] rsp_rdata;
`ifdef ATLAS_TAGGED_INGRESS
`ifndef ATLAS_MANAGED_INGRESS
logic [63:0] h_boot_lifetime=64'h1234567890abcdef;
`endif
logic [63:0] h_req_lifetime=0,h_req_lease=0,h_req_session=0;
logic [63:0] h_rsp_lifetime=0,h_rsp_lease=0,h_rsp_session=0;
wire h_req_denied;
logic h_explicit_tags=0;
logic [191:0] h_observe_identity=0;logic h_observe_authorized=0;
`ifdef ATLAS_MANAGED_INGRESS
`ifdef ATLAS_OBSERVED_INGRESS
logic h_observer_fence=1,h_observer_authorized=0;
logic h_obs_req_valid=0,h_obs_req_write=0,h_obs_rsp_ready=0;
logic [3:0] h_obs_req_offset=0;
logic [31:0] h_obs_req_wdata=0;
logic [3:0] h_obs_req_byteenable=15;
wire h_obs_req_ready,h_obs_rsp_valid,h_obs_rsp_error;
wire [31:0] h_obs_rsp_rdata;
atlas_ne2000_observed_mmio_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_BUDGET)) dut(.*);
`define NIC_CORE dut.managed_core.tagged_core.core
`define TAG_CORE dut.managed_core.tagged_core
`else
atlas_ne2000_managed_mmio_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_BUDGET)) dut(.*);
`define NIC_CORE dut.tagged_core.core
`define TAG_CORE dut.tagged_core
`endif
`else
atlas_ne2000_tagged_mmio_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_BUDGET)) dut(.*);
`define NIC_CORE dut.core
`define TAG_CORE dut
`endif
task packet_tags;
 h_req_lifetime=h_boot_lifetime;h_req_lease=h_lease_token;h_req_session=h_authorized_session;
 h_rsp_lifetime=h_boot_lifetime;h_rsp_lease=h_lease_token;h_rsp_session=h_authorized_session;
endtask
`else
atlas_ne2000_mmio_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_BUDGET)) dut(.*);
`define NIC_CORE dut
`endif
integer atakes=0,areplies=0,htakes=0,hreplies=0,packets=0,acks=0,offers=0,retires=0;
// Test-only observation of the exact source watchdog counter. No new
// hardware register or control path. Do not equate this simulated
// cycle budget with physical HPS performance.
`ifdef ATLAS_OBSERVED_INGRESS
`define REAL_RX `NIC_CORE.admin.retained.nic.core.nic.nic.nic.full.nic
integer max_rx_source_wait=0,rx_byte_edges=0;
always @(posedge clk)if(!rst)begin
 if(`REAL_RX.source_count>max_rx_source_wait)max_rx_source_wait<=`REAL_RX.source_count;
 if(`REAL_RX.byte_ready&&`REAL_RX.byte_valid)rx_byte_edges<=rx_byte_edges+1;
end
`endif
always @(posedge a_clk)if(!rst)begin
 if(a_bus_req_valid&&a_bus_req_ready)atakes<=atakes+1;
 if(a_bus_rsp_valid&&a_bus_rsp_ready)areplies<=areplies+1;
 if(`NIC_CORE.admin.offer_valid&&`NIC_CORE.admin.offer_ready)offers<=offers+1;
 if(`NIC_CORE.admin.retire_valid&&`NIC_CORE.admin.retire_ready)retires<=retires+1;
end
always @(posedge h_clk)if(!rst)begin
 if(h_bus_req_valid&&h_bus_req_ready)htakes<=htakes+1;
 if(h_bus_rsp_valid&&h_bus_rsp_ready)hreplies<=hreplies+1;
 if(`NIC_CORE.h_req_valid&&`NIC_CORE.h_req_ready)packets<=packets+1;
 if(`NIC_CORE.h_rsp_valid&&`NIC_CORE.h_rsp_ready)acks<=acks+1;
end
task tick;@(posedge clk);#1;endtask
task htick;@(posedge h_clk);#1;endtask
task atick;@(posedge a_clk);#1;endtask
`ifdef ATLAS_MANAGED_INGRESS
task managed_grant(input[63:0] new_session);
 reg[63:0] prior;
 @(negedge h_clk);h_external_fence=1;h_grant_valid=0;prior=h_last_lease;
 repeat(3)htick();
 @(negedge h_clk);h_current_session=new_session;h_current_session_valid=1;h_external_fence=0;
 repeat(3)htick();
 @(negedge h_clk);h_grant_lifetime=h_boot_lifetime;h_grant_expected_lease=prior;
 h_grant_session=new_session;h_grant_valid=1;#1;
 if(!h_grant_ready||h_service_authorized||!h_ingress_fence)$fatal(1,"managed grant not exclusively admitted");
 htick();if(h_last_lease!=prior+1||!h_ingress_fence)$fatal(1,"managed allocator wrong token/settle");
 @(negedge h_clk);h_grant_valid=0;repeat(3)htick();
 if(h_ingress_fence||!h_service_authorized||h_authority_fault||h_lease_exhausted||
    h_lease_token!=prior+1||h_authorized_session!=new_session)$fatal(1,"managed authority not settled");
endtask
`endif
task bus_access(input bit admin,wr,input[5:0] off,input[31:0] x,output reg err,output reg[31:0] got);
 if(admin)begin
   @(negedge a_clk);a_bus_req_valid=0;a_bus_rsp_ready=0;atick();
   @(negedge a_clk);a_bus_req_valid=1;a_bus_req_write=wr;a_bus_req_offset=off;a_bus_req_wdata=x;#1;
   if(!a_bus_req_ready)$fatal(1,"admin access without ready");atick();
   if(!a_bus_rsp_valid)$fatal(1,"admin response missing");
   err=a_bus_rsp_error;got=a_bus_rsp_rdata;
   @(negedge a_clk);a_bus_req_valid=0;a_bus_rsp_ready=1;atick();
   if(a_bus_rsp_valid)$fatal(1,"admin response not consumed");
   @(negedge a_clk);a_bus_rsp_ready=0;
 end else begin
   @(negedge h_clk);h_bus_req_valid=0;h_bus_rsp_ready=0;htick();
   @(negedge h_clk);
`ifdef ATLAS_TAGGED_INGRESS
   if(!h_explicit_tags)packet_tags();
   h_explicit_tags=0;
`endif
   h_bus_req_valid=1;h_bus_req_write=wr;h_bus_req_offset=off;h_bus_req_wdata=x;#1;
`ifdef ATLAS_TAGGED_INGRESS
   if(h_req_denied)begin
     if(h_bus_req_ready||`TAG_CORE.p_req_valid)$fatal(1,"denied packet forwarded");
     err=1;got=0;@(negedge h_clk);h_bus_req_valid=0;htick();
   end else begin
`endif
   if(!h_bus_req_ready)$fatal(1,"packet access without ready");htick();
   if(!h_bus_rsp_valid)$fatal(1,"packet response missing");
   err=h_bus_rsp_error;got=h_bus_rsp_rdata;
   @(negedge h_clk);h_bus_req_valid=0;h_bus_rsp_ready=1;htick();
   if(h_bus_rsp_valid)$fatal(1,"packet response not consumed");
   @(negedge h_clk);h_bus_rsp_ready=0;
`ifdef ATLAS_TAGGED_INGRESS
   end
`endif
 end
endtask
`ifdef ATLAS_OBSERVED_INGRESS
integer observer_takes=0,observer_replies=0;
always @(posedge h_clk)if(!rst)begin
 if(h_obs_req_valid&&h_obs_req_ready)observer_takes<=observer_takes+1;
 if(h_obs_rsp_valid&&h_obs_rsp_ready)observer_replies<=observer_replies+1;
end
task observer_access(input bit wr,input[3:0] off,input[31:0] x,output reg err,output reg[31:0] got);
 @(negedge h_clk);h_obs_req_valid=0;h_obs_rsp_ready=0;htick();
 @(negedge h_clk);h_obs_req_valid=1;h_obs_req_write=wr;h_obs_req_offset=off;h_obs_req_wdata=x;#1;
 if(!h_obs_req_ready)$fatal(1,"observer access without ready");htick();
 if(!h_obs_rsp_valid)$fatal(1,"observer response missing");
 err=h_obs_rsp_error;got=h_obs_rsp_rdata;
 @(negedge h_clk);h_obs_req_valid=0;h_obs_rsp_ready=1;htick();
 if(h_obs_rsp_valid)$fatal(1,"observer response not consumed");
 @(negedge h_clk);h_obs_rsp_ready=0;
endtask
`endif
task guest(input bit wr,word_mode,input[4:0] port,input[15:0] data,output reg[15:0] got);
 int n;
 @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;#1;
 if(!req_ready)$fatal(1,"guest request not ready");tick();
 n=0;while(!rsp_valid)begin tick();n++;if(n>100)$fatal(1,"guest timeout");end
 if(rsp_error)$fatal(1,"guest bus error port %d",port);got=rsp_rdata;
 @(negedge clk);req_valid=0;rsp_ready=1;tick();if(rsp_valid)$fatal(1,"guest response not consumed");
 @(negedge clk);rsp_ready=0;
endtask
// Same documented guest configuration used by independent full RTL
// fixture, but all packet/admin operations originate in the C driver.
reg[15:0] gg;
task w(input[4:0] port,input[15:0] value);
 guest(1,0,port,value,gg);if(gg!=0)$fatal(1,"guest write result");
endtask
task configure;
 guest(0,0,31,0,gg);w(1,16'h46);w(2,16'h50);w(3,16'h4e);w(4,16'h40);w(5,60);w(6,0);
 w(12,4);w(0,16'h61);w(1,2);w(2,8'h41);w(3,8'h54);w(4,8'h16);w(5,0);w(6,1);w(7,16'h46);w(0,16'h22);w(15,16'h0b);
endtask
task descriptor(input[15:0] addr,count,input bit wr);
 w(14,1);w(8,{8'b0,addr[7:0]});w(9,{8'b0,addr[15:8]});
 w(10,{8'b0,count[7:0]});w(11,{8'b0,count[15:8]});w(0,wr?16'h12:16'h0a);
endtask
function automatic [7:0] pattern(input int i);pattern=(i*73)^(i>>4)^8'ha7;endfunction
task fixture(input[31:0] op,input[31:0] a,d,output reg[31:0] val);
 val=0;
 case(op)
  4:begin // independently supplied simulated peer proof
    @(negedge clk);peer_reset_confirmed=0;tick();
    @(negedge clk);peer_reset_confirmed=1;repeat(3)tick();
  end
  5:begin // fixture only, trusted session after actual admin OPEN
    if(!`NIC_CORE.admin.retained.nic.core.active||`NIC_CORE.admin.retained.nic.core.active_session!={a,d})
        $fatal(1,"fixture session not actually installed");
`ifdef ATLAS_MANAGED_INGRESS
    managed_grant({a,d});
`else
    @(negedge h_clk);h_authorized_session={a,d};h_lease_token++;h_service_authorized=1;h_ingress_fence=0;repeat(3)htick();
`endif
  end
  6:begin // service replacement, independently held source fences
    if(a==0)begin
`ifdef ATLAS_MANAGED_INGRESS
      managed_grant(h_authorized_session);
`else
      @(negedge h_clk);h_ingress_fence=1;repeat(3)htick();
      @(negedge h_clk);h_lease_token++;h_ingress_fence=0;repeat(3)htick();
`endif
    end else begin
      @(negedge a_clk);a_ingress_fence=1;repeat(3)atick();
      @(negedge a_clk);a_lease_lifetime=trusted_lifetime;a_lease_generation=trusted_generation;a_ingress_fence=0;repeat(3)atick();
    end
  end
  7:repeat(a)tick();
  8:begin guest(0,a[5],a[4:0],0,gg);val={16'b0,gg};end
  9:begin guest(1,a[5],a[4:0],d[15:0],gg);val={16'b0,gg};end
  10:begin descriptor(a[15:0],d[15:0],0);end
  11:begin descriptor(a[15:0],d[15:0],1);end
  12:case(a)
    0:val=packets;1:val=acks;2:val=offers;3:val=retires;4:val=htakes;5:val=hreplies;
    6:val=atakes;7:val=areplies;8:val={31'b0,irq};9:val={31'b0,h_drained};
    10:val={31'b0,host_fault};default:$fatal(1,"unknown counter");
  endcase
  13:begin // independently injected device reset/transport loss
`ifdef ATLAS_MANAGED_INGRESS
    @(negedge h_clk);h_external_fence=1;repeat(2)htick();
    @(negedge clk);a_ingress_fence=1;
`else
    @(negedge clk);a_ingress_fence=1;h_ingress_fence=1;h_service_authorized=0;
`endif
    #1;hps_reset_active=1;#2;hps_reset_active=0;
    repeat(40)tick();
    @(negedge a_clk);a_lease_lifetime=trusted_lifetime;a_lease_generation=trusted_generation;a_ingress_fence=0;repeat(3)atick();
`ifdef ATLAS_MANAGED_INGRESS
    managed_grant(h_authorized_session);
`else
    @(negedge h_clk);h_lease_token++;h_service_authorized=1;h_ingress_fence=0;repeat(6)htick();
`endif
  end
`ifdef ATLAS_TAGGED_INGRESS
  14:begin // independently supplied stale requester tag: no downstream access
    @(negedge h_clk);packet_tags();h_req_lease^=64'h100000000;
    h_bus_req_valid=1;h_bus_req_write=1;h_bus_req_offset=0;h_bus_req_wdata=7;h_bus_rsp_ready=0;#1;
    if(h_bus_req_ready||!h_req_denied||`TAG_CORE.p_req_valid)$fatal(1,"stale requester admitted");
    repeat(2)htick();if(h_bus_rsp_valid||`TAG_CORE.p_rsp_valid)$fatal(1,"stale request reached packet adapter");
    @(negedge h_clk);h_bus_req_valid=0;packet_tags();htick();val=1;
  end
  15:begin // exact probe held against a wrong response-reader tag
    @(negedge h_clk);packet_tags();h_bus_req_valid=1;h_bus_req_write=0;h_bus_req_offset=0;h_bus_rsp_ready=0;#1;
    if(!h_bus_req_ready)$fatal(1,"tagged correctly authorized probe not ready");htick();
    @(negedge h_clk);h_bus_req_valid=0;h_rsp_lease^=64'h100000000;h_bus_rsp_ready=1;#1;
    if(h_bus_rsp_valid||h_bus_rsp_rdata!=0||`TAG_CORE.p_rsp_ready||!`TAG_CORE.p_rsp_valid)$fatal(1,"wrong response reader saw/consumed result");
    htick();@(negedge h_clk);packet_tags();#1;
    if(!h_bus_rsp_valid||h_bus_rsp_error||h_bus_rsp_rdata!=32'h4e4f3031)$fatal(1,"exact response reader lost probe");
    htick();@(negedge h_clk);h_bus_rsp_ready=0;val=1;
  end
  16:begin // independently captured fixture authority, not a bus register
    h_observe_identity={h_authorized_session,h_lease_token,h_boot_lifetime};
    h_observe_authorized=!`TAG_CORE.h_protected_fence;val={31'b0,h_observe_authorized};
  end
  17:begin if(a>5)$fatal(1,"bad authority word");val=h_observe_identity[a*32+:32];end
  18:begin // external provider explicitly binds expected tags, never copies live grant
    case(a)
      0:begin h_req_lifetime[31:0]=d;h_rsp_lifetime[31:0]=d;end
      1:begin h_req_lifetime[63:32]=d;h_rsp_lifetime[63:32]=d;end
      2:begin h_req_lease[31:0]=d;h_rsp_lease[31:0]=d;end
      3:begin h_req_lease[63:32]=d;h_rsp_lease[63:32]=d;end
      4:begin h_req_session[31:0]=d;h_rsp_session[31:0]=d;end
      5:begin h_req_session[63:32]=d;h_rsp_session[63:32]=d;end
      default:$fatal(1,"bad request tag word");
    endcase
    h_explicit_tags=1;
  end
`endif
`ifdef ATLAS_OBSERVED_INGRESS
  21:val=max_rx_source_wait;
  22:val=rx_byte_edges;
`endif
  default:$fatal(1,"unknown fixture command");
 endcase
endtask
integer rc;reg[31:0] op,a,d,result;reg err;
initial begin
 repeat(5)tick();@(negedge clk);rst=0;a_ingress_fence=0;a_service_authorized=1;
`ifdef ATLAS_OBSERVED_INGRESS
 @(negedge h_clk);h_observer_authorized=1;h_observer_fence=0;htick();
`endif
 configure();descriptor(16'h4000,60,1);
 for(int i=0;i<30;i++)guest(1,1,16,{pattern(i*2+1),pattern(i*2)},gg);
 w(7,16'h7f);
 @(negedge a_clk);a_lease_lifetime=trusted_lifetime;a_lease_generation=trusted_generation;repeat(3)atick();
 rc=$fscanf(32'h80000000,"%h %h %h",op,a,d);
 while(rc==3)begin
   err=0;result=0;
   if(op<4)bus_access(op[1],op[0],a[5:0],d,err,result);
`ifdef ATLAS_OBSERVED_INGRESS
   else if(op==19||op==20)observer_access(op==20,a[3:0],d,err,result);
`endif
   else fixture(op,a,d,result);
   $display("R %0d %08h",err,result);$fflush();
   rc=$fscanf(32'h80000000,"%h %h %h",op,a,d);
 end
 if(atakes!=areplies||htakes!=hreplies)$fatal(1,"unconsumed bus reply");
`ifdef ATLAS_OBSERVED_INGRESS
 if(observer_takes!=observer_replies)$fatal(1,"unconsumed observer reply");
`endif
 $finish;
end
initial begin if($test$plusargs("stress"))#500000000;else #150000000;$fatal(1,"watchdog");end
`undef NIC_CORE
endmodule
