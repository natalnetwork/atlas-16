// Paired actual CPUs + actual single-sector MMIO/transport.
// The only candidate difference is independent sector write DATA.
// Preserve all legacy pure/RMW opcodes, retirement and host arbitration.
`timescale 1ns/1ps
module tb_atlas_cpu_sector_store;
 logic clk=0,rst=1,hold=0,plus=1,bank_owned=0,overlay=0,allow_local=1;
 logic [15:0] instruction=0,protected_data=16'h1234;
 logic hwr=0;logic [3:0] ha=0;logic [31:0] hwd=0;
 wire [15:0] addr0,addr1,out0,out1,sep,rd0,rd1;
 wire [14:0] pc0,pc1;
 wire mw0,mw1,ri0,ri1,wi0,wi1,ret0,ret1;
 wire sel0=plus&&addr0>=16'h6480&&addr0<=16'h6486;
 wire sel1=plus&&addr1>=16'h6480&&addr1<=16'h6486;
 wire [15:0] mem0=sel0?rd0:protected_data,mem1=sel1?rd1:protected_data;
 wire wr0=mw0&&sel0&&!rst&&!bank_owned&&!overlay&&allow_local;
 wire wr1=mw1&&sel1&&!rst&&!bank_owned&&!overlay&&allow_local;
 wire [31:0] hr0,hr1;
 hack_cpu #(.STALLABLE(1)) old(.clk(clk),.rst(rst),.hold(hold),.instruction(instruction),
  .mem_in(mem0),.mem_out(out0),.mem_addr(addr0),.mem_write(mw0),.mem_read_intent(ri0),
  .mem_write_intent(wi0),.retire(ret0),.pc(pc0),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 hack_cpu #(.STALLABLE(1),.SECTOR_STORE(1)) candidate(.clk(clk),.rst(rst),.hold(hold),.instruction(instruction),
  .mem_in(mem1),.mem_out(out1),.mem_addr(addr1),.mem_write(mw1),.mem_read_intent(ri1),
  .mem_write_intent(wi1),.retire(ret1),.pc(pc1),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0),
  .sector_mem_in(rd1),.sector_store_data(sep));
 atlas_sector_mmio old_sector(.clk(clk),.rst(rst),.cpu_write(wr0),.cpu_offset(addr0[3:0]),
  .cpu_wdata(out0),.cpu_rdata(rd0),.hps_write(hwr),.hps_offset(ha),.hps_wdata(hwd),.hps_rdata(hr0));
 atlas_sector_mmio new_sector(.clk(clk),.rst(rst),.cpu_write(wr1),.cpu_offset(addr1[3:0]),
  .cpu_wdata(sep),.cpu_rdata(rd1),.hps_write(hwr),.hps_offset(ha),.hps_wdata(hwd),.hps_rdata(hr1));
 integer edges=0,checks=0,writes=0,rmw=0,hostwords=0,ramwrites=0,held=0;
 logic [31:0] seed=32'h5cb71a16;
 function automatic [31:0] next_r(input [31:0] x);x=x^(x<<13);x=x^(x>>17);return x^(x<<5);endfunction
 task compare;
   if({addr0,out0,pc0,mw0,ri0,wi0,ret0,old.reg_a,old.reg_d}!==
      {addr1,out1,pc1,mw1,ri1,wi1,ret1,candidate.reg_a,candidate.reg_d})$fatal(1,"architectural difference e=%d",edges);checks++;
   if(wr0!==wr1)$fatal(1,"write strobe difference");checks++;
   if(wr1&&sep!==out0)$fatal(1,"sector operand difference e=%d inst=%h A=%h M=%h old=%h new=%h",edges,instruction,addr1,rd1,out0,sep);checks++;
   if({rd0,hr0}!=={rd1,hr1})$fatal(1,"sector output difference e=%d",edges);checks++;
   if({old_sector.transport.state,old_sector.transport.armed,old_sector.transport.cpu_seen,old_sector.transport.host_seen,
       old_sector.transport.req_id,old_sector.transport.req_session,old_sector.transport.req_lba,old_sector.transport.req_write,
       old_sector.transport.error_code,old_sector.transport.host_error,old_sector.transport.cpu_rejected,
       old_sector.lba,old_sector.cpu_index,old_sector.host_index,old_sector.cpu_rej,old_sector.host_rej,
       old_sector.cpu_read_valid,old_sector.host_read_valid}!==
      {new_sector.transport.state,new_sector.transport.armed,new_sector.transport.cpu_seen,new_sector.transport.host_seen,
       new_sector.transport.req_id,new_sector.transport.req_session,new_sector.transport.req_lba,new_sector.transport.req_write,
       new_sector.transport.error_code,new_sector.transport.host_error,new_sector.transport.cpu_rejected,
       new_sector.lba,new_sector.cpu_index,new_sector.host_index,new_sector.cpu_rej,new_sector.host_rej,
       new_sector.cpu_read_valid,new_sector.host_read_valid})$fatal(1,"sector state difference e=%d",edges);checks++;
   if({old_sector.transport.ram_write,old_sector.transport.ram_access}!==
      {new_sector.transport.ram_write,new_sector.transport.ram_access})$fatal(1,"sector RAM control difference");checks++;
   if(old_sector.transport.ram_access)begin
      if(old_sector.transport.ram_addr!==new_sector.transport.ram_addr)$fatal(1,"sector index differs");checks++;
      if(old_sector.transport.ram_write)begin
        if(old_sector.transport.ram_wdata!==new_sector.transport.ram_wdata)$fatal(1,"sector RAM write differs");checks++;
      end
   end
 endtask
 task tick;
   #2;if(!rst)begin compare();
    if(wr1)begin writes++;if(ri1)rmw++;end
    if(new_sector.transport.host_fire)hostwords++;
    if(new_sector.transport.ram_write)ramwrites++;
    if(hold)begin held++;if(mw1)$fatal(1,"held store retired");end
   end
   clk=1;#2;clk=0;#2;edges++;compare();
 endtask
 task inst(input [15:0] v);instruction=v;hwr=0;tick();endtask
 task load_d(input [15:0] v);
   if(v[15])begin inst(~v&16'h7fff);inst(16'hec10);inst(16'he350);end
   else begin inst(v);inst(16'hec10);end
 endtask
 task cw(input [3:0] off,input [15:0] v);load_d(v);inst(16'h6480+{12'b0,off});inst(16'he308);endtask
 task hw(input [3:0] off,input [31:0] v);instruction=0;ha=off;hwd=v;hwr=1;tick();hwr=0;endtask
 logic [15:0] prior;
 initial begin
  tick();rst=0;
  // Real write request, full stage and host capture.
  hw(4,32'habcd1234);hw(6,0);cw(0,1);
  for(int n=0;n<256;n++)begin cw(4,16'(n));cw(5,16'(n*271+7));end
  cw(2,16'h89ab);cw(3,16'h1234);cw(0,3);
  hw(5,new_sector.transport.req_id);hw(6,1);
  for(int n=0;n<256;n++)hw(7,n);
  hw(6,2);cw(0,0);
  // Real read request and indexed read response, then nonzero RMW.
  cw(0,2);hw(5,new_sector.transport.req_id);hw(6,1);
  for(int n=0;n<256;n++)begin hw(7,n);hw(8,32'hb900+n);end
  hw(6,2);cw(4,42);inst(16'h6485);inst(16'hfc10);
  if(candidate.reg_d!==16'hb92a)$fatal(1,"actual sector readback missing");
  inst(16'h6484);inst(16'hfdc8); // M=M+1, current index +1
  if(new_sector.cpu_index!==43)$fatal(1,"RMW index result");
  inst(16'h6485);inst(16'hfc10);
  if(candidate.reg_d!==16'hb92b)$fatal(1,"RMW selected wrong index");
  cw(0,0);
  // All 64 raw ALU control encodings, both A and M select; high A bit
  // aliases the same 15-bit sector address but is still a full ALU operand.
  for(int n=0;n<64;n++)begin
   cw(0,1);cw(4,16'(n));
   load_d(16'(n*1103+19));inst(16'h6485);
   for(int a=0;a<2;a++)begin
    for(int comp=0;comp<64;comp++)begin
     instruction={3'b111,1'(a),6'(comp),3'b001,3'b000};hwr=0;
     seed=next_r(seed);protected_data=seed[15:0];tick();
    end
   end
   inst(16'h1b7a);inst(16'hec60); // A=!A = 0xe485
   // Sector high-A alias must retain full A arithmetic.
   instruction={4'b1110,6'b110000,3'b001,3'b000};tick();
   cw(0,0);
  end
  // Independent protected read data cannot reach the dedicated sector
  // value. This probes an M-instruction at a non-sector address: ALU
  // output can change, dedicated value cannot, and no sector write.
  inst(16'h66d0);instruction=16'hfc08;protected_data=16'h1111;#2;prior=sep;
  protected_data=16'h2222;#2;
  if(sep!==prior||out1!==16'h2222||wr1)$fatal(1,"unrelated read path leaked to store");checks++;
  // Arbitrary retirements, dual dest, jumps, stalled/denied stores and
  // simultaneous untrusted file-data changes and HPS requests.
  for(int n=0;n<2048;n++)begin
   seed=next_r(seed);load_d(seed[15:0]);inst(16'h6480+16'(n%7));
   seed=next_r(seed);instruction={3'b111,seed[0],seed[6:1],3'(1|int'(seed[8:7]<<1)),seed[11:9]};
   protected_data=seed[15:0];hwr=seed[16];ha=seed[20:17];hwd=seed;
   hold=(n%13==0);bank_owned=(n%17==0);overlay=(n%19==0);allow_local=(n%23!=0);plus=(n%29!=0);
   rst=(n%173==0);tick();
   hold=0;bank_owned=0;overlay=0;allow_local=1;plus=1;rst=0;hwr=0;
  end
  // Exact cancellation wins vs simultaneous host terminal request.
  rst=1;tick();rst=0;hw(4,32'h12345678);hw(6,0);cw(0,2);
  hw(5,new_sector.transport.req_id);hw(6,1);load_d(4);inst(16'h6480);
  instruction=16'he308;ha=6;hwd=2;hwr=1;tick();hwr=0;
  if(new_sector.transport.error_code!==5)$fatal(1,"cancel did not dominate host action");
  if(writes<8000||rmw<4000||hostwords<512||ramwrites<256||held<100)
     $fatal(1,"coverage insufficient %d %d %d %d %d",writes,rmw,hostwords,ramwrites,held);
  $display("PASS paired CPU sector store %0d edges %0d checks %0d writes %0d RMW %0d host words %0d RAM writes %0d holds",edges,checks,writes,rmw,hostwords,ramwrites,held);
  $finish;
 end
endmodule
