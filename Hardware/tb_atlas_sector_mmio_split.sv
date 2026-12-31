// R4: compare the split stage tracker against the original shared operand
// for every sampled edge of real MMIO requests. No CPU/physical media.
`timescale 1ns/1ps
module tb_atlas_sector_mmio_split;
 logic clk=0,rst=1,cwr=0,hwr=0;
 logic [3:0] ca=0,ha=0;
 logic [15:0] cwd=0;
 logic [31:0] hwd=0;
 wire [15:0] cnew,cold;
 wire [31:0] hnew,hold;
 atlas_sector_mmio #(.SPLIT_CPU_STAGE(1)) dut(.clk(clk),.rst(rst),.cpu_write(cwr),.cpu_offset(ca),.cpu_wdata(cwd),.cpu_rdata(cnew),.hps_write(hwr),.hps_offset(ha),.hps_wdata(hwd),.hps_rdata(hnew));
 atlas_sector_mmio #(.SPLIT_CPU_STAGE(0)) old(.clk(clk),.rst(rst),.cpu_write(cwr),.cpu_offset(ca),.cpu_wdata(cwd),.cpu_rdata(cold),.hps_write(hwr),.hps_offset(ha),.hps_wdata(hwd),.hps_rdata(hold));
 int unsigned checks=0,edges=0,stage_writes=0,host_words=0;
 logic [31:0] random_state=32'h34ab129f;
 function automatic [31:0] next_r(input [31:0] x);
  x=x^(x<<13);x=x^(x>>17);x=x^(x<<5);return x;
 endfunction
 task compare;
  if({cnew,hnew}!=={cold,hold})$fatal(1,"output difference edge=%0d c=%h/%h h=%h/%h",edges,cnew,cold,hnew,hold);checks++;
  if({dut.transport.cpu_seen,dut.transport.host_seen,dut.transport.state,dut.transport.armed,dut.transport.req_id,dut.transport.req_session,dut.transport.req_lba,dut.transport.req_write,dut.transport.cpu_rejected,dut.transport.error_code,dut.transport.host_error}!=={old.transport.cpu_seen,old.transport.host_seen,old.transport.state,old.transport.armed,old.transport.req_id,old.transport.req_session,old.transport.req_lba,old.transport.req_write,old.transport.cpu_rejected,old.transport.error_code,old.transport.host_error})$fatal(1,"transport difference edge=%0d",edges);checks++;
  if({dut.cpu_index,dut.host_index,dut.cpu_read_valid,dut.host_read_valid,dut.cpu_rej,dut.host_rej,dut.lba,dut.host_session,dut.host_id}!=={old.cpu_index,old.host_index,old.cpu_read_valid,old.host_read_valid,old.cpu_rej,old.host_rej,old.lba,old.host_session,old.host_id})$fatal(1,"MMIO state difference edge=%0d",edges);checks++;
  if({dut.transport.ram_write,dut.transport.ram_access}!=={old.transport.ram_write,old.transport.ram_access})$fatal(1,"RAM protocol edge=%0d",edges);checks++;
  if(dut.transport.ram_access)begin
   if(dut.transport.ram_addr!==old.transport.ram_addr)$fatal(1,"RAM address difference");checks++;
   if(dut.transport.ram_write)begin if(dut.transport.ram_wdata!==old.transport.ram_wdata)$fatal(1,"RAM data difference");checks++;end
  end
 endtask
 task tick;
  #1;if(!rst)compare();
  if(!rst&&dut.transport.cpu_fire&&dut.transport.cpu_io_write)stage_writes++;
  if(!rst&&dut.transport.host_fire)host_words++;
  clk=1;#1;clk=0;#1;edges++;compare();
 endtask
 task cw(input [3:0] a,input [15:0] v);ca=a;cwd=v;cwr=1;hwr=0;tick();cwr=0;endtask
 task hw(input [3:0] a,input [31:0] v);ha=a;hwd=v;hwr=1;cwr=0;tick();hwr=0;endtask
 initial begin
  tick();rst=0;
  // Every index, duplicate and invalid select, all requests consecutive.
  hw(4,32'habcd1234);hw(6,0);cw(0,1);
  for(int n=0;n<256;n++)begin cw(4,16'((n*73)&255));cw(5,16'(n*19));cw(5,16'(n*21));end
  cw(4,16'h8000);cw(5,16'h7654);cw(2,16'h89ab);cw(3,16'h1234);cw(0,3);
  hw(5,dut.transport.req_id);hw(6,1);
  for(int n=0;n<256;n++)begin hw(7,32'((n*47)&255));end
  hw(6,2);cw(0,0);cw(0,2);hw(5,dut.transport.req_id);hw(6,1);
  for(int n=0;n<256;n++)begin hw(7,n);hw(8,32'(n*15));end
  hw(6,2);for(int n=0;n<256;n++)begin cw(4,16'(n));ca=5;tick();end
  cw(0,0);
  // Random arbitrary valid/malformed offsets, resets, simultaneous HPS
  // requests, command/INDEX/DATA interleavings. Legacy ready/bitmap
  // and accepted RAM data must remain exactly identical, not just status.
  for(int n=0;n<100000;n++)begin
   random_state=next_r(random_state);cwr=random_state[0];hwr=random_state[1];ca=random_state[5:2];ha=random_state[9:6];
   random_state=next_r(random_state);cwd=random_state[15:0];hwd=random_state;
   if(n%31==0)begin cwr=1;ca=0;cwd=16'(n%6);end
   if(n%17==0)begin cwr=1;ca=4;cwd=16'(n%256);end
   if(n%19==0)begin cwr=1;ca=5;end
   if(n%13==0)begin hwr=1;ha=6;hwd=32'(n%5);end
   if(n%11==0)begin hwr=1;ha=5;hwd=dut.transport.req_id;end
   if(n%7==0)begin hwr=1;ha=4;hwd=dut.transport.req_session;end
   rst=(n%4093==0);tick();rst=0;
  end
  if(stage_writes<512||host_words<512)$fatal(1,"insufficient protocol coverage %d %d",stage_writes,host_words);
  $display("PASS paired sector MMIO %0d edges %0d checks %0d CPU stage writes %0d host words",edges,checks,stage_writes,host_words);$finish;
 end
endmodule
