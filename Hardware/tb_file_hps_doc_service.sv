`timescale 1ns/1ps
// TEST ONLY: actual relative HPS bus, two free-running clocks and
// actual guest mailbox ports. No direct writes into DUT state.
module tb_file_hps_doc_service;
 parameter integer H_HALF=3,C_HALF=5;
 parameter bit WITNESS_SNAP=1'b0;
 reg hc=0,dc=0,reset=1;always #H_HALF hc=~hc;always #C_HALF dc=~dc;
 reg access=1,owner_live=0,owner_recovered=1;
 reg [63:0] owner_boot=0,owner_lease=0;reg[15:0] owner=0;
 reg [7:0] addr=0;reg rd=0,wr=0;reg[3:0] be=15;
 reg[31:0] wd=0;wire[31:0] data;wire waitreq,host_quiescent;
 reg cv=0,cio=0,ciow=0;reg[2:0] cmd=0;reg[15:0] cwd=0;
 wire armed,fenced,req,crdy,crvalid,crej;wire[2:0] state;
 wire[63:0] boot,lease;wire[15:0] tag_owner,crd;wire[31:0] id;wire[8:0] cwords;
 atlas_file_hps_bulk_bridge #(.WITNESS_SNAP(WITNESS_SNAP)) dut(.h_clk(hc),.cpu_clk(dc),.reset(reset),.h_access(access),.cpu_reset(1'b0),
 .owner_live(owner_live),.owner_recovered(owner_recovered),.owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner),
 .avs_address(addr),.avs_read(rd),.avs_write(wr),.avs_byteenable(be),.avs_writedata(wd),.avs_readdata(data),.avs_waitrequest(waitreq),
 .cpu_cmd_valid(cv),.cpu_cmd(cmd),.cpu_io_valid(cio),.cpu_io_write(ciow),.cpu_wdata(cwd),
 .cpu_io_ready(crdy),.cpu_rvalid(crvalid),.cpu_rdata(crd),.cpu_rejected(crej),.cpu_words(cwords),
 .armed(armed),.state_code(state),.fenced(fenced),.req_valid(req),.req_boot(boot),.req_lease(lease),.req_owner(tag_owner),.req_id(id),.host_quiescent(host_quiescent));
 // Separate actual AFGE instance; grant identity comes from AFSB.
 reg ga=1,gr=0,gw=0;reg[4:0] gaddr=0;reg[3:0] gbe=15;reg[31:0] gwd=0;
 wire[31:0] gdata;wire gwait,gquiet,grant_active;wire[15:0] unused_echo;
 atlas_file_grant_hps grant(.h_clk(hc),.cpu_clk(dc),.reset(reset),.h_access(ga),.cpu_rst(1'b0),
 .transport_live(owner_live&&owner_recovered),.armed(armed),.fenced(fenced),.transport_boot(boot),.transport_lease(lease),.transport_owner(tag_owner),
 .avs_address(gaddr),.avs_read(gr),.avs_write(gw),.avs_byteenable(gbe),.avs_writedata(gwd),.avs_readdata(gdata),.avs_waitrequest(gwait),
 .hack_plus(1'b1),.native_scope(1'b1),.irq_context(1'b0),.cpu_select(1'b0),.cpu_read_intent(1'b0),.cpu_write_intent(1'b0),.cpu_offset(3'd0),
 .cpu_rdata(unused_echo),.grant_active(grant_active),.host_quiescent(gquiet));
 integer n;reg[63:0] op,a,b,c;reg[31:0] sampled;
 initial begin
  repeat(4)@(posedge hc);@(negedge hc);reset=0;
  n=$fscanf(32'h80000000,"%h %h %h %h",op,a,b,c);
  while(n==4)begin
   sampled=0;
   case(op)
    0:begin @(negedge hc);addr=a;wd=b;be=c;wr=1;@(posedge hc);#1;wr=0;end
    1:begin @(negedge hc);addr=a;be=c;rd=1;#1;for(integer j=0;waitreq&&j<500;j++)begin @(negedge hc);#1;end if(waitreq)$fatal(1,"bus wait exceeded");sampled=data;if(a==1&&c==15&&sampled[6]!==host_quiescent)$fatal(1,"AFSB quiet witness differs from status");@(posedge hc);#1;rd=0;end
    2:begin @(negedge dc);if(!grant_active)$fatal(1,"guest cmd lacks actual grant");cv=1;cmd=a;@(posedge dc);#1;cv=0;end
    3:begin @(negedge dc);if(!grant_active)$fatal(1,"guest write lacks actual grant");cio=1;ciow=1;cwd=a;@(posedge dc);#1;cio=0;end
    4:begin @(negedge dc);if(!grant_active)$fatal(1,"guest read lacks actual grant");cio=1;ciow=0;@(posedge dc);#1;cio=0;end
    5:begin @(negedge dc);owner_boot=a;owner_lease=b;owner=c[15:0];owner_live=1;owner_recovered=c[16];@(posedge dc);#1;end
    6:begin @(negedge dc);owner_live=a[0];@(posedge dc);#1;end
    7:begin @(negedge hc);access=a[0];@(posedge hc);#1;end
    8:begin reset=1;repeat(4)@(posedge hc);@(negedge hc);reset=0;end
    9:begin repeat(a)@(posedge hc);#1;end
    10:begin @(posedge dc);#1;end
    11:begin @(negedge hc);gaddr=a;gwd=b;gbe=c;gw=1;@(posedge hc);#1;gw=0;end
    12:begin @(negedge hc);gaddr=a;gbe=c;gr=1;#1;if(gwait)$fatal(1,"grant read stalled");sampled=gdata;if(a==1&&c==15&&sampled[6]!==gquiet)$fatal(1,"AFGE quiet mismatch");@(posedge hc);#1;gr=0;end
    13:begin @(negedge hc);ga=a[0];@(posedge hc);#1;end
    default:$fatal(1,"unknown fixture command");
   endcase
   $display("R %h %h %h %h %h %h %h %h %h %h %h %h %h",sampled,state,armed,fenced,req,id,boot,lease,tag_owner,cwords,crvalid,crd,$time);
   $fflush();
   n=$fscanf(32'h80000000,"%h %h %h %h",op,a,b,c);
  end
  $finish;
 end
endmodule
