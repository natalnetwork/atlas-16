`timescale 1ns/1ps
// Actual native functional scheduler events into real retired intent and
// metadata claim scopes. Catalog storage context is a cold fixture.
module tb_atlas_office_dialog_hot_trace #(
 parameter integer KEY_READ_PC=-1,KEY_STORE_PC=-1,KEY_SEQ_PC=-1,APP_KEY_PC=-1,
 APP_EVENT_PC=-1,APP_TOGGLE_PC=-1,APP_EXIT_PC=-1,OPEN1=-1,SAVE1=-1,OPEN2=-1,SAVE2=-1,OPEN3=-1,SAVE3=-1,
 ARM=-1,ABORT_PC=-1,META_READ0=-1,META_STORE0=-1,META_CHECK0=-1,EVENT_PC=-1,TOKEN_PC=-1,RECEIVER_PC=-1,STOP_PC=-1
);
 localparam integer BASE=26340;
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1,irq_context=0,gate_free=1,gate_owned=0;
 logic app_live=1,bank_owned=0;
 logic [15:0] expected_owner=8,expected_keyseq=9;
 logic [7:0] expected_profile=1,expected_mode=2;logic expected_bank=0,expected_save=0;
 logic [31:0] expected_serial=1;logic [2:0] rows=4;
 wire pending,save,bank,exhausted;wire [31:0] serial;wire [15:0] owner,key_sequence;wire [7:0] profile,mode;
 logic catalog_live=1,catalog_published=0,catalog_refused=0;
 wire [253:0] catalog_context={64'd77,64'd88,expected_owner,expected_profile,expected_mode,expected_bank,expected_save,
   expected_serial,32'd2,9'd0,rows,expected_keyseq};
 logic cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0;logic [14:0] cpu_pc=0;logic [2:0] selected_page=0;
 logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;wire [15:0] window_rdata;
 wire admission_proven,fault;
 atlas_native_office_intent_scope #(.KEY_READ_PC(KEY_READ_PC),.KEY_STORE_PC(KEY_STORE_PC),.KEY_SEQ_PC(KEY_SEQ_PC),.APP_KEY_PC(APP_KEY_PC),
 .APP_EVENT_PC(APP_EVENT_PC),.APP_TOGGLE_PC(APP_TOGGLE_PC),.APP_EXIT_PC(APP_EXIT_PC),.OPEN1(OPEN1),.SAVE1(SAVE1),.OPEN2(OPEN2),.SAVE2(SAVE2),.OPEN3(OPEN3),.SAVE3(SAVE3)) intent(
  .clk(clk),.reset(reset),.cpu_rst(cpu_rst),.rom_trusted(rom_trusted),.hack_plus(hack_plus),.code_protected(code_protected),.app_live(app_live),.irq_context(irq_context),
  .expected_owner(expected_owner),.expected_profile(expected_profile),.expected_mode(expected_mode),.expected_bank(expected_bank),
  .cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_mem_write(cpu_mem_write),.bank_owned(bank_owned),
  .cpu_pc(cpu_pc),.cpu_addr(cpu_addr),.cpu_wdata(cpu_wdata),.cpu_rdata(cpu_rdata),.notice_ack(1'b0),.notice_serial(32'd0),
  .pending(pending),.serial(serial),.owner(owner),.key_sequence(key_sequence),.profile(profile),.mode(mode),.bank(bank),.save(save),.exhausted(exhausted));
 atlas_office_dialog_hot_scope #(.BASE(BASE),.ARM(ARM),.ABORT_PC(ABORT_PC),.META_READ0(META_READ0),.META_STORE0(META_STORE0),
 .META_CHECK0(META_CHECK0),.EVENT_PC(EVENT_PC),.TOKEN_PC(TOKEN_PC),.RECEIVER_PC(RECEIVER_PC),.STOP_PC(STOP_PC)) hot(
  .clk(clk),.reset(reset),.cpu_rst(cpu_rst),.rom_trusted(rom_trusted),.hack_plus(hack_plus),.code_protected(code_protected),.irq_context(irq_context),
  .gate_free(gate_free),.gate_owned(gate_owned),.intent_pending(pending),.intent_serial(serial),.intent_owner(owner),.intent_keyseq(key_sequence),
  .intent_profile(profile),.intent_mode(mode),.intent_bank(bank),.intent_save(save),.catalog_live(catalog_live),
  .catalog_published(catalog_published),.catalog_refused(catalog_refused),.capture_failed(1'b0),.catalog_context(catalog_context),
  .cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_mem_write(cpu_mem_write),.cpu_pc(cpu_pc),.selected_page(selected_page),
  .cpu_addr(cpu_addr),.cpu_wdata(cpu_wdata),.cpu_rdata(cpu_rdata),.window_rdata(window_rdata),.admission_proven(admission_proven),.fault(fault));
 int checks=0,lines=0,markers=0,receiver=0,expect_good=0,expect_fault=0,refused=0,pc,pg,rd,wr,a,wd,rv,l,g,o,p,f,n;
 reg [4095:0] tracefile;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit ok,input string msg);begin if(ok!==1'b1)$fatal(1,"%s line=%d pc=%d hotstate=%d fault=%b notice=%b",msg,lines,pc,hot.state,fault,pending);checks++;end endtask
 initial begin
  if(!$value$plusargs("trace=%s",tracefile))$fatal;
  if($value$plusargs("owner=%d",expected_owner))begin end
  if($value$plusargs("seq=%d",expected_keyseq))begin end
  if($value$plusargs("serial=%d",expected_serial))begin end
  if($value$plusargs("profile=%d",expected_profile))begin end
  if($value$plusargs("mode=%d",expected_mode))begin end
  if($value$plusargs("bank=%d",expected_bank))begin end
  if($value$plusargs("save=%d",expected_save))begin end
  if($value$plusargs("rows=%d",rows))begin end
  if($value$plusargs("good=%d",expect_good))begin end
  if($value$plusargs("fault=%d",expect_fault))begin end
  if($value$plusargs("refused=%d",refused))begin end
  catalog_refused=refused!=0;
  f=$fopen(tracefile,"r");if(!f)$fatal;tick;reset=0;tick;
  n=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d",pc,pg,rd,wr,a,wd,rv,l,g,o,p);
  while(n==11)begin
   lines++;cpu_retire=1;cpu_pc=pc;selected_page=pg;cpu_read_intent=rd;cpu_mem_write=wr;cpu_addr=a;cpu_wdata=wd;cpu_rdata=rv;
   app_live=l;gate_free=g;gate_owned=o;catalog_published=p;#0.1;
   if(rd&&!wr&&a>=BASE&&a<=BASE+4&&!expect_fault)ck(window_rdata==rv,"actual metadata read matches independent hardware");
   if(pc==RECEIVER_PC)begin ck(admission_proven&&expect_good,"independent proof before ROM receiver");receiver++;end
   if(!expect_good)ck(!admission_proven,"refusal cannot grant receiver");
   tick;cpu_retire=0;cpu_read_intent=0;cpu_mem_write=0;#0.1;
   if(pc==OPEN1||pc==OPEN2||pc==OPEN3||pc==SAVE1||pc==SAVE2||pc==SAVE3)begin
     ck(pending&&serial==expected_serial&&owner==expected_owner&&key_sequence==expected_keyseq&&profile==expected_profile&&mode==expected_mode&&bank==expected_bank&&save==expected_save,"actual key retirement emitted exact notice");markers++;
   end
   tick;
   n=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d",pc,pg,rd,wr,a,wd,rv,l,g,o,p);
  end
  ck((n==-1||$feof(f))&&markers==1&&receiver==expect_good&&!exhausted,"complete ordinary trace");
  ck(admission_proven==expect_good&&fault==expect_fault,"expected final proof or fault");
  $display("PASS actual key/metadata trace %0d events %0d checks receiver=%d fault=%b",lines,checks,receiver,fault);$finish;
 end
endmodule
