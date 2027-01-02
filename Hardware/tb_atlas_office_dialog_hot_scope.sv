`timescale 1ns/1ps
module tb_atlas_office_dialog_hot_scope #(parameter bit LIFECYCLE=0);
 localparam integer BASE=26340,ARM=30000,ABORT_PC=30010,META_READ0=30020,META_STORE0=30022,META_CHECK0=30023,
 EVENT_PC=30040,TOKEN_PC=30044,RECEIVER_PC=29900,STOP_PC=30060;
 logic clk=0,reset=1,cpu_rst=0,rom_trusted=1,hack_plus=1,code_protected=1,irq_context=0,gate_free=1,gate_owned=0;
 logic intent_pending=1,lifecycle_rearm=0;logic [31:0] intent_serial=32'h12340001;logic [15:0] intent_owner=8,intent_keyseq=9;
 logic [7:0] intent_profile=2,intent_mode=2;logic intent_bank=1,intent_save=0;
 logic catalog_live=1,catalog_published=0,catalog_refused=0,capture_failed=0;logic [63:0] boot=77,generation=88;logic [31:0] ticket=2,cat_serial=32'h12340001;
 logic [15:0] cat_owner=8;logic [8:0] first=4;logic [2:0] rows=4;
 wire [253:0] catalog_context={boot,generation,cat_owner,intent_profile,intent_mode,intent_bank,intent_save,cat_serial,ticket,first,rows,intent_keyseq};
 logic cpu_retire=0,cpu_read_intent=0,cpu_mem_write=0;logic [14:0] cpu_pc=0;logic [2:0] selected_page=5;
 logic [15:0] cpu_addr=0,cpu_wdata=0,cpu_rdata=0;wire [15:0] window_rdata;
 wire admission_proven,fault;
 atlas_office_dialog_hot_scope #(.BASE(BASE),.ARM(ARM),.ABORT_PC(ABORT_PC),.META_READ0(META_READ0),.META_STORE0(META_STORE0),
 .META_CHECK0(META_CHECK0),.EVENT_PC(EVENT_PC),.TOKEN_PC(TOKEN_PC),.RECEIVER_PC(RECEIVER_PC),.STOP_PC(STOP_PC),.REARM_ENABLED(LIFECYCLE)) dut(.*);
 int checks=0;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit okay,input string msg);begin if(okay!==1'b1)$fatal(1,"%s pos=%d state=%d",msg,dut.pos,dut.state);checks++;end endtask
 task event_at(input integer pc,input bit rd,wr,input integer addr,input [15:0] value);
 begin cpu_pc=pc;cpu_read_intent=rd;cpu_mem_write=wr;cpu_addr=addr;cpu_wdata=value;cpu_rdata=value;cpu_retire=1;#0.1;tick;
   cpu_retire=0;cpu_read_intent=0;cpu_mem_write=0;#0.1;end endtask
 task restart;begin reset=1;tick;reset=0;cpu_rst=0;rom_trusted=1;hack_plus=1;code_protected=1;irq_context=0;gate_free=1;gate_owned=0;
  intent_pending=1;catalog_live=1;catalog_published=0;catalog_refused=0;capture_failed=0;boot=77;generation=88;cat_owner=8;cat_serial=32'h12340001;intent_serial=32'h12340001;ticket=2;selected_page=5;tick;
  ck(!admission_proven&&!fault,"fresh");
 end endtask
 task arm;begin event_at(ARM,0,0,0,0);cpu_addr=BASE;#0.1;ck(window_rdata==0&&!admission_proven,"unpublished metadata hidden");end endtask
 task ready;begin catalog_published=1;cpu_addr=BASE;#0.1;ck(window_rdata==1,"matched real notice and stage ready");end endtask
 function automatic [15:0] word(input int i);
  case(i)0:word=cat_serial[15:0];1:word=cat_serial[31:16];2:word=4;default:word=2;endcase
 endfunction
 task metadata(input int i);begin
  cpu_pc=META_READ0+5*i;cpu_addr=BASE+1+i;#0.1;ck(window_rdata==word(i),"exact metadata");
  event_at(META_READ0+5*i,1,0,BASE+1+i,word(i));
  event_at(META_STORE0+5*i,0,1,3720+i,word(i));
  event_at(META_CHECK0+5*i,1,0,3720+i,word(i));
  ck(!fault&&!admission_proven,"metadata alone no permission");
 end endtask
 task claimed;begin
  for(integer i=0;i<4;i++)metadata(i);
  event_at(EVENT_PC,0,1,3525,32);gate_free=0;
  event_at(TOKEN_PC,0,1,3526,16);gate_owned=1;cpu_addr=BASE;#0.1;
  ck(window_rdata==4&&admission_proven&&!fault,"exact ordered claims");
  event_at(RECEIVER_PC,0,0,0,0);ck(admission_proven,"handoff");
 end endtask
 task failed;begin ck(fault&&!admission_proven,"sticky refusal");cpu_pc=META_READ0;cpu_addr=BASE+1;#0.1;ck(window_rdata==0,"metadata hidden");end endtask
 task clean_rearm;begin
  catalog_published=0;gate_owned=0;gate_free=1;tick;intent_pending=0;catalog_live=0;tick;
  lifecycle_rearm=1;tick;lifecycle_rearm=0;#0.1;ck(!fault&&!admission_proven,"clean hot scope rearm");
 end endtask
 task newer(input [31:0] s,t);begin
  cat_serial=s;intent_serial=s;ticket=t;intent_pending=1;catalog_live=1;selected_page=5;
 end endtask
 initial begin
  if(LIFECYCLE)begin
   restart;arm;ready;claimed;clean_rearm;newer(32'h12340002,3);arm;ready;claimed;clean_rearm;
   newer(32'h12340002,4);event_at(ARM,0,0,0,0);failed;
   restart;arm;ready;claimed;clean_rearm;newer(32'h12340002,2);arm;catalog_published=1;tick;failed;
   restart;arm;ready;claimed;clean_rearm;newer(32'h12340002,3);generation=89;arm;catalog_published=1;tick;failed;
   restart;arm;ready;claimed;lifecycle_rearm=1;tick;lifecycle_rearm=0;failed;
   restart;arm;ready;claimed;catalog_published=0;gate_owned=0;gate_free=1;tick;intent_pending=0;catalog_live=0;tick;catalog_refused=1;lifecycle_rearm=1;tick;lifecycle_rearm=0;failed;
   restart;arm;event_at(ABORT_PC,0,0,0,0);intent_pending=0;lifecycle_rearm=1;tick;lifecycle_rearm=0;failed;
   $display("PASS hot admission repeat/rearm: %0d checks",checks);$finish;
  end
  restart;arm;ready;claimed;catalog_published=0;tick;ck(admission_proven,"stage can complete after handoff");
  intent_pending=0;#0.1;ck(!admission_proven,"intent revokes permission");tick;failed;
  restart;arm;ready;claimed;catalog_refused=1;#0.1;ck(!admission_proven,"late host refusal revokes immediately");tick;failed;
  restart;arm;ready;claimed;capture_failed=1;#0.1;ck(!admission_proven,"downstream capture failure revokes immediately");tick;failed;
  restart;arm;event_at(ABORT_PC,0,0,0,0);ck(!fault&&!admission_proven,"unpublished bounded abort");
  restart;arm;catalog_refused=1;cpu_addr=BASE;#0.1;ck(window_rdata==2&&!admission_proven,"explicit host refusal");event_at(ABORT_PC,0,0,0,0);ck(!fault&&!admission_proven,"clean refused abort");
  restart;arm;catalog_published=1;cat_owner=9;tick;failed;
  restart;arm;ready;event_at(META_READ0+5,1,0,BASE+2,16'h1234);failed;
  restart;arm;ready;event_at(META_READ0,1,0,BASE+1,0);failed;
  restart;arm;ready;event_at(META_READ0,1,0,BASE+1,1);event_at(META_STORE0,0,1,3720,2);failed;
  restart;arm;ready;event_at(META_READ0,1,0,BASE+1,1);event_at(META_STORE0,0,1,3720,1);event_at(META_CHECK0,1,0,3720,0);failed;
  restart;arm;ready;metadata(0);ticket=3;tick;failed;
  restart;arm;ready;metadata(0);irq_context=1;#0.1;ck(window_rdata==0&&!admission_proven,"IRQ masks");tick;failed;
  restart;arm;ready;event_at(EVENT_PC,0,1,3525,32);failed;
  restart;arm;ready;metadata(0);event_at(ABORT_PC,0,0,0,0);failed;
  $display("PASS ordinary dialog metadata scope: %0d checks",checks);$finish;
 end
endmodule
