`timescale 1ns/1ps
// Ordinary KEY_POLL, exact protected ROM overlay and CPU-retired capture of stage
// RAM. Actual AOI1 and ADP1 host C clients use independent fixture contexts; no
// page words are preseeded in native RAM. Native graphics commands go
// to an independent functional fixture; no physical or file dispatch.
module tb_atlas_native_office_dialog_repeat_cosim #(
 parameter bit RESULT_CDC=0,
 parameter integer BOOT_EPOCH=77,
 parameter integer H=7,C=5,ENTRY=-1,ZERO_PC=-1,INDEX_PC=-1,DATA_PC=-1,STORE_PC=-1,
 READBACK_PC=-1,ACK_PC=-1,EXIT_PC=-1,STOP_PC=-1,GUI_ENTRY=-1,GUI_DRAW=-1,GUI_TRAP=-1,GUI_DENIED=-1,
 KEY_READ_PC=-1,KEY_STORE_PC=-1,KEY_SEQ_PC=-1,APP_KEY_PC=-1,APP_EVENT_PC=-1,APP_TOGGLE_PC=-1,APP_EXIT_PC=-1,
 OPEN1=-1,SAVE1=-1,OPEN2=-1,SAVE2=-1,OPEN3=-1,SAVE3=-1,ARM=-1,ABORT_PC=-1,META_READ0=-1,META_STORE0=-1,META_CHECK0=-1,EVENT_PC=-1,TOKEN_PC=-1,RECEIVER_PC=-1,HOT_STOP=-1,GUI_POLL=-1,VALID_START=-1,VALID_OK=-1,INIT_SELECTED=-1,PRESENTED=-1,KEY_SAMPLE=-1,UP_WRITE=-1,DOWN_WRITE=-1,CHOICE=-1,CANCEL=-1,GUI_SCRUB_WRITE=-1,GUI_SCRUB_READ=-1,CLOSE_OWNER_READ=-1,CLOSE_BANK_READ=-1,TIMER_VECTOR=-1
);
 localparam integer BASE=26336;
 logic clk=0,h_clk=0,rst=1,capreset=1,run_cpu=0,store_hold=1;
 logic [15:0] rom[0:90111],ram[0:16383],page[0:103],initial_ram[0:16383];
 wire [14:0] pc;wire [15:0] addr,dout,insn,verified_data,selector_rdata,window_rdata,hot_rdata;
 logic [15:0] key=0;
 wire [15:0] video_rdata;wire video_mapped,video_mode;wire [1:0] video_front;
 wire stage_release,notice_ack,scope_rearm,rearm_fault,rearm_busy;
 wire [31:0] notice_ack_serial;
 wire modal_page_verified,modal_release_allowed,choice_ack_allowed,modal_cleaned,modal_fault;
 wire choice_pending,choice_canceled,choice_save,choice_active,choice_visible,choice_bank;
 wire [31:0] choice_serial,choice_ticket;wire [15:0] choice_owner;wire [7:0] choice_profile,choice_mode;wire [8:0] choice_index;
 logic result_ack=0,native_clean_latched=0;
 logic [31:0] result_ack_serial=0,result_ack_ticket=0;
 logic host_confirm=0;
 logic aor_access=0;logic [3:0] aor_addr=0;logic aor_read=0,aor_write=0;logic [31:0] aor_data=0;
 wire [31:0] aor_out;wire aor_wait,aor_hd,aor_cd,aor_hf,aor_cf,aor_closed,aor_fenced,result_ack_ready;
 (* async_reg = "true" *) logic [1:0] aor_close_sync=0,aor_fence_sync=0;
 (* async_reg = "true" *) logic [1:0] confirm_sync=0,aoi_hd_sync=0,adp_hd_sync=0,hfence_sync=0;
 wire scheduler_hold=rearm_busy&&native_clean_latched&&gate_free&&pc==KEY_READ_PC-1;
 wire we,retire,ri,wi,image_ready,store_blocked,load_active,store_fault,selector_fault;
 wire [2:0] sel;wire [16:0] written_words,verified_words;wire [3:0] published_pages;
 logic [4:0] load_cmd=0;logic [16:0] load_addr=0;logic [15:0] load_data=0;
 wire [15:0] local_data=addr<16384 ? ram[addr]:addr==24576 ? key:addr==25760 ? selector_rdata:
    (addr>=BASE&&addr<BASE+4)?window_rdata:(addr>=BASE+4&&addr<BASE+9)?hot_rdata:video_mapped ? video_rdata:addr==16'h6481 ? 16'd1:16'd0;
 atlas_instruction_overlay #(.MAX_PAGES(8)) iram(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),.host_hold(store_hold),
  .load_cmd(load_cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(store_blocked),
  .load_active(load_active),.loader_fault(store_fault),.written_words(written_words),.verified_words(verified_words),
  .verified_read_data(verified_data),.published_pages(published_pages),.pc(pc),.instruction(insn),
  .selector_write(retire&&we&&addr==25760),.selector_wdata(dout),.selector_rdata(selector_rdata),.selected_page(sel),
  .selector_fault(selector_fault),.irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(!run_cpu||store_blocked||scheduler_hold||(sel==0&&(pc==GUI_TRAP||pc==GUI_DENIED))||(sel==5&&(pc==STOP_PC||pc==HOT_STOP))),.instruction(insn),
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
 wire [253:0] context_value={64'(BOOT_EPOCH),64'd88,notice_owner,notice_profile,notice_mode,notice_bank,notice_save,
  notice_serial,ticket,first,rows,notice_seq};
 logic [253:0] host_context=0;
 wire admission_proven,hot_fault;
 atlas_native_office_intent_scope #(.KEY_READ_PC(KEY_READ_PC),.KEY_STORE_PC(KEY_STORE_PC),.KEY_SEQ_PC(KEY_SEQ_PC),.APP_KEY_PC(APP_KEY_PC),
 .APP_EVENT_PC(APP_EVENT_PC),.APP_TOGGLE_PC(APP_TOGGLE_PC),.APP_EXIT_PC(APP_EXIT_PC),.OPEN1(OPEN1),.SAVE1(SAVE1),.OPEN2(OPEN2),.SAVE2(SAVE2),.OPEN3(OPEN3),.SAVE3(SAVE3)) intent(
  .clk(clk),.reset(capreset),.cpu_rst(rst),.rom_trusted(image_ready&&!store_fault&&!selector_fault),.hack_plus(1'b1),.code_protected(1'b1),.app_live(app_live),.irq_context(irq_context),
  .expected_owner(expected_owner),.expected_profile(expected_profile),.expected_mode(expected_mode),.expected_bank(expected_bank),
  .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.bank_owned(addr>=28672),.cpu_pc(pc),.cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),
  .notice_ack(notice_ack),.notice_serial(notice_ack_serial),.pending(notice_live),.serial(notice_serial),.owner(notice_owner),.key_sequence(notice_seq),
  .profile(notice_profile),.mode(notice_mode),.bank(notice_bank),.save(notice_save),.exhausted(exhausted));
 logic [3:0] aoi_addr=0,aoi_be=15;logic aoi_read=0,aoi_write=0;logic [31:0] aoi_data=0;wire [31:0] aoi_out;
 wire aoi_wait,aoi_hd,aoi_cd,aoi_hf,aoi_cf;
 atlas_native_office_intent_window aoi(.h_clk(h_clk),.c_clk(clk),.reset(capreset),
  .h_access(1'b1),.h_live(app_live),.h_boot(64'(BOOT_EPOCH)),.h_generation(64'd88),.h_owner(expected_owner),.h_profile(expected_profile),.h_mode(expected_mode),.h_bank(expected_bank),
  .avs_address(aoi_addr),.avs_read(aoi_read),.avs_write(aoi_write),.avs_byteenable(aoi_be),.avs_writedata(aoi_data),.avs_readdata(aoi_out),.avs_waitrequest(aoi_wait),
  .h_drained(aoi_hd),.c_drained(aoi_cd),.h_nonce_fresh(aoi_hf),.c_nonce_fresh(aoi_cf),.c_live(app_live),.c_boot(64'(BOOT_EPOCH)),.c_generation(64'd88),.c_owner(expected_owner),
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
 wire page_verified,drained,fresh,stage_fault,revoked;wire [2:0] state_code;wire release_page=stage_release;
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
  .STORE_PC(STORE_PC),.READBACK_PC(READBACK_PC),.ACK_PC(ACK_PC),.EXIT_PC(EXIT_PC),.STOP_PC(STOP_PC),.REARM_ENABLED(1)) window(
  .clk(clk),.reset(capreset),.cpu_rst(rst),.rom_trusted(image_ready),.hack_plus(1'b1),.code_protected(1'b1),
  .notice_live(admission_proven),.gate_owned(gate_owned),.irq_context(irq_context),.lifecycle_release(stage_release),.lifecycle_rearm(scope_rearm),.context_value(context_value),
  .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.cpu_pc(pc),.selected_page(sel),.cpu_addr(addr),
  .cpu_wdata(dout),.cpu_rdata(local_data),.window_rdata(window_rdata),.stream_scope_live(stream_scope_live),
  .stream_req_valid(stream_req_valid),.stream_index(stream_index),.stream_req_ready(stream_req_ready),
  .stream_rsp_valid(stream_rsp_valid),.stream_rsp_ready(stream_rsp_ready),.stream_rsp_data(stream_rsp_data),
  .stream_complete(stream_complete),.capture_verified(capture_verified),.fault(capture_fault));
 atlas_office_dialog_hot_scope #(.BASE(BASE+4),.ARM(ARM),.ABORT_PC(ABORT_PC),.META_READ0(META_READ0),.META_STORE0(META_STORE0),
 .META_CHECK0(META_CHECK0),.EVENT_PC(EVENT_PC),.TOKEN_PC(TOKEN_PC),.RECEIVER_PC(RECEIVER_PC),.STOP_PC(HOT_STOP),.REARM_ENABLED(1)) hot_scope(
  .clk(clk),.reset(capreset),.cpu_rst(rst),.rom_trusted(image_ready&&!store_fault&&!selector_fault),.hack_plus(1'b1),.code_protected(1'b1),.irq_context(irq_context),.gate_free(gate_free),.gate_owned(gate_owned),
  .intent_pending(notice_live),.lifecycle_rearm(scope_rearm),.intent_serial(notice_serial),.intent_owner(notice_owner),.intent_keyseq(notice_seq),.intent_profile(notice_profile),.intent_mode(notice_mode),.intent_bank(notice_bank),.intent_save(notice_save),
  .catalog_live(notice_live),.catalog_published((state_code==5||state_code==6)&&confirm_sync[1]),.catalog_refused(catalog_refused),.capture_failed(capture_fault||stage_fault||revoked),.catalog_context(context_value),
  .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.cpu_pc(pc),.selected_page(sel),.cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),
  .window_rdata(hot_rdata),.admission_proven(admission_proven),.fault(hot_fault));
 tb_atlas_dialog_video_model gpu(.clk(clk),.retire(retire),.ri(ri),.we(we),.addr(addr),.dout(dout),
 .active_app_bank(ram[2806][0]),.timer_vector(15'(TIMER_VECTOR)),.rdata(video_rdata),.mapped(video_mapped),.front(video_front),.mode(video_mode));
 wire present_proven=video_mode&&{14'd0,video_front}==ram[13722]&&ram[13746]==0&&ram[13744]==0&&ram[13747]==0;
 atlas_native_office_dialog_scope #(.ENTRY(GUI_ENTRY),.VALID_START(VALID_START),.VALID_OK(VALID_OK),.INIT_SELECTED(INIT_SELECTED),.PRESENTED(PRESENTED),
 .KEY_SAMPLE(KEY_SAMPLE),.UP_WRITE(UP_WRITE),.DOWN_WRITE(DOWN_WRITE),.CHOICE(CHOICE),.CANCEL(CANCEL),.DENIED(GUI_DENIED),.TRAP(GUI_TRAP)) choice_scope(
 .clk(clk),.reset(capreset),.cpu_rst(rst),.rom_trusted(image_ready),.hack_plus(1'b1),.code_protected(1'b1),.modal_live(app_live),
 .notice_pending(notice_live),.page_verified(modal_page_verified),.gate_owned(gate_owned),.present_proven(present_proven),.irq_context(irq_context),
 .expected_serial(notice_serial),.expected_ticket(ticket),.expected_owner(notice_owner),.expected_profile(notice_profile),.expected_mode(notice_mode),
 .expected_bank(notice_bank),.expected_save(notice_save),.expected_first(first),.expected_rows(rows),
 .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.cpu_pc(pc),.selected_page(sel),.cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),
 .result_ack(choice_ack_allowed),.ack_serial(result_ack_serial),.ack_ticket(result_ack_ticket),.pending(choice_pending),.canceled(choice_canceled),.save(choice_save),.active(choice_active),
 .visible(choice_visible),.bank(choice_bank),.serial(choice_serial),.ticket(choice_ticket),.owner(choice_owner),.profile(choice_profile),.mode(choice_mode),.index(choice_index));
 atlas_office_dialog_page_admission #(.ENTRY(GUI_ENTRY),.CHOICE(CHOICE),.CANCEL(CANCEL),.DENIED(GUI_DENIED),.TRAP(GUI_TRAP),
 .SCRUB_WRITE(GUI_SCRUB_WRITE),.SCRUB_READ(GUI_SCRUB_READ),.CLOSE_OWNER_READ(CLOSE_OWNER_READ),.CLOSE_BANK_READ(CLOSE_BANK_READ),.REARM_ENABLED(1)) modal(
 .clk(clk),.reset(capreset),.cpu_rst(rst),.rom_trusted(image_ready),.hack_plus(1'b1),.code_protected(1'b1),.notice_live(notice_live),.gate_owned(gate_owned),.irq_context(irq_context),
 .context_value(context_value),.capture_verified(capture_verified),.stage_release_accepted(stage_release),.lifecycle_rearm(scope_rearm),
 .cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.cpu_pc(pc),.selected_page(sel),.cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),
 .choice_pending(choice_pending),.choice_canceled(choice_canceled),.choice_serial(choice_serial),.choice_ticket(choice_ticket),.choice_index(choice_index),
 .result_ack(result_ack&&(!RESULT_CDC||result_ack_ready)),.ack_serial(result_ack_serial),.ack_ticket(result_ack_ticket),.page_verified(modal_page_verified),.release_allowed(modal_release_allowed),
 .choice_ack_allowed(choice_ack_allowed),.cleaned(modal_cleaned),.fault(modal_fault));
 // Explicit independent HPS context from the already verified catalog
 // issue; CPU expected context from original notice, result context
 // from retired scope. No guest RAM or test-supplied row enters AOR1.
 wire [225:0] actual_choice_context={64'(BOOT_EPOCH),64'd88,choice_owner,choice_profile,choice_mode,choice_bank,choice_save,choice_serial,choice_ticket};
 atlas_native_office_result_window aor(
  .h_clk(h_clk),.c_clk(clk),.reset(capreset),.h_access(aor_access),.h_live(h_live),.h_context(host_context[253:28]),
  .avs_address(aor_addr),.avs_read(aor_read),.avs_write(aor_write),.avs_byteenable(4'hf),.avs_writedata(aor_data),.avs_readdata(aor_out),.avs_waitrequest(aor_wait),
  .h_drained(aor_hd),.c_drained(aor_cd),.h_nonce_fresh(aor_hf),.c_nonce_fresh(aor_cf),.h_closed_drained(aor_closed),.h_fenced(aor_fenced),
  .c_live(image_ready&&app_live&&!store_fault&&!selector_fault&&!modal_fault),.c_notice_pending(notice_live),.c_result_pending(choice_pending),
  .c_native_clean(modal_cleaned&&native_clean_latched&&scheduler_hold),.c_gate_free(gate_free),
  .c_context(context_value[253:28]),.c_result_context(actual_choice_context),.c_canceled(choice_canceled),.c_index(choice_index));
 atlas_office_dialog_rearm #(.RESULT_DRAIN_REQUIRED(RESULT_CDC)) supervisor(
 .clk(clk),.reset(capreset),.epoch_live(image_ready),.context_live(notice_live),.session_begin(modal_release_allowed&&!rearm_busy),
 .notice_pending(notice_live),.context_value(context_value),.stage_page_verified(page_verified),.modal_release_allowed(modal_release_allowed),
 .choice_ack_accepted(choice_ack_allowed),.modal_cleaned(modal_cleaned),.native_clean(native_clean_latched),.gate_free(gate_free),
 .aoi_h_drained(aoi_hd_sync[1]),.aoi_c_drained(aoi_cd),.adp_h_drained(adp_hd_sync[1]),.adp_c_drained(drained),
 .aor_h_closed_drained(aor_close_sync[1]),.aor_c_drained(aor_cd),.result_ack_ready(result_ack_ready),
 .participant_fault((RESULT_CDC&&aor_fence_sync[1])||capture_fault||hot_fault||modal_fault||stage_fault||revoked||hfence_sync[1]||store_fault||selector_fault),
 .stage_release(stage_release),.notice_ack(notice_ack),.rearm(scope_rearm),.fault(rearm_fault),.busy(rearm_busy),.notice_ack_serial(notice_ack_serial));
 integer releases=0,notice_acks=0,rearms=0;
 always_ff @(posedge clk)begin
  if(capreset)begin aor_close_sync<=0;aor_fence_sync<=0;confirm_sync<=0;aoi_hd_sync<=0;adp_hd_sync<=0;hfence_sync<=0;native_clean_latched<=0;ticket<=1;releases<=0;notice_acks<=0;rearms<=0;end
  else begin
   aor_close_sync<={aor_close_sync[0],aor_closed};aor_fence_sync<={aor_fence_sync[0],aor_fenced};
   confirm_sync<={confirm_sync[0],host_confirm};aoi_hd_sync<={aoi_hd_sync[0],aoi_hd};adp_hd_sync<={adp_hd_sync[0],h_drained};hfence_sync<={hfence_sync[0],h_fenced};
   if(stage_release)releases<=releases+1;
   if(notice_ack)notice_acks<=notice_acks+1;
   if(modal_cleaned)native_clean_latched<=1;
   if(scope_rearm)begin native_clean_latched<=0;ticket<=ticket+1;rearms<=rearms+1;end
  end
 end
 reg [4095:0] romfile,fixture,video_a,video_b,bank_file,tile_file,expected_app,expected_open0,expected_open1,expected_save0,expected_save1;
 localparam integer SPAN=204960;
 logic [15:0] oracle_app[0:SPAN-1],oracle_open0[0:SPAN-1],oracle_open1[0:SPAN-1],oracle_save0[0:SPAN-1],oracle_save1[0:SPAN-1],original_banks[0:28671];
 int checks=0,clocks=0,retired=0,key_samples=0,stores=0,reads=0,acks=0,f,i,k,rc,pr,rw,initial_selector,initial_front,initial_bank,sv=0;
 logic [15:0] word;
 reg [63:0] op,a,b,c,d;reg [31:0] val;wire cpu_verified_bit=page_verified;
 task tick;begin @(negedge clk);#0.1;clocks++;end endtask
 task ck(input bit ok,input string msg);begin if(ok!==1'b1)$fatal(1,"%s PC=%d sel=%d addr=%d hot=%d capture=%d stage=%d modal=%d supervisor=%d notice=%b seq=%d fault=%b%b%b%b",msg,pc,sel,addr,hot_scope.state,window.state,state_code,modal.state,supervisor.state,notice_live,notice_seq,hot_fault,capture_fault,modal_fault,rearm_fault);checks++;end endtask
 task frame_check(input integer framekind);
  logic [15:0] expected_pixel,actual_pixel;integer mismatched,first_bad;
  begin
   mismatched=0;first_bad=-1;ck(video_mode&&video_front<2,"valid graphics front");
   for(integer j=0;j<SPAN;j++)begin
    case(framekind)
     0:expected_pixel=oracle_app[j];
     1:expected_pixel=oracle_open0[j];
     2:expected_pixel=oracle_open1[j];
     3:expected_pixel=oracle_save0[j];
     4:expected_pixel=oracle_save1[j];
     default:$fatal;
    endcase
    actual_pixel=video_front==0 ? gpu.surface_a[j]:gpu.surface_b[j];
    if(actual_pixel!==expected_pixel)begin mismatched++;if(first_bad==-1)first_bad=j;end
   end
   if(mismatched)$fatal(1,"pixel mismatch frame=%d front=%d %d of %d first=%d",framekind,video_front,mismatched,SPAN,first_bad);
   checks+=SPAN;
  end
 endtask
 task assert_banks;
  for(integer j=0;j<28672;j++)ck(gpu.banks[j]===original_banks[j],"application/font bank unchanged");
 endtask
 task step_modal(input [15:0] kkey);
 integer previous_samples;
 begin previous_samples=key_samples;key=kkey;run_cpu=1;k=0;while(!(key_samples>previous_samples&&sel==0&&pc==GUI_POLL)&&pc!=GUI_TRAP&&pc!=GUI_DENIED&&k<2500000)begin tick;k++;end
  ck(k<2500000&&key_samples>previous_samples&&sel==0&&pc==GUI_POLL,"actual modal returns to poll after key retirement");run_cpu=0;tick;end
 endtask
 // Report the first independent refusal, before it can become a later
 // timeout. This records only simulated bus/state evidence.
 always @(posedge clk)if(!capreset)begin
  if(!modal.fault_q&&modal.bad)$fatal(1,"modal refusal pc=%d addr=%d we=%b ri=%b retire=%b wd=%h rd=%h pos=%d await=%b state=%d base=%b choice=%b match=%b proof=%b gate=%b pending=%b idx=%d exactw=%b exactr=%b wrong=%b",pc,addr,we,ri,retire,dout,local_data,modal.pos,modal.await_read,modal.state,modal.bad_base,modal.bad_choice,modal.matching,modal.proof_live,gate_owned,choice_pending,choice_index,modal.exact_write,modal.exact_read,modal.wrong_access);
  if(!supervisor.fault_q&&supervisor.bad)$fatal(1,"supervisor refusal pc=%d state=%d participants=%b gate=%b clean=%b modalstate=%d modal_fault=%b notice=%b match=%b",pc,supervisor.state,supervisor.participant_fault,gate_free,native_clean_latched,modal.state,modal_fault,notice_live,supervisor.match);
 end
 always @(posedge clk)if(run_cpu&&retire)begin
  retired<=retired+1;
  if(pc==KEY_SAMPLE&&sel==0&&ri)begin ck(local_data==key,"real key sample");key_samples<=key_samples+1;end
  if(pc==RECEIVER_PC&&sel==5)ck(admission_proven&&gate_owned&&notice_live,"actual retired claim");
  if(pc==DATA_PC&&sel==5)begin ck(ri&&!we&&addr==BASE+2&&local_data==page[reads],"actual stage data");reads<=reads+1;end
  if(pc==ACK_PC&&sel==5)begin ck(we&&addr==BASE+3&&dout==acks,"ordered ACK");acks<=acks+1;end
  if(we&&addr<16384)begin
   if(addr>=3616&&addr<3720&&sel==5)begin
    ck(addr==3616+stores&&dout==page[stores],"exact native store");stores<=stores+1;ram[addr]<=dout;
   end else ram[addr]<=dout;
  end else if(we)ck(addr==BASE+1||addr==BASE+3||addr==25760||video_mapped,"no unexpected/file MMIO write");
  if(ri&&!we&&addr>=16384)ck(addr==24576||addr==25760||(addr>=BASE&&addr<BASE+9)||video_mapped||addr==16'h6481||addr==16'h6486||addr==25667,"no unexpected/file MMIO read");
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
   !$value$plusargs("va=%s",video_a)||!$value$plusargs("vb=%s",video_b)||!$value$plusargs("banks=%s",bank_file)||!$value$plusargs("tile=%s",tile_file)||
   !$value$plusargs("app=%s",expected_app)||!$value$plusargs("open0=%s",expected_open0)||!$value$plusargs("open1=%s",expected_open1)||
   !$value$plusargs("save0=%s",expected_save0)||!$value$plusargs("save1=%s",expected_save1))$fatal;
  $readmemh(romfile,rom);$readmemh(video_a,gpu.surface_a);$readmemh(video_b,gpu.surface_b);$readmemh(bank_file,gpu.banks);$readmemh(bank_file,original_banks);
  $readmemh(tile_file,gpu.tile);$readmemh(expected_app,oracle_app);$readmemh(expected_open0,oracle_open0);$readmemh(expected_open1,oracle_open1);
  $readmemh(expected_save0,oracle_save0);$readmemh(expected_save1,oracle_save1);
  f=$fopen(fixture,"r");if(!f)$fatal;
  rc=$fscanf(f,"%d %d %d %d %d",pr,rw,initial_selector,initial_front,initial_bank);ck(rc==5,"fixture");
  for(i=0;i<16384;i++)begin if($fscanf(f,"%h",word)!=1)$fatal;ram[i]=word;initial_ram[i]=word;end
  for(i=0;i<6;i++)begin if($fscanf(f,"%h",word)!=1)$fatal;gpu.cursor_shadow[i]=word;gpu.cursor_live[i]=word;end
  gpu.bank=initial_bank;gpu.front=initial_front;gpu.mode=1;
  for(i=0;i<104;i++)ck(ram[3616+i]==0,"native page initially zero");
  #0.1;ck(gate_free&&initial_selector==0&&ram[155]==14&&ram[2805]==2,"ordinary app fixture");
  expected_owner=ram[3610];expected_profile=pr;expected_mode=ram[2805];expected_bank=ram[2806][0];first=0;rows=rw;
  repeat(4)tick;rst=0;repeat(2)tick;load_cmd=1;tick;ck(load_active,"overlay begin");
  for(i=0;i<90112;i++)begin load_cmd=2;load_addr=i;load_data=rom[i];tick;end
  ck(written_words==90112&&!store_fault,"load all words");
  for(i=0;i<90112;i++)begin load_cmd=4;load_addr=i;load_data=rom[i];tick;load_cmd=0;tick;ck(verified_data===rom[i],"exact ROM readback");end
  load_cmd=8;tick;load_cmd=0;ck(image_ready&&published_pages==8&&verified_words==90112&&!store_fault&&sel==0,"publish");
  store_hold=0;tick;capreset=0;repeat(140)tick;ck(drained&&fresh&&h_drained&&h_fresh&&aoi_hd&&aoi_cd&&aoi_hf&&aoi_cf,"both transports fresh");
  force dut.reg_pc=15'(KEY_READ_PC-1);tick;release dut.reg_pc;tick;ck(pc==KEY_READ_PC-1&&sel==0,"ordinary KEY_POLL fixture");frame_check(0);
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
     sv=a;stores=0;reads=0;acks=0;ck(pc==KEY_READ_PC-1&&sel==0&&gate_free&&!notice_live&&!rearm_busy,"new ordinary scheduler event");
     host_confirm=0;repeat(4)tick;key=146+sv;run_cpu=1;k=0;while(!notice_live&&k<6000)begin tick;k++;end
     ck(k<6000&&notice_live&&notice_serial==ticket&&notice_owner==expected_owner&&notice_profile==pr&&notice_save==sv&&notice_seq==ram[24],"actual fresh ordinary notice");
     val=notice_seq;
    end
    14:begin
     ck(!confirm_sync[1]&&a==ticket&&b==ticket,"new stage context only after previous rearm");
     host_context={64'(BOOT_EPOCH),64'd88,c[15:0],c[23:16],c[31:24],c[32],c[33],a[31:0],b[31:0],c[45:37],c[36:34],d[15:0]};
     h_live=1;if(RESULT_CDC)aor_access=1;#0.1;ck(host_context==context_value,"host observation agrees with CPU context");val=1;
    end
    17:begin
     ck(state_code==5&&host_context==context_value&&!stores&&!gate_owned,"C publication postproof before CPU admission");
     host_confirm=1;val=1;
    end
    18:begin
     k=0;while(!(sel==0&&pc==GUI_POLL)&&pc!=HOT_STOP&&pc!=STOP_PC&&pc!=GUI_TRAP&&pc!=GUI_DENIED&&k<3000000)begin tick;k++;end
     ck(k<3000000&&sel==0&&pc==GUI_POLL&&stores==104&&reads==104&&acks==104&&ram[3724]==1,"actual parsed and drawn");
     run_cpu=0;tick;ck(choice_visible&&modal_page_verified&&!capture_verified&&releases==ticket&&drained&&h_drained,"released staging but valid modal");
     frame_check(sv?3:1);val=stores;
    end
    20:begin step_modal(a[15:0]);if(a==133)begin ck(ram[3726]==1,$sformatf("native down selected row=%d latch=%d key=%d",ram[3726],ram[3728],ram[3727]));frame_check(sv?4:2);end val=ram[3726];end
    21:begin
     key=a;run_cpu=1;k=0;while(!choice_pending&&k<10000)begin tick;k++;end
     ck(k<10000&&choice_pending&&choice_serial==ticket&&choice_ticket==ticket,"independent native choice");
     run_cpu=0;tick;val={choice_canceled,choice_save,21'd0,choice_index};
    end
    22:begin
     key=0;run_cpu=1;k=0;while(!(sel==0&&pc==KEY_READ_PC-1&&gate_free&&native_clean_latched)&&k<40000)begin tick;k++;end
     ck(k<40000&&scheduler_hold&&choice_pending&&modal_cleaned&&drained&&h_drained,"actual scrub at held scheduler boundary");
     for(i=3616;i<=3731;i++)ck(ram[i]==0,"actual native scrub exact");
     run_cpu=0;tick;val=choice_index;
    end
    24:begin
     ck(choice_pending&&modal_cleaned&&gate_free&&scheduler_hold&&notice_live&&(!RESULT_CDC||result_ack_ready),"only actual cleaned result ack");
     tick;result_ack_serial=a;result_ack_ticket=b;result_ack=1;#0.1;ck(choice_ack_allowed,"trusted result ACK reaches CPU domain");tick;result_ack=0;k=0;
     while(rearms<a&&k<1000)begin tick;k++;end
     ck(k<1000&&rearms==a&&notice_acks==a&&releases==a&&!notice_live&&!choice_pending&&!rearm_busy&&!rearm_fault&&!hot_fault&&!capture_fault&&!modal_fault&&!h_fenced,
        "real result/notice ACK and common rearm without reset");
     host_confirm=0;repeat(5)tick;val=rearms;
    end
    26:begin
     run_cpu=1;k=0;tick;tick;while(!(sel==0&&pc==KEY_READ_PC-1&&ram[155]==14)&&k<3000000)begin tick;k++;end
     ck(k<3000000&&sel==0&&pc==KEY_READ_PC-1&&ram[155]==14&&gate_free,"actual app redraw");
     run_cpu=0;tick;frame_check(0);assert_banks;val=ticket;
    end
    27:begin
     // Trusted simulation observation only: CPU is held at the actual
     // clean scheduler boundary. No host-facing address/CDC is defined.
     ck(!RESULT_CDC&&!run_cpu&&scheduler_hold&&modal_cleaned&&gate_free&&notice_live&&choice_pending,"coherent actual result snapshot");
     case(a)
      0:val=choice_serial;1:val=choice_ticket;2:val=choice_owner;3:val=choice_index;
      4:val=choice_profile;5:val=choice_mode;6:val=choice_bank;7:val=choice_save;8:val=choice_canceled;
      default:$fatal(1,"invalid result snapshot field");
     endcase
    end
    28:begin
     ck(RESULT_CDC&&!run_cpu&&choice_pending&&modal_cleaned&&aor_hd&&aor_cd&&aor_access&&!aor_fenced,"transport ACK does not consume native result");
     aor_access=0;k=0;while(!result_ack_ready&&k<100)begin tick;k++;end
     ck(k<100&&aor_close_sync[1]&&aor_cd&&choice_pending&&result_ack_ready,"closed joint result transport before terminal ACK");val=1;
    end
    29:begin ck(RESULT_CDC,"result read enabled");aor_addr=a;aor_read=1;#0.1;val=aor_out;end
    30:begin ck(RESULT_CDC,"result write enabled");aor_addr=a;aor_data=b;aor_write=1;end
    31:val={28'd0,aor_cf,aor_hf,aor_cd,aor_hd};
    32:begin
     ck(RESULT_CDC&&!run_cpu&&sel==0&&pc==KEY_READ_PC-1&&ram[155]==14&&!rearm_busy&&!notice_live&&!choice_pending&&
       gate_free&&aor_closed&&aor_cd&&aor_close_sync[1]&&rearms==a&&supervisor.serial_high==a&&supervisor.ticket_high==b&&
       ram[3610]==c[15:0]&&expected_profile==c[23:16]&&ram[2805]==c[31:24]&&ram[2806]==c[32]&&!c[33],
       "exact actual post-rearm OPEN identity and result closure");val=1;
    end
    25:begin ck(a<104&&!confirm_sync[1]&&!stores,"independent expected page scoreboard only");page[a]=b;end
    12:val=checks;
    13:val=retired;
    default:$fatal(1,"unknown fixture command");
   endcase
   @(posedge h_clk);#0.1;$display("R %h %h %h",val,h_drained,drained);$fflush();
   avs_read=0;avs_write=0;avs_byteenable=15;aoi_read=0;aoi_write=0;aor_read=0;aor_write=0;
   rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  end
  $fclose(f);$finish;
 end
endmodule
