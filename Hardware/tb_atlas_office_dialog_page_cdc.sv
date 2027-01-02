`timescale 1ns/1ps
module tb_atlas_office_dialog_page_cdc #(parameter integer H=7,C=5);
 logic h_clk=0,c_clk=0,reset=1,h_run=1,c_run=1,h_live=1,c_live=1;
 always #H if(h_run)h_clk=~h_clk;
 always #C if(c_run)c_clk=~c_clk;
 logic [63:0] h_boot=77,c_boot=77,h_generation=88,c_generation=88;
 logic [15:0] h_owner=8,c_owner=8,h_keyseq=9,c_keyseq=9;
 logic [7:0] h_profile=1,c_profile=1,h_mode=2,c_mode=2;
 logic h_bank=1,c_bank=1,h_save=0,c_save=0;
 logic [31:0] h_serial=1,c_serial=1,h_ticket=1,c_ticket=1;
 logic [8:0] h_first=0,c_first=0;logic [2:0] h_rows=4,c_rows=4;
 wire [253:0] h_context={h_boot,h_generation,h_owner,h_profile,h_mode,h_bank,h_save,h_serial,h_ticket,h_first,h_rows,h_keyseq};
 wire [253:0] c_context={c_boot,c_generation,c_owner,c_profile,c_mode,c_bank,c_save,c_serial,c_ticket,c_first,c_rows,c_keyseq};
 logic h_req_valid=0,h_rsp_ready=0;logic [2:0] h_req_op=0;logic [6:0] h_req_index=0;logic [15:0] h_req_data=0;logic [31:0] h_req_nonce=0;
 wire h_req_ready,h_req_denied,h_rsp_valid,h_rsp_ok,h_drained,h_fresh,h_fenced;
 wire [2:0] h_rsp_op;wire [6:0] h_rsp_index;wire [15:0] h_rsp_data;wire [31:0] h_rsp_nonce;
 logic cpu_scope_live=1,cpu_req_valid=0,cpu_rsp_ready=0,cpu_capture_verified=0,cpu_release=0;logic [6:0] cpu_index=0;
 wire cpu_req_ready,cpu_rsp_valid,cpu_complete,cpu_page_verified,c_drained,c_fresh,c_fault,c_revoked;
 wire [15:0] cpu_rsp_data;
 atlas_office_dialog_page_cdc dut(.*);
 int checks=0,transactions=0;logic [31:0] nonce=0;logic [15:0] page[0:103];
 task ck(input bit okay,input string msg);begin if(okay!==1'b1)$fatal(1,"%s hready=%b hrvalid=%b hr_ok=%b hfence=%b cdrain=%b",msg,h_req_ready,h_rsp_valid,h_rsp_ok,h_fenced,c_drained);checks++;end endtask
 task hs;begin @(posedge h_clk);#0.1;end endtask
 task cs;begin @(posedge c_clk);#0.1;end endtask
 task both;integer i;begin i=0;while((!h_drained||!c_drained)&&i<1000)begin hs;i++;end ck(i<1000,"joint drain");end endtask
 task restart;begin reset=1;repeat(5)hs;reset=0;nonce=0;h_req_nonce=0;h_req_valid=0;h_rsp_ready=0;cpu_req_valid=0;cpu_rsp_ready=0;cpu_release=0;cpu_capture_verified=0;
   h_live=1;c_live=1;cpu_scope_live=1;c_run=1;h_run=1;both;ck(h_fresh&&c_fresh&&!h_fenced,"coordinated freshness");end endtask
 task next_page;begin h_serial++;c_serial=h_serial;h_ticket++;c_ticket=h_ticket;end endtask
 task make_page;integer j;reg [15:0] sum;begin
  for(j=0;j<104;j++)page[j]=0;
  page[0]=16'h5044;page[1]=1;page[2]=h_serial;page[3]=h_serial>>16;page[4]=h_owner;page[5]=h_profile;page[6]=h_mode;
  page[7]=h_bank;page[8]=h_save;page[9]=h_keyseq;page[10]=4;page[11]=h_first;page[12]=h_rows;page[13]=7;
  for(j=17;j<33;j++)page[j]=16'habcd+j;page[33]=72;
  for(j=0;j<4;j++)begin page[36+j*17]=65+j;page[37+j*17]=46;page[38+j*17]=65;page[39+j*17]=83;page[40+j*17]=72;end
  sum=0;for(j=0;j<104;j++)sum=sum+page[j];page[35]=-sum;
 end endtask
 task issue(input [2:0] op,input [6:0] idx,input [15:0] data);
  integer n;begin @(negedge h_clk);h_req_op=op;h_req_index=idx;h_req_data=data;nonce++;h_req_nonce=nonce;h_req_valid=1;
   #0.1;n=0;while(!h_req_ready&&n<500)begin @(negedge h_clk);#0.1;n++;end
   ck(n<500&&!h_req_denied,"HPS command accepted");hs;@(negedge h_clk);h_req_valid=0;
  end endtask
 task reply(input bit ok,input [15:0] value);integer n;begin
   n=0;while(!h_rsp_valid&&n<500)begin hs;n++;end ck(n<500,"bounded CDC reply");
   ck(h_rsp_ok==ok&&h_rsp_nonce==nonce&&h_rsp_op==h_req_op&&h_rsp_index==h_req_index&&h_rsp_data==value,"exact reply");
 end endtask
 task consume;begin @(negedge h_clk);h_rsp_ready=1;hs;@(negedge h_clk);h_rsp_ready=0;ck(!h_rsp_valid&&h_rsp_data==0,"consumed reply masked");transactions++;end endtask
 task command(input [2:0] op,input [6:0] idx,input [15:0] d,input bit ok,input [15:0] value);begin
   issue(op,idx,d);reply(ok,value);repeat(2)begin hs;reply(ok,value);end consume;
 end endtask
 task stage;begin
  make_page;command(1,0,0,1,0);
  for(integer j=0;j<104;j++)command(2,j,page[j],1,0);
  for(integer j=0;j<104;j++)command(3,j,0,1,page[j]);
  command(4,0,0,1,0);
  ck(!h_drained&&!c_drained,"staged until CPU completed verified release");
 end endtask
 task read_all;begin
  for(integer j=0;j<104;j++)begin
   @(negedge c_clk);cpu_index=j;cpu_req_valid=1;#0.1;ck(cpu_req_ready,"CPU ordered read");cs;@(negedge c_clk);cpu_req_valid=0;
   ck(cpu_rsp_valid&&cpu_rsp_data==page[j],"CPU exact page data");
   repeat(2)begin cs;ck(cpu_rsp_valid&&cpu_rsp_data==page[j],"held CPU data");end
   @(negedge c_clk);cpu_rsp_ready=1;cs;@(negedge c_clk);cpu_rsp_ready=0;ck(!cpu_rsp_valid&&cpu_rsp_data==0,"CPU consume");
  end
  ck(cpu_complete&&!cpu_page_verified,"no proof of native copy yet");
 end endtask
 task release_page;begin cpu_capture_verified=1;cs;ck(cpu_page_verified,"actual capture proof");cpu_release=1;cs;cpu_release=0;cpu_capture_verified=0;both;ck(!h_fresh&&!c_fresh&&!h_fenced,"known clean completion");end endtask
 initial begin
  repeat(4)hs;restart;
  stage;read_all;release_page;next_page;stage;read_all;release_page;
  // HPS stale nonce cannot launch, no data or change.
  @(negedge h_clk);h_req_nonce=nonce;h_req_valid=1;#0.1;ck(h_req_denied&&!h_req_ready,"duplicate nonce denied");hs;@(negedge h_clk);h_req_valid=0;
  restart;next_page;c_owner++;make_page;command(1,0,0,0,0);repeat(10)hs;ck(h_fenced&&!cpu_req_ready,"mismatched domains fenced");c_owner--;
  restart;next_page;make_page;command(1,0,0,1,0);issue(2,0,page[0]);reply(1,0);h_live=0;#0.1;ck(!h_rsp_ok&&h_rsp_data==0,"HPS loss masks held result");repeat(8)hs;consume;
  repeat(250)cs;ck(c_drained&&c_revoked&&h_fenced,"propagated revoke scrubs");
  restart;next_page;stage;@(negedge c_clk);cpu_index=0;cpu_req_valid=1;cs;@(negedge c_clk);cpu_req_valid=0;ck(cpu_rsp_valid,"CPU response held");
  c_live=0;#0.1;ck(!cpu_rsp_valid&&cpu_rsp_data==0,"CPU context loss masks held data");repeat(250)cs;repeat(8)hs;ck(c_drained&&h_fenced,"CPU revoke fences HPS");
  restart;next_page;make_page;@(negedge c_clk);c_run=0;issue(1,0,0);repeat(20)hs;ck(!h_rsp_valid&&!h_drained,"stopped CPU no fabricated response");
  reset=1;repeat(5)hs;ck(!h_rsp_valid&&!cpu_rsp_valid,"coordinated reset masks both");reset=0;c_run=1;nonce=0;h_req_nonce=0;both;ck(h_fresh&&c_fresh,"fresh after both resume");
  next_page;stage;read_all;release_page;
  $display("PASS dialog page CDC H/C=%0d/%0d: %0d checks, %0d HPS transactions",H,C,checks,transactions);$finish;
 end
 initial begin #30000000;$fatal(1,"watchdog");end
endmodule
