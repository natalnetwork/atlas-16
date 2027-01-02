`timescale 1ns/1ps
// Actual complete protected ROM overlay and CPU-retired capture of stage
// RAM. Host fixture fills through the same ordered stage protocol; no
// page words are preseeded in native RAM and no graphics/file operation.
module tb_atlas_native_office_dialog_capture_cosim #(
 parameter integer H=7,C=5,ENTRY=-1,ZERO_PC=-1,INDEX_PC=-1,DATA_PC=-1,STORE_PC=-1,
 READBACK_PC=-1,ACK_PC=-1,EXIT_PC=-1,STOP_PC=-1,GUI_ENTRY=-1,GUI_DRAW=-1,GUI_TRAP=-1,GUI_DENIED=-1
);
 localparam integer BASE=26336;
 logic clk=0,h_clk=0,rst=1,capreset=1,run_cpu=0,store_hold=1;
 logic [15:0] rom[0:90111],ram[0:16383],page[0:103],initial_ram[0:16383];
 wire [14:0] pc;wire [15:0] addr,dout,insn,verified_data,selector_rdata,window_rdata;
 wire we,retire,ri,wi,image_ready,store_blocked,load_active,store_fault,selector_fault;
 wire [2:0] sel;wire [16:0] written_words,verified_words;wire [3:0] published_pages;
 logic [4:0] load_cmd=0;logic [16:0] load_addr=0;logic [15:0] load_data=0;
 wire [15:0] local_data=addr<16384?ram[addr]:addr==25760?selector_rdata:
    (addr>=BASE&&addr<BASE+4)?window_rdata:16'd0;
 atlas_instruction_overlay #(.MAX_PAGES(8)) iram(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),.host_hold(store_hold),
  .load_cmd(load_cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(store_blocked),
  .load_active(load_active),.loader_fault(store_fault),.written_words(written_words),.verified_words(verified_words),
  .verified_read_data(verified_data),.published_pages(published_pages),.pc(pc),.instruction(insn),
  .selector_write(retire&&we&&addr==25760),.selector_wdata(dout),.selector_rdata(selector_rdata),.selected_page(sel),
  .selector_fault(selector_fault),.irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(!run_cpu||store_blocked),.instruction(insn),
  .mem_in(local_data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),
  .mem_read_intent(ri),.mem_write_intent(wi),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 logic notice_live=1,gate_owned=1,irq_context=0;
 logic [63:0] boot=77,generation=88;
 logic [15:0] owner=8,keyseq=9;
 logic [7:0] profile=1,mode=2;
 logic bank=1,save=0;
 logic [31:0] serial=1,ticket=1;
 logic [8:0] first=0;logic [2:0] rows=4;
 wire [253:0] context_value={boot,generation,owner,profile,mode,bank,save,serial,ticket,first,rows,keyseq};
 logic [2:0] avs_address=0;logic [3:0] avs_byteenable=15;
 logic avs_read=0,avs_write=0;logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;wire avs_waitrequest,h_drained,h_fresh,h_fenced;
 logic h_live=1;
 always #H h_clk=~h_clk;
 always #C clk=~clk;
 wire stream_scope_live,stream_req_valid,stream_req_ready,stream_rsp_valid,stream_rsp_ready,stream_complete,capture_verified,capture_fault;
 wire [6:0] stream_index;wire [15:0] stream_rsp_data;
 wire page_verified,drained,fresh,stage_fault,revoked;wire [2:0] state_code;logic release_page=0;
 atlas_office_dialog_page_window hps_window(
  .h_clk(h_clk),.c_clk(clk),.reset(capreset),.h_access(1'b1),.h_live(h_live),.c_live(notice_live),
  .h_context(context_value),.c_context(context_value),.avs_address(avs_address),.avs_read(avs_read),
  .avs_write(avs_write),.avs_byteenable(avs_byteenable),.avs_writedata(avs_writedata),.avs_readdata(avs_readdata),
  .avs_waitrequest(avs_waitrequest),.h_drained(h_drained),.c_drained(drained),.h_fresh(h_fresh),.c_fresh(fresh),
  .h_fenced(h_fenced),.c_fault(stage_fault),.c_revoked(revoked),
  .cpu_scope_live(stream_scope_live),.cpu_req_valid(stream_req_valid),.cpu_index(stream_index),.cpu_req_ready(stream_req_ready),
  .cpu_rsp_valid(stream_rsp_valid),.cpu_rsp_ready(stream_rsp_ready),.cpu_rsp_data(stream_rsp_data),
  .cpu_capture_verified(capture_verified),.cpu_release(release_page),.cpu_complete(stream_complete),.cpu_page_verified(page_verified));
 assign state_code=hps_window.crossing.stage.state_code;
 atlas_office_dialog_page_cpu_window #(.BASE(BASE),.ENTRY(ENTRY),.ZERO_PC(ZERO_PC),.INDEX_PC(INDEX_PC),.DATA_PC(DATA_PC),
  .STORE_PC(STORE_PC),.READBACK_PC(READBACK_PC),.ACK_PC(ACK_PC),.EXIT_PC(EXIT_PC),.STOP_PC(STOP_PC)) window(
  .clk(clk),.reset(capreset),.cpu_rst(rst),.rom_trusted(image_ready),.hack_plus(1'b1),.code_protected(1'b1),
  .notice_live(notice_live),.gate_owned(gate_owned),.irq_context(irq_context),.context_value(context_value),
  .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.cpu_pc(pc),.selected_page(sel),.cpu_addr(addr),
  .cpu_wdata(dout),.cpu_rdata(local_data),.window_rdata(window_rdata),.stream_scope_live(stream_scope_live),
  .stream_req_valid(stream_req_valid),.stream_index(stream_index),.stream_req_ready(stream_req_ready),
  .stream_rsp_valid(stream_rsp_valid),.stream_rsp_ready(stream_rsp_ready),.stream_rsp_data(stream_rsp_data),
  .stream_complete(stream_complete),.capture_verified(capture_verified),.fault(capture_fault));
 reg [1023:0] romfile,fixture;
 int checks=0,clocks=0,cases=0,retired=0,stores=0,reads=0,acks=0,f,i,k,rc,scenario,pr,sv,fr,rw;
 logic [15:0] word;
 reg [63:0] op,a,b,c,d;reg [31:0] val;wire cpu_verified_bit=page_verified;
 task tick;begin @(negedge clk);#0.1;clocks++;end endtask
 task ck(input bit ok,input string msg);begin if(ok!==1'b1)$fatal(1,"%s case %0d scenario=%d PC=%0d addr=%0d phase=%d stage=%d",msg,cases,scenario,pc,addr,window.state,state_code);checks++;end endtask
 always @(posedge clk)if(run_cpu&&retire)begin
  retired<=retired+1;
  if(pc==DATA_PC)begin ck(ri&&!we&&addr==BASE+2&&local_data==page[reads],"exact source retired read");reads<=reads+1;end
  if(pc==ACK_PC)begin ck(we&&addr==BASE+3&&dout==acks,"ordered ACK");acks<=acks+1;end
  if(we&&addr<16384)begin
   ck((addr>=3616&&addr<3720)||(addr>=3724&&addr<=3731)||addr==9998,"writes confined to capture, parser and gate");
   if(addr>=3616&&addr<3720)begin
    ck(addr==3616+stores&&dout==page[stores],"exact native store");stores<=stores+1;
    if(!(scenario==2&&stores==5))ram[addr]<=dout;
   end else ram[addr]<=dout;
  end else if(we)ck(addr==BASE+1||addr==BASE+3||addr==25760,"only capture port and real selector gate");
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture))$fatal;
  $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f)$fatal;
  for(i=0;i<16384;i++)ram[i]=0;
  repeat(4)tick;rst=0;repeat(2)tick;load_cmd=1;tick;ck(load_active,"overlay begin");
  for(i=0;i<90112;i++)begin load_cmd=2;load_addr=i;load_data=rom[i];tick;end
  ck(written_words==90112&&!store_fault,"load all words");
  for(i=0;i<90112;i++)begin load_cmd=4;load_addr=i;load_data=rom[i];tick;load_cmd=0;tick;ck(verified_data===rom[i],"exact ROM readback");end
  load_cmd=8;tick;load_cmd=0;ck(image_ready&&published_pages==8&&verified_words==90112&&!store_fault&&sel==0,"publish");
  store_hold=0;tick;
  rc=$fscanf(f,"%d %d %d %d %d",scenario,pr,sv,fr,rw);
  ck(rc==5,"fixture");profile=pr;save=sv;first=fr;rows=rw;
  for(i=0;i<16384;i++)ram[i]=16'h2468;
  for(i=0;i<104;i++)begin if($fscanf(f,"%h",word)!=1)$fatal;page[i]=word;ram[3616+i]=0;end
  ram[3526]=16;ram[3525]=32;ram[155]=14;ram[20]=2;ram[2805]=2;ram[3610]=owner;ram[3611]=owner;
  ram[2804]=1;ram[2785]=1;ram[3000]=1;
  for(i=3523;i<=3529;i++)if(i!=3525&&i!=3526)ram[i]=0;
  ram[3545]=0;ram[3548]=0;ram[3547]=0;ram[3531]=0;ram[3562]=0;ram[3577]=0;ram[3614]=0;ram[3615]=0;ram[9926]=0;ram[14104]=0;ram[13744]=0;ram[13747]=0;
  ram[2806]=bank;ram[25]=146+save;ram[156]=keyseq;ram[3720]=serial[15:0];ram[3721]=serial[31:16];
  ram[3722]=first;ram[3723]=profile;
  if(scenario==1)ram[3616+5]=17;
  for(i=0;i<16384;i++)initial_ram[i]=ram[i];
  capreset=0;repeat(140)tick;ck(drained&&fresh&&h_drained&&h_fresh,"both domains fresh");
  rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  while(rc==5)begin
   @(negedge h_clk);#0.1;val=0;
   case(op)
    0:begin avs_address=a;avs_read=1;#0.1;val=avs_readdata;end
    1:begin avs_address=a;avs_write=1;avs_writedata=b;end
    9:val={24'd0,(state_code==5||state_code==6),cpu_verified_bit,capture_verified,stage_fault||revoked,fresh,h_fresh,drained,h_drained};
    10:begin
     @(negedge clk);#0.1;force iram.bank=3'd5;force dut.reg_pc=ENTRY[14:0];tick;release iram.bank;release dut.reg_pc;tick;
     ck(pc==ENTRY&&sel==5,"cold fixture entry");run_cpu=1;k=0;
     while(!(sel==0&&pc==GUI_ENTRY)&&pc!=STOP_PC&&k<40000)begin
      if(scenario==3&&stores==5)notice_live=0;
      if(scenario==5&&stores==5)irq_context=1;
      tick;k++;
     end
     ck(k<40000,"bounded real receiver");
     if(scenario==0)begin
      ck(sel==0&&pc==GUI_ENTRY&&capture_verified&&page_verified&&!capture_fault&&!stage_fault,"actual CPU capture and selector");
      ck(stores==104&&reads==104&&acks==104,"exact transferred count");
      for(i=0;i<104;i++)ck(ram[3616+i]===page[i],"native RAM equals source");
      // Continue real CPU into the existing native validator, not a
      // synthetic GUI admission or prefilled status. Stop before video.
      k=0;while(pc!=GUI_DRAW&&pc!=GUI_TRAP&&pc!=GUI_DENIED&&k<25000)begin tick;k++;end
      ck(k<25000&&pc==GUI_DRAW&&sel==0&&ram[3724]==1&&ram[3726]==0&&capture_verified&&page_verified,"actual GUI parser admitted exact copied page");
      for(i=0;i<104;i++)ck(ram[3616+i]===page[i],"parser did not alter captured page");
     end else begin
      ck(pc==STOP_PC&&sel==5&&!capture_verified&&!page_verified,"cannot enter GUI");
      repeat(4)tick;ck(capture_fault,"sticky fault");
     end
     run_cpu=0;tick;
     for(i=0;i<16384;i++)if((i<3616||i>=3720)&&(i<3724||i>3731)&&i!=9998)ck(ram[i]===initial_ram[i],"unrelated RAM invariant");
     ck(!selector_fault&&!store_fault,"overlay intact");
     val={capture_verified, page_verified, 6'd0, stores[7:0],reads[7:0],acks[7:0]};
    end
    11:begin
     @(negedge clk);#0.1;ck(page_verified,"trusted release requires proof");release_page=1;tick;release_page=0;
     repeat(140)tick;ck(drained&&h_drained&&!stage_fault&&!h_fenced,"joint release");
     for(i=0;i<104;i++)ck(hps_window.crossing.stage.ram[i]==0,"stage scrub exact");
    end
    12:val=checks;
    default:$fatal(1,"unknown fixture command");
   endcase
   @(posedge h_clk);#0.1;$display("R %h %h %h",val,h_drained,drained);$fflush();
   avs_read=0;avs_write=0;avs_byteenable=15;
   rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  end
  $fclose(f);$finish;
 end
endmodule
