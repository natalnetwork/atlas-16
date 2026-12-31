// Source-only routing test: the synthetic ROM deliberately exercises the
// protected scopes. ROM_TRUSTED is a TEST qualifier, not a digest proof.
`timescale 1ns/1ps
module tb_atlas_file_top_candidate #(parameter integer ENABLE=1, TRUST=1, BAD=0, EXPECTED_OWNER=7, REVOKE=0, H_HALF=7, STALE=0);
 logic clk=0,hclk=0;always #10 clk=~clk;always #H_HALF hclk=~hclk;
 logic [1:0] key=2'b10;logic hold=1,trust=STALE!=0,owner_live=1,haccess=1;
 logic [4:0] cmd=0;logic [16:0] addr=0;logic [15:0] data=0;
 wire ready,blocked,active,pending,load_fault;
 wire [16:0] written,verified;
 logic [7:0] a=0;
 logic ar=0,aw=0,gr=0,gw=0;
 logic [31:0] wd=0;
 wire [31:0] rd,gd;
 wire waitreq,gwait;
 wire owner_ok,grant,armed,service,echo,afsb_quiet,afge_quiet;
 tri [15:0] dq;
 atlas16_top #(.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(8),
  .OVERLAY_SELECTOR_FIXTURE(BAD!=0?16'h66c8:16'h64a0),.FILE_SERVICE_CANDIDATE(ENABLE)) dut(
  .CLOCK_50(clk),.KEY(key),.SW(4'd1),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),.SDRAM_DQ(dq),
  .HPS_LW_ADDR(5'd0),.HPS_LW_WDATA(32'd0),.HPS_LW_WRITE(1'b0),.HPS_LW_READ(1'b0),
  .OVERLAY_HOST_HOLD(hold),.OVERLAY_LOAD_CMD(cmd),.OVERLAY_LOAD_PAGES(4'd8),
  .OVERLAY_LOAD_ADDR(addr),.OVERLAY_LOAD_DATA(data),.OVERLAY_IMAGE_READY(ready),
  .OVERLAY_CPU_BLOCKED(blocked),.OVERLAY_LOAD_ACTIVE(active),.OVERLAY_VERIFY_PENDING(pending),
  .OVERLAY_LOADER_FAULT(load_fault),.OVERLAY_WRITTEN_WORDS(written),.OVERLAY_VERIFIED_WORDS(verified),
  .FILE_H_CLK(hclk),.FILE_H_ACCESS(haccess),.FILE_ROM_TRUSTED(trust),
  .FILE_OWNER_ENABLED(owner_live),.FILE_OWNER_RECOVERED(1'b1),
  .FILE_OWNER_BOOT(64'h0123456789abcdef),.FILE_OWNER_LEASE(64'h0000000012345678),.FILE_OWNER_ID(16'(EXPECTED_OWNER)),
  .FILE_AFSB_ADDR(a),.FILE_AFSB_READ(ar),.FILE_AFSB_WRITE(aw),.FILE_AFSB_BE(4'hf),.FILE_AFSB_WDATA(wd),
  .FILE_AFSB_RDATA(rd),.FILE_AFSB_WAIT(waitreq),
  .FILE_AFGE_ADDR(a[4:0]),.FILE_AFGE_READ(gr),.FILE_AFGE_WRITE(gw),.FILE_AFGE_BE(4'hf),.FILE_AFGE_WDATA(wd),
  .FILE_AFGE_RDATA(gd),.FILE_AFGE_WAIT(gwait),
  .FILE_OWNER_LIVE(owner_ok),.FILE_GRANT_ACTIVE(grant),.FILE_ARMED(armed),
  .FILE_SERVICE_ACTIVE(service),.FILE_ECHO_SCOPE(echo),.FILE_AFSB_QUIESCENT(afsb_quiet),.FILE_AFGE_QUIESCENT(afge_quiet));
 logic [15:0] rom[0:90111];
 string path;integer checks=0;
 task ck(input logic ok,input string msg);
  checks++;if(ok!==1'b1)$fatal(1,"%s pc=%h owner=%b armed=%b grant=%b service=%b echo=%b",msg,dut.cpu_pc,owner_ok,armed,grant,service,echo);
 endtask
 task tick;@(posedge clk);#1;endtask
 task load(input [4:0] c,input [16:0] n,input [15:0] w);
  @(negedge clk);cmd=c;addr=n;data=w;tick;
 endtask
 task hwrite(input bit g,input [7:0] regnum,input [31:0] value);
  @(negedge hclk);a=regnum;wd=value;aw=!g;gw=g;
  @(posedge hclk);#1;aw=0;gw=0;
 endtask
 task hread(input bit g,input [7:0] regnum,output [31:0] value);
  @(negedge hclk);a=regnum;ar=!g;gr=g;#1;
  for(integer n=0;(g?gwait:waitreq)&&n<50;n++)begin @(negedge hclk);#1;end
  ck(!(g?gwait:waitreq),"bounded HPS register read");value=g?gd:rd;if(regnum==1&&value[6]!==(g?afge_quiet:afsb_quiet))$fatal(1,"top quiet witness differs from actual status");@(posedge hclk);#1;ar=0;gr=0;
 endtask
 task hstatus(input bit g,input [31:0] mask,want);
  reg[31:0] val; integer count;
  count=0;hread(g,1,val);while((val&mask)!==want&&count<2000)begin hread(g,1,val);count++;end
  ck((val&mask)===want,$sformatf("HPS status %b %h mask %h want %h",g,val,mask,want));
 endtask
 task arm_offer(input bit accepted);
  reg[31:0] seq,val;
  hstatus(0,32'h70,32'h70);hwrite(0,18,0);hstatus(0,32'h32,2);
  hread(0,2,seq);hwrite(0,8,1);hwrite(0,9,32'h89abcdef);hwrite(0,10,32'h01234567);
  hwrite(0,11,32'h12345678);hwrite(0,12,0);hwrite(0,13,7);hwrite(0,14,0);hwrite(0,15,seq);
  hwrite(0,16,32'h474f2121);hstatus(0,4,4);
  hread(0,20,val);ck(val==seq,"exact AFSB sequence");
  hread(0,27,val);ck(val[3]==accepted&&val[6]==!accepted,"ARM accepted-edge result");
  hwrite(0,17,seq);hstatus(0,2,2);
  ck(armed==accepted,"CPU ARM state");
 endtask
 task frame_action(input [31:0] action,input [2:0] expected_state);
  reg[31:0] seq,val;
  hstatus(0,2,2);hread(0,2,seq);hwrite(0,8,action);hwrite(0,9,32'h89abcdef);hwrite(0,10,32'h01234567);
  hwrite(0,11,32'h12345678);hwrite(0,12,0);hwrite(0,13,7);hwrite(0,14,1);hwrite(0,15,seq);
  hwrite(0,16,32'h474f2121);hstatus(0,4,4);
  hread(0,20,val);ck(val==seq,"exact frame sequence");
  hread(0,25,val);ck(val==1,"exact frame ID");
  hread(0,27,val);ck(val[2:0]==expected_state&&val[3]&&!val[6],"actual frame reply");
  hwrite(0,17,seq);hstatus(0,2,2);
 endtask
 task epoch_offer;
  reg[31:0] seq,val;
  // AFGE starts inhibited while the CPU is held. Clear only when drained.
  hwrite(1,18,1);hstatus(1,32'h270,32'h70);
  hwrite(1,19,32'h434c5221);hwrite(1,18,0);hstatus(1,32'h3a,2);
  hread(1,2,seq);hwrite(1,8,seq);hwrite(1,9,32'h89abcdef);hwrite(1,10,32'h01234567);
  hwrite(1,11,32'h12345678);hwrite(1,12,0);hwrite(1,13,7);hwrite(1,14,32'h12345678);
  hwrite(1,16,32'h474f2121);hstatus(1,4,4);
  hread(1,20,val);ck(val==seq,"exact AFGE sequence");
  hread(1,21,val);ck(val==1,"actual grant accepted");
  hread(1,27,val);ck(val==32'h12345678,"actual epoch");
  hwrite(1,17,seq);hstatus(1,32'h186,2);ck(grant,"actual grant active");
 endtask
 reg[31:0] val;
 initial begin
  if(!$value$plusargs("fixture=%s",path))$fatal;
  $readmemh(path,rom);repeat(4)tick;@(negedge clk);key[0]=1;repeat(8)tick;
  if(BAD!=0)begin
   load(1,0,0);load(0,0,0);ck(!active&&!ready&&blocked&&load_fault,"invalid config held");
   hread(0,0,val);ck(val==0,"invalid AFSB inactive");hread(1,0,val);ck(val==0,"invalid AFGE inactive");
   $display("PASS file top invalid fixture %0d checks",checks);$finish;
  end
  load(1,0,0);ck(active&&!ready&&blocked,"begin");
  for(integer i=0;i<90112;i++)begin load(2,17'(i),rom[i]);ck(written==17'(i+1),"full load");end
  for(integer i=0;i<90112;i++)begin load(4,17'(i),rom[i]);ck(pending,"verify pending");load(0,0,0);ck(verified==17'(i+1),"verify");end
  load(8,0,0);ck(ready&&blocked,"publish");load(0,0,0);
  @(negedge clk);if(STALE==0)trust=TRUST!=0;repeat(4)tick;
  @(negedge clk);hold=0;repeat(400)tick;
  ck(dut.ram_inst.ram[100]==16'h1111,"actual native-scope fixture reached bank5");
  hread(0,0,val);ck(val==(ENABLE!=0?32'h41465342:0),"AFSB relative capability");
  hread(1,0,val);ck(val==(ENABLE!=0?32'h41464745:0),"AFGE relative capability");
  ck(owner_ok==(ENABLE!=0&&TRUST!=0&&EXPECTED_OWNER==7&&STALE==0)&&!armed&&!grant,"owner derived from retired CPU memory writes only");
  if(ENABLE==0||TRUST==0||EXPECTED_OWNER!=7||STALE!=0)begin
   if(ENABLE!=0)arm_offer(0);
   repeat(100)tick;ck(!owner_ok&&!service&&!echo&&!grant&&!armed,"failed qualification remains inactive");
   ck(dut.ram_inst.ram[101]==0&&dut.ram_inst.ram[102]==0,"no CRC or file status");
  end else begin
   ck(service&&!echo,"qualified bank5");
   arm_offer(1);ck(!grant,"ARM alone is insufficient");repeat(40)tick;
   ck(dut.ram_inst.ram[102]==0&&dut.ram_inst.ram[107]==0,"guest bank5 file/CRC status masked until grant");
   epoch_offer;repeat(20000)tick;
   ck({dut.ram_inst.ram[110],dut.ram_inst.ram[109]}==32'h81d0ef7c,"actual serial CRC32 through MMIO");
   ck(dut.ram_inst.ram[108]==282,"real CPU wrote every request word");
   frame_action(2,3);
   for(integer i=0;i<141;i++)begin
    hread(0,8'(32+i),val);
    ck(val=={16'(2*i+2),16'(2*i+1)},"exact captured request data through HPS");
   end
   for(integer i=0;i<31;i++)hwrite(0,8'(32+i),{16'(1002+2*i),16'(1001+2*i)});
   frame_action(6,5);repeat(4000)tick;
   for(integer i=0;i<62;i++)ck(dut.ram_inst.ram[200+i]==1001+i,"exact returned word through CPU mux");
   ck(dut.ram_inst.ram[101]==16'hc3f2&&dut.ram_inst.ram[102]==8,"CRC and AFSB via real read mux");
   ck(echo&&!service&&dut.ram_inst.ram[103]==1&&dut.ram_inst.ram[104]==7&&dut.ram_inst.ram[105]==16'h5678&&dut.ram_inst.ram[106]==16'h1234,"all grant reads via actual bank7 CPU and read mux");
   case(REVOKE)
    0:begin @(negedge clk);trust=0;#1;ck(!owner_ok&&!grant&&!echo,"ROM trust drop withdraws");end
    1:begin @(negedge clk);owner_live=0;#1;ck(!owner_ok&&!grant&&!echo,"owner enable drop withdraws");end
    2:begin @(negedge hclk);haccess=0;repeat(8)tick;ck(!grant,"HPS access drop withdraws");end
    3:begin @(negedge clk);hold=1;repeat(5)tick;ck(!owner_ok&&!grant&&!echo,"CPU hold withdraws");end
    default:$fatal;
   endcase
   repeat(300)tick;
   ck(!armed&&!grant,"revocation clears transport and grant");
   if(REVOKE!=3)ck(dut.ram_inst.ram[103]==0&&dut.ram_inst.ram[104]==0,"revocation clears readable echo");
   if(REVOKE==0)begin
    @(negedge clk);trust=1;repeat(20)tick;
    ck(!owner_ok&&!grant&&!armed,"running reassertion cannot requalify");
   end
  end
  $display("PASS file top enabled=%d trusted=%d owner=%d revoke=%d %0d checks",ENABLE,TRUST,EXPECTED_OWNER,REVOKE,checks);$finish;
 end
 initial begin #20000000;$fatal(1,"timeout");end
endmodule
