// AES2c isolated native CPU, actual bank-window/CPU stall adapter.
// DDR peer models delayed accepted transactions, not physical hardware.
`timescale 1ns/1ps
module tb_atlas_aes_window_transport;
 logic clk=0,rst=1,cpu_rst=1,running=0;
 wire [14:0] pc;wire [15:0] inst,addr,alu,bank_data;
 wire hold,owned,fault,valid,ri,wi,retire,we;
 wire qv,qr,qw,sv,sr,se,mv,mr,mw,rv,rr,re;
 wire [15:0] qa,qd,sd,md;wire [25:0] ma;
 reg [15:0] ram[0:32767],frames[0:133],want[0:20],want_table[0:66],want_cap[0:15],request[0:11],inactive_before[0:66];
 reg [1023:0] romfile,fixture;
 reg pending=0,rv_q=0,err=0,saved_error=0;reg [15:0] rd_q=0,saved_read=0;
 integer delay_count=0,clocks=0,retired=0,checks=0,writes=0,reads=0,trace=0,steps,oldret;
 integer seqs,seq,call,n,j,f,gen,active,ret_pc,entry_pc,init_pc,was_bank,changed,write_expected,old_reads,old_writes,total_calls=0,total_commits=0,total_clocks=0,idx,tmp_word;
 integer inject_at=0,mode_init=0,inject_count=0;
 hack_rom rom (.clk(clk),.pc(pc),.instruction(inst),.wr_addr(15'h0),.wr_data(16'h0),.wr_en(1'b0));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) cpu(.clk(clk),.rst(cpu_rst),.hold(hold),.instruction(inst),.mem_in(owned?bank_data:ram[addr]),.mem_out(alu),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 atlas_cpu_bank bridge(.clk(clk),.rst(rst),.cpu_rst(cpu_rst),.hack_plus(1'b1),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.mem_addr(addr),.mem_out(alu),.hold(hold),.bank_owned(owned),.bank_mem_in(bank_data),.fault(fault),.req_valid(qv),.req_ready(qr),.req_addr(qa),.req_write(qw),.req_wdata(qd),.rsp_valid(sv),.rsp_ready(sr),.rsp_rdata(sd),.rsp_error(se));
 atlas_bank_window window(.clk(clk),.rst(rst),.hack_plus(1'b1),.cpu_req_valid(qv),.cpu_req_ready(qr),.cpu_req_addr(qa),.cpu_req_write(qw),.cpu_req_wdata(qd),.cpu_rsp_valid(sv),.cpu_rsp_ready(sr),.cpu_rsp_rdata(sd),.cpu_rsp_error(se),.mem_req_valid(mv),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),.mem_req_wdata(md),.mem_rsp_valid(rv),.mem_rsp_ready(rr),.mem_rsp_rdata(rd_q),.mem_rsp_error(re));
 assign mr=!pending&&!rv_q&&clocks%3!=0;assign rv=rv_q;assign re=err;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input logic good,input string msg);begin checks++;if(good!==1'b1)$fatal(1,"%s seq=%0d call=%0d pc=%0d addr=%0d trace=%0d",msg,seq,call,pc,addr,trace);end endtask
 task reset_all;begin running=0;rst=1;cpu_rst=1;tick;rst=0;cpu_rst=0;window.bank_index=14'd17;window.write_protect=1;end endtask
 task start(input integer next_pc);begin running=0;cpu_rst=1;tick;cpu_rst=0;cpu.reg_pc=next_pc;cpu.reg_a=0;cpu.reg_d=0;cpu.execute_phase=0;trace=0;running=1;end endtask
 task execute;begin steps=0;while(pc!==ret_pc&&!fault&&steps<50000)begin tick;steps++;end ck(steps<50000,"bounded adapter");total_clocks+=steps;running=0;end endtask
 always @(posedge clk)begin
  clocks<=clocks+1;
  if(rst||cpu_rst)begin pending<=0;rv_q<=0;err<=0;end else begin
   if(mv&&mr)begin
    ck(running&&(ma[25:12]==220||ma[25:12]==221)&&ma[11:0]<67,"bounded table bank request");
    ck(window.write_protect==!mw,"protected read and unprotected write only");
    if(mode_init)ck(ma[25:12]==220&&trace<134&&ma[11:0]==trace%67&&mw==(trace<67),"exact cold init sequence");
    else if(trace<67)ck(ma[25:12]==220+was_bank&&!mw&&ma[11:0]==trace,"active source protected ascending read");
    else begin ck(ma[25:12]==221-was_bank&&trace<201&&ma[11:0]==trace%67&&mw==(trace<134),"inactive write then readback");
     if(mw&&!inject_at)ck(md===want_table[ma[11:0]],"exact inactive data");
    end
    idx=(ma[25:12]-220)*67+ma[11:0];
    if(mw)begin frames[idx]<=md;writes++;end else reads++;
    trace++;saved_error<=inject_at==trace;saved_read<=mw?0:frames[idx];pending<=1;delay_count<=2+clocks%3;
   end
   if(pending)begin if(delay_count>0)delay_count<=delay_count-1;else begin pending<=0;rv_q<=1;rd_q<=saved_read;err<=saved_error;end end
   if(rv_q&&rr)begin rv_q<=0;err<=0;end
  end
  if(running)begin
   if(hold)ck(!retire&&!we,"held instruction never retires");
   if(retire)retired++;
   if(we&&!owned)begin
    ck((addr>=41&&addr<=61)||(addr>=64&&addr<=99)||(addr>=111&&addr<=119)||(addr>=148&&addr<=161)||(addr>=512&&addr<=575),"local bounded writes");
    if(addr==41&&alu!=0)ck(window.bank_index==17&&window.write_protect,"result after selector restoration");
    if(addr==149&&ram[148]==1)ck(trace==201&&window.bank_index==17&&window.write_protect,"active publish after verified restore");
    ram[addr]<=alu;
   end
  end
 end
 function automatic [15:0] sum66;integer k;begin sum66=0;for(k=0;k<66;k++)sum66=sum66+frames[k];end endfunction
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry_pc)||!$value$plusargs("init=%d",init_pc)||!$value$plusargs("ret=%d",ret_pc))$fatal(1,"args");
  $readmemh(romfile,rom.rom_mem);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",seqs)!=1)$fatal(1,"fixture");
  reset_all();for(j=0;j<32768;j++)ram[j]=0;for(j=0;j<134;j++)frames[j]=16'hdead;
  for(j=0;j<16;j++)ram[64+j]=16'hdead;mode_init=1;start(init_pc);execute();for(j=0;j<16;j++)ck(ram[64+j]==0,"cold capture cleared");ck(!fault&&pc==ret_pc&&trace==134&&ram[148]==1&&ram[149]==0&&ram[41]==1,"cold init verified");
  for(j=0;j<67;j++)ck(frames[j]==0&&frames[67+j]==16'hdead,"only initialized bank A");
  mode_init=0;
  for(seq=0;seq<seqs;seq++)begin
   reset_all();for(j=0;j<32768;j++)ram[j]=0;for(j=0;j<134;j++)frames[j]=16'hdead;
   if($fscanf(f,"%d",n)!=1)$fatal(1,"sequence");
   for(j=0;j<67;j++)begin if($fscanf(f,"%h",tmp_word)!=1)$fatal(1,"initial table");frames[j]=tmp_word;end
   for(j=0;j<16;j++)begin if($fscanf(f,"%h",tmp_word)!=1)$fatal(1,"initial capture");ram[64+j]=tmp_word;end
   ram[148]=1;ram[149]=0;
   for(call=0;call<n;call++)begin
    for(j=0;j<12;j++)begin if($fscanf(f,"%h",request[j])!=1)$fatal(1,"request");if(j<9)ram[32+j]=request[j];else if(j<11)ram[62+j-9]=request[j];else ram[110]=request[j];end
    for(j=0;j<19;j++)if($fscanf(f,"%h",want[j])!=1)$fatal(1,"output");
    for(j=0;j<67;j++)if($fscanf(f,"%h",want_table[j])!=1)$fatal(1,"table");
    for(j=0;j<16;j++)if($fscanf(f,"%h",want_cap[j])!=1)$fatal(1,"capture");
    if($fscanf(f,"%d",changed)!=1)$fatal(1,"changed");
    was_bank=ram[149];for(j=0;j<67;j++)inactive_before[j]=frames[(1-was_bank)*67+j];
    for(j=0;j<64;j++)ram[512+j]=16'hbeef;ram[60]=16'hcafe;ram[61]=16'hcafe;
    old_reads=reads;old_writes=writes;start(entry_pc);execute();
    ck(!fault&&pc==ret_pc&&ram[148]==1&&window.bank_index==17&&window.write_protect,"completed and restored");
    ck(ram[149]==(changed?1-was_bank:was_bank)&&trace==(changed?201:67),"transaction counts and active selector");
    ck(reads-old_reads==(changed?134:67)&&writes-old_writes==(changed?67:0),"exact read/write counts");
    for(j=0;j<19;j++)ck(ram[41+j]===want[j],"result");
    for(j=0;j<67;j++)begin ck(frames[ram[149]*67+j]===want_table[j],"authoritative snapshot");if(!changed)ck(frames[(1-was_bank)*67+j]===inactive_before[j],"inactive unchanged");end
    for(j=0;j<16;j++)ck(ram[64+j]===want_cap[j],"capture exact");
    total_calls++;total_commits+=changed;
   end
  end
  // Backend explicitly errors after first inactive write: CPU bridge holds
  // permanently (until shared reset); old table remains authoritative.
  reset_all();for(j=0;j<32768;j++)ram[j]=0;for(j=0;j<67;j++)begin frames[j]=0;frames[j+67]=16'hdead;end
  ram[148]=1;ram[149]=0;ram[32]=1;ram[33]=1;ram[35]=15;ram[36]=20;ram[37]=40;ram[38]=400;ram[39]=300;ram[62]=120;ram[63]=80;was_bank=0;inject_at=68;start(entry_pc);execute();
  ck(fault&&hold&&trace==68&&ram[149]==0&&ram[41]==0,"backend fault holds CPU before result/publication");for(j=0;j<67;j++)ck(frames[j]==0,"old table unchanged after hardware error");
  $display("PASS native Window transport RTL %0d calls, %0d commits, %0d checks, %0d retires, %0d clocks, %0d reads, %0d writes, backend fault failstop",total_calls,total_commits,checks,retired,total_clocks,reads,writes);$finish;
 end
endmodule
