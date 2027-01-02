`timescale 1ns/1ps
module tb_atlas_office_dialog_page_stage;
 logic clk=0,rst=1,trusted_live=1,cpu_scope_live=1,cpu_capture_verified=0,cpu_release=0;
 logic [63:0] boot=77,generation=88;
 logic [15:0] owner=8,keyseq=9;
 logic [7:0] profile=1,mode=2;
 logic bank=1,save=0;
 logic [31:0] serial=1,ticket=1;
 logic [8:0] first=0;logic [2:0] rows=4;
 wire [253:0] trusted_context={boot,generation,owner,profile,mode,bank,save,serial,ticket,first,rows,keyseq};
 logic req_valid=0,rsp_ready=0;logic [2:0] req_op=0;logic [6:0] req_index=0;logic [15:0] req_data=0;
 logic [253:0] req_context=0;
 wire req_ready,rsp_valid,rsp_ok;wire [2:0] rsp_op;wire [6:0] rsp_index;wire [15:0] rsp_data;
 logic cpu_req_valid=0,cpu_rsp_ready=0;logic [6:0] cpu_index=0;
 wire cpu_req_ready,cpu_rsp_valid;wire [15:0] cpu_rsp_data;wire cpu_complete,cpu_page_verified,drained,fresh,fault,revoked;
 wire [2:0] state_code;
 atlas_office_dialog_page_stage dut(.*);
 int checks=0,cycles=0,transactions=0;
 logic [15:0] page[0:103];int i;
 task tick;begin #1;clk=1;#1;clk=0;#1;cycles++;end endtask
 task ck(input bit okay,input string msg);begin if(okay!==1'b1)$fatal(1,"%s state=%d req=%b rsp=%b fault=%b",msg,state_code,req_ready,rsp_valid,fault);checks++;end endtask
 task drain;integer n;begin n=0;while(!drained&&n<200)begin tick;n++;end ck(n<200,"drained only after actual scrub");for(integer j=0;j<104;j++)ck(dut.ram[j]===16'd0,"scrubbed RAM exact");end endtask
 task make_page;integer j;reg [15:0] sum;begin
  for(j=0;j<104;j++)page[j]=16'h0;
  page[0]=16'h5044;page[1]=1;page[2]=serial[15:0];page[3]=serial[31:16];page[4]=owner;page[5]=profile;page[6]=mode;
  page[7]=bank;page[8]=save;page[9]=keyseq;page[10]=4;page[11]=first;page[12]=rows;page[13]=7;
  for(j=17;j<33;j++)page[j]=16'h1020+j;
  page[33]=77;
  for(j=0;j<4;j++)begin page[36+j*17]=65+j;page[37+j*17]=46;page[38+j*17]=65;page[39+j*17]=83;page[40+j*17]=72;end
  sum=0;for(j=0;j<104;j++)sum=sum+page[j];page[35]=-sum;
 end endtask
 task host(input [2:0] op,input [6:0] idx,input [15:0] data,input [253:0] context_arg,input bit good,input [15:0] result);
  integer n;
  begin
   req_op=op;req_index=idx;req_data=data;req_context=context_arg;req_valid=1;
   n=0;while(!req_ready&&n<200)begin tick;n++;end ck(n<200,"host ready");tick;req_valid=0;
   n=0;while(!rsp_valid&&n<20)begin tick;n++;end ck(n<20,"bounded response");
   ck(rsp_op==op&&rsp_index==idx&&rsp_ok==good&&rsp_data==result,"exact host response");
   repeat(3)begin tick;ck(rsp_valid&&rsp_op==op&&rsp_index==idx&&rsp_ok==good&&rsp_data==result,"held response coherent");end
   rsp_ready=1;tick;rsp_ready=0;ck(!rsp_valid&&rsp_data==0,"consumed response");transactions++;
  end
 endtask
 task cmd(input [2:0] op,input [6:0] idx,input [15:0] data,input bit good,input [15:0] result);host(op,idx,data,trusted_context,good,result);endtask
 task start;begin make_page;cmd(1,0,0,1,0);end endtask
 task write_page;begin for(integer j=0;j<104;j++)cmd(2,j,page[j],1,0);end endtask
 task verify_page;begin for(integer j=0;j<104;j++)cmd(3,j,0,1,page[j]);end endtask
 task read_page;begin
  for(integer j=0;j<104;j++)begin
   cpu_index=j;cpu_req_valid=1;#0.01;ck(cpu_req_ready,"CPU exact index");tick;cpu_req_valid=0;
   ck(cpu_rsp_valid&&cpu_rsp_data==page[j]&&!cpu_complete,"CPU actual response");
   repeat(2)begin tick;ck(cpu_rsp_valid&&cpu_rsp_data==page[j],"held CPU sample");end
   cpu_rsp_ready=1;tick;cpu_rsp_ready=0;ck(!cpu_rsp_valid&&cpu_rsp_data==0,"consumed CPU sample");
  end
 end endtask
 task reset_stage;begin rst=1;tick;rst=0;tick;drain;ck(fresh&&!fault,"coordinated reset fresh");end endtask
 initial begin
  reset_stage;
  cpu_req_valid=1;tick;ck(!cpu_req_ready&&!cpu_rsp_valid&&!fault,"unpublished page hidden");cpu_req_valid=0;
  start;host(2,0,page[0],trusted_context^254'd1,0,0);write_page;verify_page;cmd(4,0,0,1,0);
  cpu_scope_live=0;cpu_req_valid=1;tick;ck(!cpu_req_ready&&!cpu_rsp_valid&&!fault,"unqualified reader denied");cpu_req_valid=0;cpu_scope_live=1;
  read_page;ck(cpu_complete&&!cpu_page_verified,"transport not native capture proof");
  cpu_capture_verified=1;tick;ck(cpu_page_verified,"independent verified capture");cpu_release=1;tick;cpu_release=0;cpu_capture_verified=0;drain;ck(!fresh&&!fault,"clean release");
  cmd(1,0,0,0,0);ck(!fault,"replayed serial cannot rearm");
  serial++;ticket++;start;cmd(2,0,page[0],1,0);cmd(2,0,page[0],0,0);drain;ck(fault,"duplicate write fenced");
  reset_stage;serial++;ticket++;start;cmd(4,0,0,0,0);drain;ck(fault,"premature publish fenced");
  reset_stage;serial++;ticket++;start;write_page;cmd(3,1,0,0,0);drain;ck(fault,"nonsequential readback fenced");
  reset_stage;serial++;ticket++;start;write_page;verify_page;cmd(4,0,0,1,0);
  cpu_req_valid=1;cpu_index=1;tick;cpu_req_valid=0;drain;ck(fault&&!cpu_complete,"wrong CPU index fenced");
  reset_stage;serial++;ticket++;start;cmd(2,0,page[0],1,0);trusted_live=0;#0.1;ck(!cpu_req_ready&&!cpu_rsp_valid,"withdraw masks immediately");tick;trusted_live=1;drain;
  ck(!fault,"normal withdrawal drains");cmd(1,0,0,0,0);serial++;ticket++;
  start;write_page;verify_page;cmd(4,0,0,1,0);
  cpu_index=0;cpu_req_valid=1;tick;cpu_req_valid=0;ck(cpu_rsp_valid,"held actual response");
  owner++;#0.1;ck(!cpu_rsp_valid&&cpu_rsp_data==0,"context drift masks response");tick;owner--;drain;ck(!cpu_complete,"context rebound cannot revive");
  serial++;ticket++;start;cmd(2,0,page[0]^1,0,0);drain;ck(fault,"header magic rejected");
  reset_stage;serial++;ticket++;start;page[103]^=1;
  for(i=0;i<103;i++)cmd(2,i,page[i],1,0);cmd(2,103,page[103],0,0);drain;ck(fault,"checksum rejected");
  reset_stage;serial++;ticket++;start;write_page;verify_page;cmd(4,0,0,1,0);read_page;
  cpu_release=1;tick;cpu_release=0;drain;ck(fault,"release without independent proof fenced");
  $display("PASS bounded page stage: %0d checks, %0d host transactions, %0d cycles",checks,transactions,cycles);$finish;
 end
endmodule
