`timescale 1ns/1ps
// Ordinary KEY_POLL, exact protected ROM overlay and CPU-retired capture of stage
// RAM. Actual AOI1 and ADP1 host C clients use independent fixture contexts; no
// page words are preseeded in native RAM and no graphics/file operation.
module tb_atlas_native_office_dialog_hot_cosim #(
 parameter integer H=7,C=5,ENTRY=-1,ZERO_PC=-1,INDEX_PC=-1,DATA_PC=-1,STORE_PC=-1,
 READBACK_PC=-1,ACK_PC=-1,EXIT_PC=-1,STOP_PC=-1,GUI_ENTRY=-1,GUI_DRAW=-1,GUI_TRAP=-1,GUI_DENIED=-1,
 KEY_READ_PC=-1,KEY_STORE_PC=-1,KEY_SEQ_PC=-1,APP_KEY_PC=-1,APP_EVENT_PC=-1,APP_TOGGLE_PC=-1,APP_EXIT_PC=-1,
 OPEN1=-1,SAVE1=-1,OPEN2=-1,SAVE2=-1,OPEN3=-1,SAVE3=-1,ARM=-1,ABORT_PC=-1,META_READ0=-1,META_STORE0=-1,META_CHECK0=-1,EVENT_PC=-1,TOKEN_PC=-1,RECEIVER_PC=-1,HOT_STOP=-1
);
 localparam integer BASE=26336;
 logic clk=0,h_clk=0,rst=1,capreset=1,run_cpu=0,store_hold=1;
 logic [15:0] rom[0:90111],ram[0:16383],page[0:103],initial_ram[0:16383];
 wire [14:0] pc;wire [15:0] addr,dout,insn,verified_data,selector_rdata,window_rdata,hot_rdata;
 logic [15:0] key=0;
 wire we,retire,ri,wi,image_ready,store_blocked,load_active,store_fault,selector_fault;
 wire [2:0] sel;wire [16:0] written_words,verified_words;wire [3:0] published_pages;
 logic [4:0] load_cmd=0;logic [16:0] load_addr=0;logic [15:0] load_data=0;
 wire [15:0] local_data=addr<16384?ram[addr]:addr==24576?key:addr==25760?selector_rdata:
    (addr>=BASE&&addr<BASE+4)?window_rdata:(addr>=BASE+4&&addr<BASE+9)?hot_rdata:16'd0;
 atlas_instruction_overlay #(.MAX_PAGES(8)) iram(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),.host_hold(store_hold),
  .load_cmd(load_cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(store_blocked),
  .load_active(load_active),.loader_fault(store_fault),.written_words(written_words),.verified_words(verified_words),
  .verified_read_data(verified_data),.published_pages(published_pages),.pc(pc),.instruction(insn),
  .selector_write(retire&&we&&addr==25760),.selector_wdata(dout),.selector_rdata(selector_rdata),.selected_page(sel),
  .selector_fault(selector_fault),.irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(!run_cpu||store_blocked||(sel==0&&pc==GUI_DRAW)||(sel==5&&(pc==STOP_PC||pc==HOT_STOP))),.instruction(insn),
  .mem_in(local_data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),
  .mem_read_intent(ri),.mem_write_intent(wi),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 logic app_live=1,irq_context=0,catalog_refused=0;
 logic [7:0] expected_profile,expected_mode;
 logic [15:0] expected_owner;logic expected_bank;
 wire notice_live,notice_save,notice_bank,exhausted;
 wire [31:0] notice_serial;wire [15:0] notice_owner,notice_seq;wire [7:0] notice_profile,notice_mode;
 wire gate_owned=ram[3525]==32&&ram[3526]==16;
 wire gate_free=ram[3523]==0&&ram[3524]==0&&ram[3525]==0&&ram[3526]==0;
 logic [31:0] ticket=1;logic [8:0] first=0;logic [2:0] rows=4;
 wire [253:0] context_value={64'd77,64'd88,notice_owner,notice_profile,notice_mode,notice_bank,notice_save,
  notice_serial,ticket,first,rows,notice_seq};
 logic [253:0] host_context=0;
 wire admission_proven,hot_fault;
 atlas_native_office_intent_scope #(.KEY_READ_PC(KEY_READ_PC),.KEY_STORE_PC(KEY_STORE_PC),.KEY_SEQ_PC(KEY_SEQ_PC),.APP_KEY_PC(APP_KEY_PC),
 .APP_EVENT_PC(APP_EVENT_PC),.APP_TOGGLE_PC(APP_TOGGLE_PC),.APP_EXIT_PC(APP_EXIT_PC),.OPEN1(OPEN1),.SAVE1(SAVE1),.OPEN2(OPEN2),.SAVE2(SAVE2),.OPEN3(OPEN3),.SAVE3(SAVE3)) intent(
  .clk(clk),.reset(capreset),.cpu_rst(rst),.rom_trusted(image_ready&&!store_fault&&!selector_fault),.hack_plus(1'b1),.code_protected(1'b1),.app_live(app_live),.irq_context(irq_context),
  .expected_owner(expected_owner),.expected_profile(expected_profile),.expected_mode(expected_mode),.expected_bank(expected_bank),
  .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.bank_owned(addr>=28672),.cpu_pc(pc),.cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),
  .notice_ack(1'b0),.notice_serial(32'd0),.pending(notice_live),.serial(notice_serial),.owner(notice_owner),.key_sequence(notice_seq),
  .profile(notice_profile),.mode(notice_mode),.bank(notice_bank),.save(notice_save),.exhausted(exhausted));
 logic [3:0] aoi_addr=0,aoi_be=15;logic aoi_read=0,aoi_write=0;logic [31:0] aoi_data=0;wire [31:0] aoi_out;
 wire aoi_wait,aoi_hd,aoi_cd,aoi_hf,aoi_cf;
 atlas_native_office_intent_window aoi(.h_clk(h_clk),.c_clk(clk),.reset(capreset),
  .h_access(1'b1),.h_live(app_live),.h_boot(64'd77),.h_generation(64'd88),.h_owner(expected_owner),.h_profile(expected_profile),.h_mode(expected_mode),.h_bank(expected_bank),
  .avs_address(aoi_addr),.avs_read(aoi_read),.avs_write(aoi_write),.avs_byteenable(aoi_be),.avs_writedata(aoi_data),.avs_readdata(aoi_out),.avs_waitrequest(aoi_wait),
  .h_drained(aoi_hd),.c_drained(aoi_cd),.h_nonce_fresh(aoi_hf),.c_nonce_fresh(aoi_cf),.c_live(app_live),.c_boot(64'd77),.c_generation(64'd88),.c_owner(expected_owner),
  .c_profile(expected_profile),.c_mode(expected_mode),.c_bank(expected_bank),.c_notice_pending(notice_live),.c_notice_serial(notice_serial),
  .c_notice_owner(notice_owner),.c_notice_sequence(notice_seq),.c_notice_profile(notice_profile),.c_notice_mode(notice_mode),.c_notice_bank(notice_bank),.c_notice_save(notice_save));
 logic [2:0] avs_address=0;logic [3:0] avs_byteenable=15;
 logic avs_read=0,avs_write=0;logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;wire avs_waitrequest,h_drained,h_fresh,h_fenced;
 logic h_live=0;
 always #H h_clk=~h_clk;
 always #C clk=~clk;
 wire stream_scope_live,stream_req_valid,stream_req_ready,stream_rsp_valid,stream_rsp_ready,stream_complete,capture_verified,capture_fault;
 wire [6:0] stream_index;wire [15:0] stream_rsp_data;
 wire page_verified,drained,fresh,stage_fault,revoked;wire [2:0] state_code;logic release_page=0;
 atlas_office_dialog_page_window hps_window(
  .h_clk(h_clk),.c_clk(clk),.reset(capreset),.h_access(1'b1),.h_live(h_live),.c_live(notice_live),
  .h_context(host_context),.c_context(context_value),.avs_address(avs_address),.avs_read(avs_read),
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
  .notice_live(admission_proven),.gate_owned(gate_owned),.irq_context(irq_context),.context_value(context_value),
  .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.cpu_pc(pc),.selected_page(sel),.cpu_addr(addr),
  .cpu_wdata(dout),.cpu_rdata(local_data),.window_rdata(window_rdata),.stream_scope_live(stream_scope_live),
  .stream_req_valid(stream_req_valid),.stream_index(stream_index),.stream_req_ready(stream_req_ready),
  .stream_rsp_valid(stream_rsp_valid),.stream_rsp_ready(stream_rsp_ready),.stream_rsp_data(stream_rsp_data),
  .stream_complete(stream_complete),.capture_verified(capture_verified),.fault(capture_fault));
 atlas_office_dialog_hot_scope #(.BASE(BASE+4),.ARM(ARM),.ABORT_PC(ABORT_PC),.META_READ0(META_READ0),.META_STORE0(META_STORE0),
 .META_CHECK0(META_CHECK0),.EVENT_PC(EVENT_PC),.TOKEN_PC(TOKEN_PC),.RECEIVER_PC(RECEIVER_PC),.STOP_PC(HOT_STOP)) hot_scope(
  .clk(clk),.reset(capreset),.cpu_rst(rst),.rom_trusted(image_ready&&!store_fault&&!selector_fault),.hack_plus(1'b1),.code_protected(1'b1),.irq_context(irq_context),.gate_free(gate_free),.gate_owned(gate_owned),
  .intent_pending(notice_live),.intent_serial(notice_serial),.intent_owner(notice_owner),.intent_keyseq(notice_seq),.intent_profile(notice_profile),.intent_mode(notice_mode),.intent_bank(notice_bank),.intent_save(notice_save),
  .catalog_live(notice_live),.catalog_published(state_code==5||state_code==6),.catalog_refused(catalog_refused),.capture_failed(capture_fault||stage_fault||revoked),.catalog_context(context_value),
  .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.cpu_pc(pc),.selected_page(sel),.cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),
  .window_rdata(hot_rdata),.admission_proven(admission_proven),.fault(hot_fault));
 reg [1023:0] romfile,fixture;
 int checks=0,clocks=0,retired=0,stores=0,reads=0,acks=0,f,i,k,rc,scenario,pr,sv,fr,rw,initial_selector;
 logic [15:0] word;
 reg [63:0] op,a,b,c,d;reg [31:0] val;wire cpu_verified_bit=page_verified;
 task tick;begin @(negedge clk);#0.1;clocks++;end endtask
 task ck(input bit ok,input string msg);begin if(ok!==1'b1)$fatal(1,"%s scenario=%d PC=%d addr=%d hot=%d capture=%d stage=%d notice=%b",msg,scenario,pc,addr,hot_scope.state,window.state,state_code,notice_live);checks++;end endtask
 always @(posedge clk)if(run_cpu&&retire)begin
  retired<=retired+1;
  if(pc==RECEIVER_PC&&sel==5)ck(admission_proven&&gate_owned&&notice_live,"actual retired claim");
  if(pc==DATA_PC&&sel==5)begin ck(ri&&!we&&addr==BASE+2&&local_data==page[reads],"actual stage data");reads<=reads+1;end
  if(pc==ACK_PC&&sel==5)begin ck(we&&addr==BASE+3&&dout==acks,"ordered ACK");acks<=acks+1;end
  if(we&&addr<16384)begin
   ck(addr<200||addr==3102||(addr>=14056&&addr<=14092)||(addr>=3616&&addr<=3731)||addr==9998||addr==3525||addr==3526,"only scheduler and capture scratch writes");
   if(addr>=3616&&addr<3720)begin
    ck(addr==3616+stores&&dout==page[stores],"exact native store");stores<=stores+1;
    if(!(scenario==2&&stores==5))ram[addr]<=dout;
   end else ram[addr]<=dout;
  end else if(we)ck(addr==BASE+1||addr==BASE+3||addr==25760,"only capture port and actual selector");
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture))$fatal;
  $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f)$fatal;
  rc=$fscanf(f,"%d %d %d %d %d %d",scenario,pr,sv,fr,rw,initial_selector);ck(rc==6,"fixture");
  for(i=0;i<16384;i++)begin if($fscanf(f,"%h",word)!=1)$fatal;ram[i]=word;initial_ram[i]=word;end
  for(i=0;i<104;i++)begin if($fscanf(f,"%h",word)!=1)$fatal;page[i]=word;ck(ram[3616+i]==0,"actual native page initially zero");end
  #0.1;ck(gate_free&&initial_selector==0&&ram[155]==14&&ram[2805]==2,"ordinary app fixture only");
  expected_owner=ram[3610];expected_profile=pr;expected_mode=ram[2805];expected_bank=ram[2806][0];first=fr;rows=rw;
  repeat(4)tick;rst=0;repeat(2)tick;load_cmd=1;tick;ck(load_active,"overlay begin");
  for(i=0;i<90112;i++)begin load_cmd=2;load_addr=i;load_data=rom[i];tick;end
  ck(written_words==90112&&!store_fault,"load all words");
  for(i=0;i<90112;i++)begin load_cmd=4;load_addr=i;load_data=rom[i];tick;load_cmd=0;tick;ck(verified_data===rom[i],"exact ROM readback");end
  load_cmd=8;tick;load_cmd=0;ck(image_ready&&published_pages==8&&verified_words==90112&&!store_fault&&sel==0,"publish");
  store_hold=0;tick;capreset=0;repeat(140)tick;
  ck(drained&&fresh&&h_drained&&h_fresh&&aoi_hd&&aoi_cd&&aoi_hf&&aoi_cf,"both transports fresh");
  // Only the ordinary scheduler boundary is seeded, never modal/capture PC.
  force dut.reg_pc=15'(KEY_READ_PC-1);tick;release dut.reg_pc;tick;ck(pc==KEY_READ_PC-1&&sel==0,"ordinary KEY_POLL fixture");
  rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  while(rc==5)begin
   @(negedge h_clk);#0.1;val=0;
   case(op)
    0:begin avs_address=a;avs_read=1;#0.1;val=avs_readdata;end
    1:begin avs_address=a;avs_write=1;avs_writedata=b;end
    2:begin aoi_addr=a;aoi_read=1;#0.1;val=aoi_out;end
    3:begin aoi_addr=a;aoi_write=1;aoi_data=b;end
    8:val={28'd0,aoi_cf,aoi_hf,aoi_cd,aoi_hd};
    9:val={24'd0,(state_code==5||state_code==6),cpu_verified_bit,capture_verified,stage_fault||revoked,fresh,h_fresh,drained,h_drained};
    10:begin
     key=146+sv;run_cpu=1;k=0;while(!notice_live&&k<6000)begin tick;k++;end
     ck(k<6000&&notice_live&&notice_serial==1&&notice_owner==expected_owner&&notice_profile==pr&&notice_save==sv&&notice_seq==ram[24],"actual ordinary retired notice");
     val=notice_seq;
    end
    14:begin
     // The HPS observed context is independently provided by the caller
     // after its real AOI1 query, never inferred from the destination.
     host_context={64'd77,64'd88,c[15:0],c[23:16],c[31:24],c[32],c[33],a[31:0],b[31:0],c[45:37],c[36:34],d[15:0]};
     h_live=1;#0.1;ck(host_context==context_value,"host observation agrees with CPU-domain notice");val=1;
    end
    15:begin
     k=0;while(!(sel==0&&pc==GUI_DRAW)&&pc!=STOP_PC&&pc!=HOT_STOP&&pc!=GUI_TRAP&&pc!=GUI_DENIED&&pc!=KEY_READ_PC-1&&k<70000)begin tick;k++;end
     ck(k<70000,"bounded ordinary receiver/parser");
     if(scenario==0)begin
      ck(sel==0&&pc==GUI_DRAW&&capture_verified&&page_verified&&!capture_fault&&!stage_fault&&!hot_fault,"actual GUI parser from key and HPS staging");
      ck(stores==104&&reads==104&&acks==104&&ram[3724]==1,"exact page parsed");
      for(i=0;i<104;i++)ck(ram[3616+i]===page[i],"actual local RAM equals source");
     end else if(scenario==2)begin
      ck(pc==STOP_PC&&sel==5&&!capture_verified&&!page_verified,"failed native readback quarantined");repeat(4)tick;ck(hot_fault&&!admission_proven,"downstream capture fault revokes hot scope");
     end else begin
      ck(pc==KEY_READ_PC-1&&sel==0&&!capture_verified&&!page_verified&&!gate_owned&&!stores,"refused/ambiguous host no native copy");
      for(i=3616;i<=3730;i++)ck(ram[i]==0,"no metadata/page mutation");
     end
     run_cpu=0;tick;
     if(scenario==2||scenario==3)begin
      repeat(160)tick;ck(drained&&h_drained&&h_fenced&&revoked,"ambiguous/faulted staging jointly drained");
      for(i=0;i<104;i++)ck(hps_window.crossing.stage.ram[i]==0,"fault scrub of staging exact");
     end
     for(i=200;i<16384;i++)if(i!=3102&&!(i>=14056&&i<=14092)&&!(i>=3616&&i<=3731)&&i!=9998&&i!=3525&&i!=3526)
      ck(ram[i]===initial_ram[i],"unrelated RAM invariant");
     ck(!selector_fault&&!store_fault,"overlay preserved");
     val={capture_verified,page_verified,6'd0,stores[7:0],reads[7:0],acks[7:0]};
    end
    16:begin catalog_refused=1;h_live=0;val=1;end
    11:begin
     @(negedge clk);#0.1;ck(page_verified,"trusted release requires proven native capture");release_page=1;tick;release_page=0;
     repeat(140)tick;ck(drained&&h_drained&&!stage_fault&&!h_fenced,"joint release");
     for(i=0;i<104;i++)ck(hps_window.crossing.stage.ram[i]==0,"stage scrub exact");
    end
    12:val=checks;
    default:$fatal(1,"unknown fixture command");
   endcase
   // Stop the otherwise free-running test CPU at the source-only parser
   // boundary if it reaches it while a final HPS callback is in flight.
   @(posedge h_clk);#0.1;$display("R %h %h %h",val,h_drained,drained);$fflush();
   avs_read=0;avs_write=0;avs_byteenable=15;aoi_read=0;aoi_write=0;
   rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  end
  $fclose(f);$finish;
 end
endmodule
