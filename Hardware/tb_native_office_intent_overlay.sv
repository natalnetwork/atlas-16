`timescale 1ns/1ps
// Actual synchronous protected ROM and ordinary KEY_POLL scheduler.
// Application admission, initial RAM, input hardware and app identity
// remain test fixtures. This test has no file or grant port.
module tb_native_office_intent_overlay #(
 parameter integer P_POLL=-1,P_READ=-1,P_STORE=-1,P_SEQ=-1,P_KEY=-1,P_EVENT=-1,P_TOGGLE=-1,P_EXIT=-1,
 P_OPEN1=-1,P_SAVE1=-1,P_OPEN2=-1,P_SAVE2=-1,P_OPEN3=-1,P_SAVE3=-1
);
 logic clk=0,rst=1,run_cpu=0,store_hold=1,init_selector=0;
 logic [15:0] rom[0:90111],ram[0:16383],initial_ram[0:16383];
 wire [14:0] pc;
 wire [15:0] addr,dout,insn,selector_data,verified_data;
 wire we,retire,ri,wi,valid,image_ready,store_blocked,load_active,verify_pending,store_fault,selector_fault,irq_fault;
 wire [2:0] sel;wire [16:0] written_words,verified_words;wire [3:0] published_pages;
 logic [4:0] load_cmd=0;logic [16:0] load_addr=0;logic [15:0] load_data=0,initial_selector,key=0;
 logic app_live=1,code_protected=1,ack=0;
 logic [15:0] expected_owner;logic [7:0] expected_profile,expected_mode;logic expected_bank;
 logic [31:0] ack_serial=0;
 wire pending,save,bank,exhausted;wire [31:0] serial;wire [15:0] owner,key_sequence;wire [7:0] profile,mode;
 wire [15:0] local_data=addr<16384?ram[addr]:addr==24576?key:addr==25760?selector_data:addr==25667?16'd0:16'hxxxx;
 atlas_instruction_overlay #(.MAX_PAGES(8)) iram(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),.host_hold(store_hold),
  .load_cmd(load_cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(store_blocked),
  .load_active(load_active),.verify_pending(verify_pending),.loader_fault(store_fault),.written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_data),.published_pages(published_pages),
  .pc(pc),.instruction(insn),.selector_write(init_selector),.selector_wdata(initial_selector),.selector_rdata(selector_data),.selected_page(sel),.selector_fault(selector_fault),
  .irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0),.irq_forward(),.irq_fault(irq_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(!run_cpu||store_blocked),.instruction(insn),.mem_in(local_data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.mem_write_intent(wi),.instruction_valid(valid),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 atlas_native_office_intent_scope #(.KEY_READ_PC(P_READ),.KEY_STORE_PC(P_STORE),.KEY_SEQ_PC(P_SEQ),.APP_KEY_PC(P_KEY),.APP_EVENT_PC(P_EVENT),.APP_TOGGLE_PC(P_TOGGLE),.APP_EXIT_PC(P_EXIT),
  .OPEN1(P_OPEN1),.SAVE1(P_SAVE1),.OPEN2(P_OPEN2),.SAVE2(P_SAVE2),.OPEN3(P_OPEN3),.SAVE3(P_SAVE3)) witness(
  .clk(clk),.reset(rst),.cpu_rst(1'b0),.rom_trusted(image_ready&&published_pages==8&&!store_fault&&!selector_fault),.hack_plus(1'b1),.code_protected(code_protected),
  .app_live(app_live),.irq_context(1'b0),.expected_owner(expected_owner),.expected_profile(expected_profile),.expected_mode(expected_mode),.expected_bank(expected_bank),
  .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.bank_owned(addr>=28672),.cpu_pc(pc),.cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),
  .notice_ack(ack),.notice_serial(ack_serial),.pending(pending),.serial(serial),.owner(owner),.key_sequence(key_sequence),.profile(profile),.mode(mode),.bank(bank),.save(save),.exhausted(exhausted));
 // Asynchronous read-only notice transport on a separate HPS clock.
 logic hclk=0;initial begin #0.37;forever #5 hclk=~hclk;end
 logic hreq=0,hrready=0;
 logic [31:0] hn=0,hs=0;
 wire hready,hrvalid,hrok,hdrained,cdrained,hfresh,cfresh;
 wire [31:0] hrnonce;wire [209:0] hrsample;
 atlas_native_office_intent_cdc transport(.h_clk(hclk),.c_clk(clk),.reset(rst),
  .h_live(app_live&&code_protected),.h_boot(64'd77),.h_generation(64'd88),.h_owner(expected_owner),
  .h_profile(expected_profile),.h_mode(expected_mode),.h_bank(expected_bank),.h_req_valid(hreq),.h_req_ready(hready),
  .h_query_serial(hs),.h_query_nonce(hn),.h_rsp_valid(hrvalid),.h_rsp_ready(hrready),.h_rsp_ok(hrok),.h_rsp_nonce(hrnonce),.h_rsp_sample(hrsample),
  .h_drained(hdrained),.c_drained(cdrained),.h_nonce_fresh(hfresh),.c_nonce_fresh(cfresh),
  .c_live(app_live&&code_protected),.c_boot(64'd77),.c_generation(64'd88),.c_owner(expected_owner),
  .c_profile(expected_profile),.c_mode(expected_mode),.c_bank(expected_bank),.c_notice_pending(pending),
  .c_notice_serial(serial),.c_notice_owner(owner),.c_notice_sequence(key_sequence),.c_notice_profile(profile),.c_notice_mode(mode),
  .c_notice_bank(bank),.c_notice_save(save));
 // Independent AOI1 relative window; exercised interactively only
 // after a real keyboard marker. No route to the CPU notice ACK.
 logic [3:0] wa=0,wbe=15;logic wrd=0,wwr=0;
 logic [31:0] wdata=0;wire [31:0] wout;
 wire wwait,whd,wcd,whf,wcf;
 atlas_native_office_intent_window window(.h_clk(hclk),.c_clk(clk),.reset(rst),
  .h_access(1'b1),.h_live(app_live&&code_protected),.h_boot(64'd77),.h_generation(64'd88),.h_owner(expected_owner),
  .h_profile(expected_profile),.h_mode(expected_mode),.h_bank(expected_bank),.avs_address(wa),.avs_read(wrd),.avs_write(wwr),
  .avs_byteenable(wbe),.avs_writedata(wdata),.avs_readdata(wout),.avs_waitrequest(wwait),.h_drained(whd),.c_drained(wcd),
  .h_nonce_fresh(whf),.c_nonce_fresh(wcf),.c_live(app_live&&code_protected),.c_boot(64'd77),.c_generation(64'd88),
  .c_owner(expected_owner),.c_profile(expected_profile),.c_mode(expected_mode),.c_bank(expected_bank),.c_notice_pending(pending),
  .c_notice_serial(serial),.c_notice_owner(owner),.c_notice_sequence(key_sequence),.c_notice_profile(profile),.c_notice_mode(mode),
  .c_notice_bank(bank),.c_notice_save(save));
 reg [1023:0] romfile,fixture;int f,i,pr,checks=0,clocks=0,retired=0,markers=0;logic [15:0] w;
 task tick;begin #1;clk=1;#1;clk=0;#1;clocks++;end endtask
 task ck(input bit ok,input string why);begin if(ok!==1'b1)$fatal(1,"%s pc %d profile %d key %d serial %d pending %b sample_ready=%b stored=%b fresh=%b entered=%b consumed=%b",why,pc,pr,key,serial,pending,witness.sample_ready,witness.stored,witness.fresh,witness.entered,witness.consumed);checks++;end endtask
 task seed(input integer p);begin force dut.reg_pc=p[14:0];tick;release dut.reg_pc;tick;ck(pc==p,"fixture cold architectural PC");end endtask
 task poll(input [15:0] k);integer n;begin
   ck(pc==P_POLL,"scheduler boundary");key=k;run_cpu=1;tick;tick;n=0;
   while(pc!=P_POLL&&n<10000)begin tick;n++;end
   // A synchronous ROM can initially hold the same PC for a fetch edge.
   ck(n>0&&pc==P_POLL,"ordinary bounded scheduler return");run_cpu=0;tick;
 end endtask
 task notice(input [31:0] id,input bit is_save);begin
   ck(pending&&serial==id&&save==is_save&&owner==expected_owner&&profile==expected_profile&&mode==expected_mode&&bank==expected_bank&&key_sequence==ram[24],"exact user intent");
 end endtask
 task both_drained;integer n;begin
   n=0;while((!hdrained||!cdrained||!hready)&&n<300)begin tick;n++;end
   ck(n<300,"read-only transport jointly drained");
 end endtask
 task host_query(input [31:0] id,input bit okay);integer n;begin
   both_drained;hn++;hs=id;hreq=1;n=0;
   while(!transport.h_pending&&n<300)begin tick;n++;end
   ck(n<300,"host query accepted");hreq=0;n=0;
   while(!hrvalid&&n<300)begin tick;n++;end
   ck(n<300&&hrok==okay&&hrnonce==hn,$sformatf("CDC query result id=%0d qnonce=%0d rsp=%h ok=%b expected=%b hostpoison=%b cp=%b active=%b cnonce=%d reply=%h",id,hn,hrnonce,hrok,okay,transport.h_poison,transport.c_poison_sync,transport.c_active,transport.c_nonce,transport.h_reply));
   if(okay)ck(hrsample=={64'd77,64'd88,expected_owner,expected_profile,expected_mode,expected_bank,serial,key_sequence,save},"exact real retired notice");
   else ck(hrsample==0,"denied query masks data");
 end endtask
 task host_finish;integer n;begin
   hrready=1;n=0;while(hrvalid&&n<300)begin tick;n++;end
   ck(n<300,"CDC reply consumed");hrready=0;both_drained;
 end endtask
 task window_session;
   integer rc,j;reg [63:0] op,a,b,c,d;reg [31:0] val;
   begin
    // Paused architectural CPU at a scheduler boundary. Host operations
    // advance both clocks; key commands execute the actual scheduler.
    $display("READY %h %h %h %h",expected_owner,expected_profile,expected_mode,expected_bank);$fflush();
    rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
    while(rc==5)begin
     val=0;
     while(hclk!=0)tick;
     case(op)
      0:begin wa=a;wrd=1;#0.1;val=wout;end
      1:begin wa=a;wdata=b;wwr=1;end
      7:repeat(a)tick;
      9:val={28'd0,wcf,whf,wcd,whd};
      10:begin poll(a[15:0]);val=ram[24];end
      11:val={expected_owner,expected_profile,expected_mode};
      default:$fatal(1,"unknown window session");
     endcase
     if(op==0||op==1)begin
      j=0;while(hclk==0&&j<20)begin tick;j++;end
      ck(j<20,"window HPS edge");
     end
     wrd=0;wwr=0;
     $display("R %h %h %h",val,whd,wcd);$fflush();
     rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
    end
    ck(whd&&wcd&&ram[155]==14&&ram[3526]==0&&ram[3610]==expected_owner,"interactive query no grant or app mutation");
    for(j=200;j<16384;j++)if(j!=3102&&!(j>=14056&&j<=14092))ck(ram[j]===initial_ram[j],"interactive immutable RAM");
    $display("PASS actual Office ROM keyboard + AOI1 C window profile %0d: %0d checks",pr,checks);$fflush();$finish;
   end
 endtask
 task consume(input [31:0] id);begin ack=1;ack_serial=id;tick;ack=0;tick;end endtask
 always @(posedge clk)begin
  if(!rst&&retire)begin
   retired<=retired+1;
   if(pc==P_OPEN1||pc==P_SAVE1||pc==P_OPEN2||pc==P_SAVE2||pc==P_OPEN3||pc==P_SAVE3)markers<=markers+1;
   if(ri&&!we&&addr>=16384)ck(addr==24576||addr==25667||addr==25760,"no external/file/bank read");
   if(we)begin
    ck(addr<16384,"no external/file/bank write");
    // Ordinary key scheduler and disconnected mouse/cursor scratch only.
    // Independently check all remaining RAM for exact equality below.
    ck(addr<200||addr==3102||(addr>=14056&&addr<=14092),$sformatf("no write to private transfer or published state addr %d data %h",addr,dout));
    ram[addr]<=dout;
   end
  end
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture))$fatal;
  $readmemh(romfile,rom);f=$fopen(fixture,"r");
  if(!f||$fscanf(f,"%d %d",pr,initial_selector)!=2)$fatal;
  for(i=0;i<16384;i++)begin if($fscanf(f,"%h",w)!=1)$fatal;ram[i]=w;initial_ram[i]=w;end
  $fclose(f);expected_owner=ram[3610];expected_profile=pr;expected_mode=ram[2805];expected_bank=ram[2806][0];
  repeat(4)tick;rst=0;repeat(2)tick;load_cmd=1;tick;ck(load_active,"overlay begin");
  for(i=0;i<90112;i++)begin load_cmd=2;load_addr=i;load_data=rom[i];tick;end
  ck(written_words==90112&&!store_fault,"all ROM words loaded");
  for(i=0;i<90112;i++)begin load_cmd=4;load_addr=i;load_data=rom[i];tick;load_cmd=0;tick;ck(verified_data===rom[i],"exact loaded ROM readback");end
  load_cmd=8;tick;load_cmd=0;ck(image_ready&&published_pages==8&&verified_words==90112&&!store_fault,"overlay committed");
  store_hold=0;tick;init_selector=1;tick;init_selector=0;ck(sel==initial_selector&&!selector_fault,"prior selector");
  seed(P_POLL);
  if($test$plusargs("host_window"))begin poll(146);notice(1,0);window_session;end
  poll(146);notice(1,0);host_query(0,1);host_finish;poll(146);notice(1,0);host_query(1,1);host_finish;
  consume(9);notice(1,0);consume(1);ck(!pending,"exact notice acknowledgment, no storage action");host_query(1,0);host_finish;
  poll(0);poll(147);notice(2,1);poll(147);notice(2,1);
  host_query(2,1);poll(148);ck(!pending,"later key invalidates pending");repeat(30)tick;ck(hrvalid&&!hrok&&hrsample==0,"held notice revoked by real later key");host_finish;
  poll(0);poll(146);notice(3,0);expected_owner++;#0.1;ck(!pending,"owner drift masks pending");tick;expected_owner--;tick;ck(!pending,"owner rebound cannot replay");
  poll(0);expected_profile=pr==3?1:pr+1;poll(146);ck(!pending,"unproved profile denies");expected_profile=pr;poll(146);ck(!pending,"held denied key does not replay");
  poll(0);app_live=0;poll(147);ck(!pending,"independently nonlive app denies");app_live=1;poll(147);ck(!pending,"held unqualified input not replayed");
  poll(0);poll(147);notice(4,1);code_protected=0;tick;code_protected=1;tick;ck(!pending,"revoked code authority not restored by rebound");
  // A cold marker PC on its own cannot issue an intent.
  seed(pr==1?P_OPEN1:pr==2?P_OPEN2:P_OPEN3);run_cpu=1;repeat(8)tick;run_cpu=0;tick;ck(!pending,"direct marker denied");
  seed(P_POLL);ram[24]=16'hffff;ram[156]=16'hffff;key=0;ram[23]=0;poll(146);notice(5,0);ck(key_sequence==0,"key sequence wrap not notice serial wrap");
  host_query(5,1);host_finish;consume(5);ck(!pending&&!exhausted&&witness.serial_high==5,"all notices consumed; no replay");host_query(5,0);host_finish;
  for(i=200;i<16384;i++)if(i!=3102&&!(i>=14056&&i<=14092))ck(ram[i]===initial_ram[i],"non-scheduler RAM unchanged");
  ck(sel==initial_selector&&!selector_fault&&ram[155]==14&&ram[3610]==expected_owner&&ram[3526]==0,"app and gate retained");
  $display("PASS ordinary native Office intent profile %0d: %0d actual marker retires, %0d overall retires, %0d checks, %0d modeled clocks",pr,markers,retired,checks,clocks);$finish;
 end
endmodule
