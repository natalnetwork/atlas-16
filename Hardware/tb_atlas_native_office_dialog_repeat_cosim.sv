`timescale 1ns/1ps
// Ordinary KEY_POLL, exact protected ROM overlay and CPU-retired capture of stage
// RAM. Actual AOI1 and ADP1 host C clients use independent fixture contexts; no
// page words are preseeded in native RAM. Native graphics commands go
// to an independent functional fixture. Optional same-CPU OPEN uses
// actual AFSB/AOW3 with explicit synthetic cold entry/authorization.
// No physical mapping or media access.
module tb_atlas_native_office_dialog_repeat_cosim #(
 parameter bit RESULT_CDC=0,CONTINUOUS_OPEN=0,AON1=0,OFFER_CDC=0,OFFER_WINDOW=0,REPEAT_OPEN=0,
 parameter integer SCHED_PC=-1,AOL_READ_PC=-1,ACTOR_ENTRY_PC=-1,ACTOR_RETURN_PC=-1,
 parameter integer O_ENTRY=-1,O_DONE=-1,O_STOP=-1,O_GATE_STOP=-1,O_INNER_ENTRY=-1,O_INNER_DONE=-1,
 O_TX_START=-1,O_TX_END=-1,O_FAIL=-1,O_ECHO_START=-1,O_ECHO_END=-1,O_STAGE_READY=-1,O_STAGE_WRITE=-1,
 O_CRC_OK=-1,O_SCRUB_READ=-1,O_SCRUB_END=-1,O_COUNT_ADDR=-1,
 parameter logic [97:0] O_SCRATCH_MASK=0,
 parameter integer BOOT_EPOCH=77,
 parameter integer H=7,C=5,ENTRY=-1,ZERO_PC=-1,INDEX_PC=-1,DATA_PC=-1,STORE_PC=-1,
 READBACK_PC=-1,ACK_PC=-1,EXIT_PC=-1,STOP_PC=-1,GUI_ENTRY=-1,GUI_DRAW=-1,GUI_TRAP=-1,GUI_DENIED=-1,
 KEY_READ_PC=-1,KEY_STORE_PC=-1,KEY_SEQ_PC=-1,APP_KEY_PC=-1,APP_EVENT_PC=-1,APP_TOGGLE_PC=-1,APP_EXIT_PC=-1,
 OPEN1=-1,SAVE1=-1,OPEN2=-1,SAVE2=-1,OPEN3=-1,SAVE3=-1,ARM=-1,ABORT_PC=-1,META_READ0=-1,META_STORE0=-1,META_CHECK0=-1,EVENT_PC=-1,TOKEN_PC=-1,RECEIVER_PC=-1,HOT_STOP=-1,GUI_POLL=-1,VALID_START=-1,VALID_OK=-1,INIT_SELECTED=-1,PRESENTED=-1,KEY_SAMPLE=-1,UP_WRITE=-1,DOWN_WRITE=-1,CHOICE=-1,CANCEL=-1,GUI_SCRUB_WRITE=-1,GUI_SCRUB_READ=-1,CLOSE_OWNER_READ=-1,CLOSE_BANK_READ=-1,TIMER_VECTOR=-1
);
 localparam integer BASE=26336;
 localparam integer POLL_PC=AON1?SCHED_PC:KEY_READ_PC-1;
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
 wire scheduler_hold=rearm_busy&&native_clean_latched&&gate_free&&pc==POLL_PC;
 wire we,retire,ri,wi,image_ready,store_blocked,load_active,store_fault,selector_fault;
 wire [2:0] sel;wire [16:0] written_words,verified_words;wire [3:0] published_pages;
 logic [4:0] load_cmd=0;logic [16:0] load_addr=0;logic [15:0] load_data=0;

 // Same CPU and same RAM as the dialog. Cold gate invocation and the
 // already-qualified file grant publication below are explicit test-only
 // fixtures; the actual file frontend, transport and witness are RTL.
 wire [15:0] file_data,echo_data;
 wire file_select=CONTINUOUS_OPEN&&addr>=26304&&addr<=26309;
 wire echo_select=CONTINUOUS_OPEN&&addr>=26320&&addr<=26327;
 logic open_running=0,open_delivered=0,drain_reported=0;
 integer open_event=0,open_frames=0,open_bank=0,open_version=0,completed_opens=0;
 logic [15:0] open_expected[0:28671],pre_open_ram[0:16383],open_pixels[0:204959];
 reg [4095:0] open_expected_file,open_pixel_file,open_expected2_file,open_pixel2_file;
  logic [63:0] BOOT=0,LEASE=0;logic [15:0] OWNER=0;logic [31:0] EPOCH=0;logic revoke=0;
 logic arm=0,install=0,host_cmd_valid=0,host_io_valid=0,host_io_write=0;
 logic [2:0] host_cmd=0;logic [15:0] host_wdata=0;logic [31:0] host_id=0;
 wire armed,fenced,req_valid,arm_ready,echo_ready,echo_active,host_cmd_ready,host_io_ready,host_rvalid,host_rejected;
 wire [2:0] mailbox_state;wire [15:0] host_rdata,req_owner;logic host_result_valid=0;logic [15:0] host_result_data=0;
 wire [31:0] req_id;wire [63:0] req_boot,req_lease;wire [8:0] cpu_words,host_words;
 wire echo_scope,service_active;
 wire [2:0] scope;wire [31:0] witness_id,delivered_id,version;
 wire [15:0] witness_session,witness_freeze,witness_offset,witness_count,witness_total;
 wire [7:0] witness_profile;
 wire witness_receiving,witness_verified,witness_exclusive,witness_scrubbed,old_bank,current_bank;wire [7:0] witness_mode;wire [31:0] candidate_crc;

 atlas_native_office_open_scope #(.ENTRY_PC(O_INNER_ENTRY),.DONE_PC(O_INNER_DONE),.STOP_PC(O_STOP),.TX_START(O_TX_START),.TX_END(O_TX_END),
   .FAIL_PC(O_FAIL),.ECHO_START(O_ECHO_START),.ECHO_END(O_ECHO_END),.STAGE_READY(O_STAGE_READY),.STAGE_WRITE(O_STAGE_WRITE),
   .CRC_OK(O_CRC_OK),.SCRUB_WORD(O_SCRUB_READ),.SCRUB_DONE(O_SCRUB_END),.OVERLAY_PAGE(2),.OUTER_ENTRY_PC(O_ENTRY),.OUTER_DONE_PC(O_DONE),.OUTER_STOP_PC(O_GATE_STOP),.COUNT_ADDR(O_COUNT_ADDR)) witness(
   .clk(clk),.reset(capreset),.cpu_rst(rst),.rom_trusted(image_ready&&published_pages==8&&!store_fault&&!selector_fault&&CONTINUOUS_OPEN),.hack_plus(1'b1),.code_protected(1'b1),.owner_live(ram[3610]==OWNER&&ram[3611]==OWNER),.grant_active(echo_active&&(!AON1||aon_receiver_live)),.irq_context(irq_context),
   .expected_owner(OWNER),.expected_profile(expected_profile),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.bank_owned(gpu.aperture),
   .cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),.cpu_pc(pc),.rom_page(sel),.bank_accept(retire&&gpu.aperture&&(we||ri)),.bank_write(we),.bank_addr(gpu.word_addr[25:0]),
   .mailbox_armed(armed),.mailbox_fenced(fenced),.witness_drained(ow_c_drained),.mailbox_submit_accepted(fileport.allowed_cmd&&dout==2&&mailbox_state==1&&cpu_words==282),
   .mailbox_ack_accepted(fileport.allowed_cmd&&dout==3&&mailbox_state==5&&cpu_words==62),
   .mailbox_state(mailbox_state),.mailbox_words(cpu_words),.mailbox_request_id(req_id),
   .echo_scope(echo_scope),.service_active(service_active),.scope(scope),.witness_request_id(witness_id),.delivered_request_id(delivered_id),.native_version(version),.candidate_crc(candidate_crc),
   .native_session(witness_session),.freeze_epoch(witness_freeze),.profile(witness_profile),.mode(witness_mode),.old_bank(old_bank),.current_bank(current_bank),
   .offset(witness_offset),.count(witness_count),.total(witness_total),.receiving(witness_receiving),.crc_verified(witness_verified),.exclusive(witness_exclusive),.scrubbed(witness_scrubbed));
 atlas_file_guest_mmio fileport(.clk(clk),.rst(capreset),.cpu_rst(rst),.hack_plus(1'b1),
 .service_active(service_active),.irq_context(irq_context),.cpu_select(file_select),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_wdata(dout),.cpu_rdata(file_data),
 .trusted_live(1'b1),.trusted_arm_valid(arm),.trusted_recovered(1'b1),.trusted_boot(BOOT),.trusted_lease(LEASE),.trusted_owner(OWNER),.trusted_revoke(revoke),.trusted_arm_ready(arm_ready),
 .armed(armed),.state_code(mailbox_state),.fenced(fenced),.req_valid(req_valid),.req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),.cpu_words(cpu_words),
 .host_cmd_valid(host_cmd_valid),.host_cmd(host_cmd),.host_boot(BOOT),.host_lease(LEASE),.host_id(host_id),.host_cmd_ready(host_cmd_ready),
 .host_io_valid(host_io_valid),.host_io_write(host_io_write),.host_wdata(host_wdata),.host_io_ready(host_io_ready),.host_rvalid(host_rvalid),.host_rdata(host_rdata),.host_rejected(host_rejected),.host_words(host_words));
 atlas_file_grant_echo echo(.clk(clk),.rst(capreset),.cpu_rst(rst),.live(1'b1),.armed(armed),.fenced(fenced),.install(install),
 .transport_boot(req_boot),.transport_lease(req_lease),.transport_owner(req_owner),.offer_boot(BOOT),.offer_lease(LEASE),.offer_owner(OWNER),.offer_epoch(EPOCH),
 .hack_plus(1'b1),.native_scope(echo_scope),.irq_context(irq_context),.cpu_select(echo_select),.cpu_read_intent(ri),.cpu_write_intent(wi),.cpu_offset(addr[2:0]),.cpu_rdata(echo_data),.install_ready(echo_ready),.active(echo_active));
 // HPS-side observation is a separate clock domain. Relative word
 // window only; tags come from the independently observed mailbox.

 logic h_access=1,h_live_open=0;logic [63:0] h_boot=0,h_lease=0;
 logic [15:0] h_owner=0;logic [31:0] h_id=0,h_epoch=0;
 logic [4:0] ow_avs_address=0;logic ow_avs_read=0,ow_avs_write=0;
 logic [31:0] ow_avs_writedata=0,aow_readback=0;wire [31:0] ow_avs_readdata;wire ow_avs_waitrequest,ow_h_drained,ow_c_drained,ow_h_fresh,ow_c_fresh;
 atlas_native_office_open_witness_window aow_window(
  .h_clk(h_clk),.c_clk(clk),.reset(capreset),.h_access(h_access),.h_grant_live(h_live_open),
  .h_boot(h_boot),.h_lease(h_lease),.h_owner(h_owner),.h_request_id(h_id),.h_epoch(h_epoch),
  .avs_address(ow_avs_address),.avs_read(ow_avs_read),.avs_write(ow_avs_write),.avs_byteenable(4'hf),.avs_writedata(ow_avs_writedata),
  .avs_readdata(ow_avs_readdata),.avs_waitrequest(ow_avs_waitrequest),.h_drained(ow_h_drained),.c_drained(ow_c_drained),.h_nonce_fresh(ow_h_fresh),.c_nonce_fresh(ow_c_fresh),
  .c_grant_live(echo_active),.c_mailbox_armed(armed),.c_mailbox_fenced(fenced),.c_boot(req_boot),.c_lease(req_lease),.c_owner(req_owner),
  .c_request_id(req_id),.c_witness_request_id(witness_id),.c_version(version),.c_delivered_id(delivered_id),.c_epoch(EPOCH),
  .c_state(mailbox_state),.c_scope(scope),.c_profile(witness_profile),.c_flags({4'd0,current_bank,old_bank,witness_mode[1:0]}),
  .c_session(witness_session),.c_freeze(witness_freeze),.c_total(witness_total),.c_offset(witness_offset),.c_count(witness_count),
  .c_receiving(witness_receiving),.c_verified(witness_verified),.c_exclusive(witness_exclusive),.c_scrubbed(witness_scrubbed),.c_candidate_crc(candidate_crc));

 wire [15:0] local_data=addr<16384 ? ram[addr]:addr==24576 ? key:addr==25760 ? selector_rdata:
    (AON1&&addr==26345)?aon_data:(AON1&&addr==26346)?aon_actor_data:file_select?file_data:echo_select?echo_data:(addr>=BASE&&addr<BASE+4)?window_rdata:(addr>=BASE+4&&addr<BASE+9)?hot_rdata:video_mapped ? video_rdata:addr==16'h6481 ? 16'd1:16'd0;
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
 // The dispatcher offer is a CPU-domain trusted test input, not guest RAM,
 // fabricated legacy owner state, or a production HPS CDC. Its expected
 // identity comes independently from the retired rearm/native RAM.
 logic aon_offer=0,aon_dispatch_selected=0;
 logic [225:0] aon_offer_ctx=0;logic [127:0] aon_offer_grant=0;
 wire aon_ready,aon_accepted,aon_permit,aon_entry,aon_active,aon_fault,aon_revoke;
 wire [15:0] aon_data,aon_actor_data;wire aon_actor_read,aon_receiver_live;
 int aon_entries=0,aon_reads=0;
 wire aon_closed=aor_closed&&aor_cd&&aor_close_sync[1]&&!notice_live&&!choice_pending;
 wire aon_rearmed=rearms!=0&&!rearm_busy&&aon_closed;
 wire [225:0] aon_live_ctx={64'(BOOT_EPOCH),64'd88,ram[3610],expected_profile,ram[2805][7:0],ram[2806][0],1'b0,supervisor.serial_high,supervisor.ticket_high};
 wire [127:0] aon_live_grant={req_lease,EPOCH,32'(open_version)};
 wire [225:0] aon_delivery_ctx={req_boot,64'd88,req_owner,witness_profile,witness_mode,old_bank,1'b0,supervisor.serial_high,supervisor.ticket_high};
 wire [127:0] aon_delivery_grant={req_lease,EPOCH,version};
 wire aon_grant=(!OFFER_CDC||!offer_c_revoke)&&armed&&!fenced&&echo_active&&req_boot==BOOT_EPOCH&&req_owner==ram[3610]&&ram[3610]==ram[3611];
 // Source-only HPS offer transport. Its HPS input is the exact typed
 // proof returned by successful C selection, not native guest data.
 logic offer_h_live=0,offer_h_valid=0,offer_h_take=0;
 // These are HPS-side typed fields from the actual C exported proof;
 // never substituted from the CPU-side independent observed grant.
 logic offer_meta_valid=0;logic [63:0] offer_boot,offer_generation,offer_lease;logic [31:0] offer_epoch;
 logic [31:0] offer_h_nonce=0;
 wire offer_h_ready,offer_h_denied,offer_h_rsp,offer_h_ok,offer_h_drained,offer_c_drained,offer_joint,offer_h_fault,offer_c_fault,offer_c_revoke;
 wire [31:0] offer_h_echo;
 wire offer_c_valid;
 wire [225:0] offer_c_context;
 wire [127:0] offer_c_grant;
 logic offer_selected_latched=0;
 logic [3:0] offer_addr=0;logic offer_rd=0,offer_wr=0;logic [31:0] offer_wdata=0;wire [31:0] offer_rdata;wire offer_wait;
 generate if(OFFER_WINDOW)begin:window_offer
 atlas_office_open_offer_window win(
   .h_clk(h_clk),.c_clk(clk),.reset(capreset),.h_access(offer_h_live),.h_live(offer_h_live),
   .h_context(aon_offer_ctx),.h_grant(aon_offer_grant),
   .avs_address(offer_addr),.avs_read(offer_rd),.avs_write(offer_wr),.avs_byteenable(4'hf),.avs_writedata(offer_wdata),
   .avs_readdata(offer_rdata),.avs_waitrequest(offer_wait),
   .h_drained(offer_h_drained),.c_drained(offer_c_drained),.h_joint_drained(offer_joint),.h_fenced(offer_h_fault),
   .c_fenced(offer_c_fault),.c_revoke(offer_c_revoke),
   .c_live(aon_rearmed&&gate_free&&aon_grant),.c_context(aon_live_ctx),.c_grant(aon_live_grant),
   .c_scheduler_ready(aon_ready),.c_scheduler_accepted(aon_accepted),
   .c_offer_valid(offer_c_valid),.c_offer_context(offer_c_context),.c_offer_grant(offer_c_grant));
 end else begin:direct_offer
 atlas_office_open_offer_cdc offer_bridge(
   .h_clk(h_clk),.c_clk(clk),.reset(capreset),.h_live(OFFER_CDC&&offer_h_live),
   .h_context(aon_offer_ctx),.h_grant(aon_offer_grant),.h_req_valid(offer_h_valid),.h_req_ready(offer_h_ready),.h_req_denied(offer_h_denied),
   .h_nonce(offer_h_nonce),.h_rsp_valid(offer_h_rsp),.h_rsp_ok(offer_h_ok),.h_rsp_ready(offer_h_take),.h_rsp_nonce(offer_h_echo),
   .h_drained(offer_h_drained),.c_drained(offer_c_drained),.h_joint_drained(offer_joint),.h_fenced(offer_h_fault),.c_fenced(offer_c_fault),.c_revoke(offer_c_revoke),
   .c_live(aon_rearmed&&gate_free&&aon_grant),.c_context(aon_live_ctx),.c_grant(aon_live_grant),
   .c_scheduler_ready(aon_ready),.c_scheduler_accepted(aon_accepted),
   .c_offer_valid(offer_c_valid),.c_offer_context(offer_c_context),.c_offer_grant(offer_c_grant));
 end endgenerate
 always_ff @(posedge clk)begin
   if(capreset||!OFFER_CDC||offer_c_revoke||!aon_grant)offer_selected_latched<=0;
   else if(offer_c_valid)offer_selected_latched<=1;
 end
 atlas_office_open_scheduler #(.READ_PC(AOL_READ_PC),.ENTRY_PC(O_ENTRY),.BASE(26345),.ACTOR_BASE(AON1?26346:-1),.ACTOR_ENTRY_PC(ACTOR_ENTRY_PC),.ACTOR_RETURN_PC(ACTOR_RETURN_PC)) aon(
   .clk(clk),.reset(capreset),.core_live(AON1&&image_ready&&!store_fault&&!selector_fault&&app_live),
   .post_rearmed(aon_rearmed),.gate_free(gate_free),.result_closed(aon_closed),
   .grant_live(aon_grant),.dispatch_selected(OFFER_CDC?(offer_c_valid||offer_selected_latched):aon_dispatch_selected),.live_context(aon_live_ctx),.live_grant(aon_live_grant),
   .offer_valid(OFFER_CDC?offer_c_valid:aon_offer),.offer_context(OFFER_CDC?offer_c_context:aon_offer_ctx),.offer_grant(OFFER_CDC?offer_c_grant:aon_offer_grant),.offer_ready(aon_ready),.offer_accepted(aon_accepted),
   .cpu_retire(retire),.cpu_ri(ri),.cpu_wi(wi),.irq_context(irq_context),.cpu_pc(pc),.cpu_page(sel),.cpu_addr(addr),.cpu_rdata(aon_data),
   .entry_permit(aon_permit),.entry_accepted(aon_entry),.operation_active(aon_active),.actor_rdata(aon_actor_data),.actor_read(aon_actor_read),.receiver_live(aon_receiver_live),
   .delivered(scope==3&&gate_free),.delivery_context(aon_delivery_ctx),.delivery_grant(aon_delivery_grant),
   .withdrawn(!armed&&!echo_active),.drained(ow_h_drained&&ow_c_drained),.fault(aon_fault),.revoke_request(aon_revoke));
 always @(posedge clk) if(AON1&&!capreset)begin
   if(aon_permit)aon_entries<=aon_entries+1;
   if(aon_actor_read)aon_reads<=aon_reads+1;
   if(retire&&pc==O_ENTRY)ck(aon_permit,"ordinary scheduler independently permitted actual cold entry");
   if(aon_fault)$fatal(1,"AON scheduler fenced unexpectedly");
 end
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
 function automatic bit mutable_open_ram(input integer a);
  integer words;
  begin words=(expected_profile==1?130:expected_profile==2?143:149);
   mutable_open_ram=(a>=3732&&a<3830&&O_SCRATCH_MASK[a-3732])||
    (a>=3764&&a<=3766)||(a>=3523&&a<=3526)||a==9998||a==21||a==22||a==155||
    (a>=2800&&a<2917)||(a>=256&&a<256+words)||(a>=4096&&a<4378)||
    (a>=4380&&a<4442)||(a>=4500&&a<4520)||(a>=5500&&a<5649);
  end
 endfunction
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
  if(open_running&&!open_delivered&&retire&&((sel==2&&(pc==O_FAIL||pc==O_STOP))||pc==O_GATE_STOP))
    $fatal(1,"cold gate fail pc=%d page=%d A=%h D=%h scope=%d bad=%b gate=%d owner=%d version=%d",pc,sel,dut.reg_a,dut.reg_d,scope,witness.bad,ram[3526],ram[3610],ram[3764]);
  if(we&&addr<16384)begin
   if(open_running&&!open_delivered)ck(mutable_open_ram(addr),"only cold native RAM write scope");
   if(addr>=3616&&addr<3720&&sel==5)begin
    ck(addr==3616+stores&&dout==page[stores],"exact native store");stores<=stores+1;ram[addr]<=dout;
   end else ram[addr]<=dout;
  end else if(we)ck(addr==BASE+1||addr==BASE+3||addr==25760||video_mapped||(open_running&&!open_delivered&&file_select),"no unexpected/file MMIO write");
  if(ri&&!we&&addr>=16384)ck(addr==24576||addr==25760||(addr>=BASE&&addr<BASE+9)||video_mapped||addr==16'h6481||addr==16'h6486||addr==25667||(AON1&&addr==26345)||(AON1&&addr==26346&&aon_actor_read)||(open_running&&(file_select||echo_select))||(open_running&&!open_delivered&&addr==25098),"no unexpected/file MMIO read");
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||
   !$value$plusargs("va=%s",video_a)||!$value$plusargs("vb=%s",video_b)||!$value$plusargs("banks=%s",bank_file)||!$value$plusargs("tile=%s",tile_file)||
   !$value$plusargs("app=%s",expected_app)||!$value$plusargs("open0=%s",expected_open0)||!$value$plusargs("open1=%s",expected_open1)||
   !$value$plusargs("save0=%s",expected_save0)||!$value$plusargs("save1=%s",expected_save1))$fatal;
  $readmemh(romfile,rom);$readmemh(video_a,gpu.surface_a);$readmemh(video_b,gpu.surface_b);$readmemh(bank_file,gpu.banks);$readmemh(bank_file,original_banks);
  $readmemh(tile_file,gpu.tile);$readmemh(expected_app,oracle_app);$readmemh(expected_open0,oracle_open0);$readmemh(expected_open1,oracle_open1);
  $readmemh(expected_save0,oracle_save0);$readmemh(expected_save1,oracle_save1);
  if(CONTINUOUS_OPEN)begin
   if(!$value$plusargs("open_expected=%s",open_expected_file)||!$value$plusargs("open_pixels=%s",open_pixel_file))$fatal;
   $readmemh(open_expected_file,open_expected);$readmemh(open_pixel_file,open_pixels);
  end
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
  force dut.reg_pc=15'(POLL_PC);tick;release dut.reg_pc;tick;ck(pc==POLL_PC&&sel==0,"ordinary KEY_POLL fixture");frame_check(0);
  rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  while(rc==5)begin
   @(negedge h_clk);#0.1;val=0;
   open_event=0;aow_readback=0;
   case(op)
    // Direct-port transport operations are fixture-only; no production host map.
    40:begin tick;ck(CONTINUOUS_OPEN&&!run_cpu,"isolated file arm");BOOT=a;LEASE=b;OWNER=c[15:0];#0.1;ck(arm_ready,"fresh file grant");arm=1;tick;arm=0;end
    44:begin tick;ck(a==BOOT&&b==LEASE&&c==req_id,"exact file transport tag");host_id=c;tick;end
    45:begin tick;host_cmd=a;host_cmd_valid=1;#0.1;ck(host_cmd_ready,"host command acceptance");tick;host_cmd_valid=0;ck(!host_rejected,"host command accepted");end
    46:begin tick;host_io_write=0;host_io_valid=1;#0.1;ck(host_io_ready,"host read");tick;host_io_valid=0;host_result_valid=host_rvalid;host_result_data=host_rdata;end
    47:begin tick;host_io_write=1;host_io_valid=1;host_wdata=a;#0.1;ck(host_io_ready,"host write");tick;host_io_valid=0;end
    48:begin tick;revoke=1;tick;revoke=0;end
    50:begin tick;@(negedge h_clk);h_boot=req_boot;h_lease=req_lease;h_owner=req_owner;h_id=req_id;h_live_open=armed&&!fenced;h_epoch=EPOCH;end
    54:begin
      ck(open_running&&!open_delivered&&!run_cpu,"advance same CPU cold gate");
      run_cpu=1;k=0;tick;
      while(open_event==0&&k<4000000)begin
       if(req_valid)begin tick;run_cpu=0;open_event=1;open_frames++;end
       else if(scope==4&&!drain_reported)begin drain_reported=1;run_cpu=0;open_event=2;end
       else if(pc==O_DONE&&sel==0)begin
        k=0;while(scope!=3&&k<30)begin tick;k++;end
        ck(scope==3&&ram[2806]==1-open_bank&&ram[155]==13&&gate_free&&dut.reg_d==1&&delivered_id==6*(completed_opens+1)&&mailbox_state==0&&open_frames==6,"actual native delivery");
        ck(gpu.bank==initial_bank,"data bank restored");run_cpu=0;open_event=3;open_delivered=1;
        for(i=0;i<28672;i++)ck(gpu.banks[i]===open_expected[i],"exact imported state/frame, old bank and fonts preserved");
        for(i=5500;i<5649;i++)ck(ram[i]==0,"exact source scrub");
        for(i=4096;i<4378;i++)ck(ram[i]==0,"exact request scrub");
        for(i=4380;i<4442;i++)ck(ram[i]==0,"exact reply scrub");
        for(i=3732;i<3830;i++)if(O_SCRATCH_MASK[i-3732])ck(ram[i]==0,"exact scratch scrub");
        for(i=0;i<16384;i++)if(!mutable_open_ram(i))ck(ram[i]===pre_open_ram[i],"non-stage RAM preserved");
        ck(ram[3764]==open_version&&ram[3765]==0&&ram[3766]==OWNER,"persistent version increment");
       end else begin tick;k++;end
      end
      ck(open_event!=0&&!witness.bad,"bounded native OPEN");
    end
    55:begin tick;EPOCH=a;#0.1;ck(echo_ready,"fresh echo");install=1;tick;install=0;ck(echo_active,"installed echo");end
    56:begin ow_avs_address=a;ow_avs_read=1;#0.1;aow_readback=ow_avs_readdata;ck(!ow_avs_waitrequest,"AOW bounded read");end
    57:begin ow_avs_address=a;ow_avs_writedata=b;ow_avs_write=1;#0.1;ck(!ow_avs_waitrequest,"AOW bounded write");end
    59:begin tick;aow_readback={26'd0,!witness.started,(ow_h_fresh&&ow_c_fresh),(!echo_active&&!armed),ow_c_drained,ow_h_drained,1'b1};end
    60:begin
      ck(CONTINUOUS_OPEN&&!run_cpu&&!open_running&&!open_delivered&&sel==0&&pc==POLL_PC&&ram[155]==14&&gate_free&&
         !rearm_busy&&!notice_live&&!choice_pending&&aor_closed&&aor_cd&&rearms==a&&supervisor.serial_high==a&&supervisor.ticket_high==b&&
         req_boot==BOOT_EPOCH&&req_owner==expected_owner&&armed&&echo_active&&ow_h_drained&&ow_c_drained,"exact read-only job after actual dialog");
      ck(ram[3521]==0&&ram[3527]==0&&ram[3528]==0&&ram[3529]==0&&ram[3254]==0,"no stale native file grant");
      open_bank=ram[2806];open_version=ram[3764]+1;initial_bank=gpu.bank;
      if(AON1)begin
        // Host fixture forwards the actual successful C dispatch identity.
        // The independent controller sees real retired rearm and bound
        // transport/echo, and the CPU stays in normal KEY_POLL.
        ck(ram[3341]==0&&d==open_version&&aon_ready,"no legacy mount or grant, exact next version");
        if(OFFER_CDC)begin
          ck(offer_meta_valid,"C-exported full-width HPS identity supplied once");offer_meta_valid=0;
          aon_offer_ctx={offer_boot,offer_generation,c[15:0],c[23:16],c[31:24],c[32],c[33],a[31:0],b[31:0]};
          aon_offer_grant={offer_lease,offer_epoch,d[31:0]};
        end else begin
          aon_offer_ctx={64'(BOOT_EPOCH),64'd88,c[15:0],c[23:16],c[31:24],c[32],c[33],a[31:0],b[31:0]};
          aon_offer_grant={req_lease,EPOCH,d[31:0]};
        end
        if(OFFER_WINDOW)begin
          // Independent HPS observation; staged data will come from the actual C bus writer.
          offer_h_live=1;k=0;while(!offer_joint&&k<1000)begin @(negedge h_clk);#0.1;k++;end
          ck(k<1000&&offer_joint&&!offer_h_fault,"relative offer window drains before C selection");
        end else if(OFFER_CDC)begin
          // Same exact C-selected identity goes from the HPS clock
          // through real bundled-data CDC; CPU stays held at KEY_POLL.
          offer_h_live=1;offer_h_nonce=1;
          if($test$plusargs("wrong_offer"))aon_offer_ctx[82]=~aon_offer_ctx[82];
          k=0;while(!offer_h_ready&&k<1000)begin @(negedge h_clk);#0.1;k++;end
          ck(k<1000&&offer_h_ready&&offer_joint,"fresh selected offer CDC");
          offer_h_valid=1;@(negedge h_clk);#0.1;offer_h_valid=0;
          k=0;while(!offer_h_rsp&&k<1000)begin @(negedge h_clk);#0.1;k++;end
          ck(k<1000&&offer_h_rsp&&offer_h_echo==1,"bounded exact offer reply");
          if($test$plusargs("wrong_offer"))begin
            ck(!offer_h_ok&&offer_h_fault&&!aon_active&&!offer_selected_latched,"wrong offer cannot reach actor");
          end else ck(offer_h_ok&&!offer_h_fault&&!aon_fault&&!aon_active&&pc==POLL_PC&&offer_selected_latched,"qualified crossed offer without forcing PC");
          offer_h_take=1;@(negedge h_clk);#0.1;offer_h_take=0;
          k=0;while(!offer_joint&&k<1000)begin @(negedge h_clk);#0.1;k++;end
          ck(k<1000&&offer_joint,"actual selected offer CDC jointly drained");
        end else begin
          aon_dispatch_selected=1;tick;aon_offer=1;tick;aon_offer=0;
          ck(aon_accepted&&!aon_fault&&!aon_active&&pc==POLL_PC,"qualified offer without forcing PC");
        end
      end else begin
        // Earlier explicit legacy grant fixture, preserved unchanged.
        ram[3521]=2;ram[3527]=OWNER;ram[3529]=ram[2805];ram[3254]=1;ram[3341]=1;
        force dut.reg_pc=15'(O_ENTRY);tick;release dut.reg_pc;tick;
        ck(pc==O_ENTRY&&sel==0,"explicit one-shot cold PC fixture");
      end
      for(i=0;i<16384;i++)pre_open_ram[i]=ram[i];
      if(OFFER_WINDOW)val=open_version;
      else if(OFFER_CDC&&$test$plusargs("wrong_offer"))begin
        ck(!offer_h_ok&&offer_h_fault&&!aon_active&&aon_entries==0,"C-selected job offer refused");val=0;
      end else begin open_running=1;val=open_version;end
    end
    61:begin
      ck(open_delivered&&!armed&&!echo_active&&gate_free&&ram[155]==13&&ow_h_drained&&ow_c_drained,"withdrawn delivered OPEN before redraw");
      k=0;while(witness.started&&k<100)begin tick;k++;end ck(!witness.started,"witness drained");
      // Withdrawal of the explicit grant fixture, not a guest RAM action.
      if(AON1)begin
        ck(ram[3521]==0&&ram[3527]==0&&ram[3528]==0&&ram[3529]==0&&ram[3254]==0&&ram[3341]==0,"native actor never created legacy grant");
        ck(aon_entries==completed_opens+1&&aon_reads==2*(completed_opens+1)&&!aon_fault&&aon_ready&&!aon_active,"exact two actor reads and joint withdrawal after single scheduler entry");
        aon_dispatch_selected=0;offer_h_live=0;
      end else begin ram[3521]=0;ram[3527]=0;ram[3529]=0;ram[3254]=0;ram[3341]=0;end
      open_running=0;run_cpu=1;k=0;tick;tick;while(!(sel==0&&pc==POLL_PC&&ram[155]==14)&&k<3000000)begin tick;k++;end
      ck(k<3000000&&video_mode&&video_front<2&&ram[155]==14&&gate_free,"actual ordinary restored GUI");
      run_cpu=0;tick;
      for(i=0;i<SPAN;i++)ck((video_front==0?gpu.surface_a[i]:gpu.surface_b[i])===open_pixels[i],"pixel exact imported app frame");
      for(i=0;i<28672;i++)ck(gpu.banks[i]===open_expected[i],"ordinary redraw retains exact imported banks");
      val=1;
    end
    64:begin
      ck(OFFER_CDC&&!run_cpu&&pc==POLL_PC&&!offer_meta_valid&&!open_running&&!aon_active&&d[63:32]==0,"typed host offer metadata fixture");
      offer_boot=a;offer_generation=b;offer_lease=c;offer_epoch=d[31:0];offer_meta_valid=1;val=1;
    end
    65:begin
      ck(OFFER_WINDOW&&offer_joint&&!offer_h_fault&&!aon_fault&&offer_selected_latched&&!aon_active&&pc==POLL_PC&&!run_cpu,"actual selected register offer accepted and jointly drained");
      open_running=1;val=open_version;
    end
    66:begin ck(OFFER_WINDOW&&a<16,"relative selected offer read");offer_addr=a;offer_rd=1;#0.1;val=offer_rdata;ck(!offer_wait,"bounded selected offer read");end
    67:begin ck(OFFER_WINDOW&&a<16,"relative selected offer write");offer_addr=a;offer_wr=1;offer_wdata=b;#0.1;ck(!offer_wait,"bounded selected offer write");end
    69:begin
      // No DUT state reset or payload preload. Only independent expected
      // scoreboards are advanced from the already verified first import.
      ck(REPEAT_OPEN&&completed_opens==0&&open_delivered&&!run_cpu&&!open_running&&pc==POLL_PC&&sel==0&&gate_free&&ram[155]==14&&!armed&&!echo_active&&aon_ready&&offer_joint&&!offer_h_fault&&aon_reads==2&&aon_entries==1&&ow_h_drained&&ow_c_drained&&!witness.started,"first actual OPEN jointly closed before next user dialog");
      for(i=0;i<28672;i++)original_banks[i]=open_expected[i];
      for(i=0;i<SPAN;i++)oracle_app[i]=open_pixels[i];
      if(!$value$plusargs("open_expected2=%s",open_expected2_file)||!$value$plusargs("open_pixels2=%s",open_pixel2_file))$fatal;
      $readmemh(open_expected2_file,open_expected);$readmemh(open_pixel2_file,open_pixels);
      expected_bank=ram[2806][0];completed_opens=1;open_frames=0;open_delivered=0;drain_reported=0;val=1;
    end
    68:begin
      ck(OFFER_WINDOW&&$test$plusargs("wrong_offer")&&!armed&&!echo_active&&!aon_active&&!open_running&&aon_entries==0&&aon_reads==0&&mailbox_state==0&&req_id==0&&gate_free&&ram[155]==14,"invalid staged offer withdrew grant before any AFSB");
      offer_h_live=0;k=0;while(!offer_joint&&k<1000)begin @(negedge h_clk);#0.1;k++;end
      ck(k<1000&&offer_joint&&offer_h_fault&&!offer_selected_latched,"withdrawn staging cleared and fenced");
      run_cpu=1;k=0;tick;tick;while(!(sel==0&&pc==POLL_PC)&&k<40000)begin tick;k++;end
      ck(k<40000&&pc==POLL_PC&&aon_entries==0&&aon_reads==0&&req_id==0&&gate_free&&ram[155]==14,"ordinary app usable after malformed staged offer");
      run_cpu=0;tick;frame_check(0);assert_banks;
      for(i=0;i<16384;i++)if((i>=3521&&i<=3529)||(i>=3764&&i<=3766)||(i>=5500&&i<5649))ck(ram[i]===pre_open_ram[i],"staged denial untouched native grant/version/payload");
      val=1;
    end
    63:begin
      ck(OFFER_CDC&&$test$plusargs("wrong_offer")&&!armed&&!echo_active&&offer_c_revoke&&offer_joint&&!aon_active&&!open_running&&aon_entries==0&&aon_reads==0&&mailbox_state==0&&req_id==0&&gate_free&&ram[155]==14,"refused offer withdrawn without AFSB");
      run_cpu=1;k=0;tick;tick;while(!(sel==0&&pc==POLL_PC)&&k<40000)begin tick;k++;end
      ck(k<40000&&pc==POLL_PC&&aon_entries==0&&aon_reads==0&&req_id==0&&gate_free&&ram[155]==14,"ordinary app remains usable after denied offer");
      run_cpu=0;tick;frame_check(0);assert_banks;
      for(i=0;i<16384;i++)if(i!=21&&i!=22&&i!=23&&i!=24&&i!=25&&i!=26&&i!=156)begin
        // Exact unmodified native app/grant/state outside normal key service.
        if((i>=3521&&i<=3529)||(i>=3764&&i<=3766)||(i>=5500&&i<5649))ck(ram[i]===pre_open_ram[i],"denial never touched native grant/version/payload");
      end
      val=1;
    end
    62:begin ck(CONTINUOUS_OPEN&&!run_cpu&&sel==0&&pc==POLL_PC&&ram[155]==14&&gate_free&&armed&&!fenced&&mailbox_state==0&&req_boot==BOOT_EPOCH&&req_lease==64'(completed_opens+1)&&req_owner==expected_owner,"actual next native version and bound grant");val=ram[3764]+1;end
    0:begin avs_address=a;avs_read=1;#0.1;val=avs_readdata;end
    1:begin avs_address=a;avs_write=1;avs_writedata=b;end
    2:begin aoi_addr=a;aoi_read=1;#0.1;val=aoi_out;end
    3:begin aoi_addr=a;aoi_write=1;aoi_data=b;end
    8:val={28'd0,aoi_cf,aoi_hf,aoi_cd,aoi_hd};
    9:val={24'd0,(state_code==5||state_code==6),cpu_verified_bit,capture_verified,stage_fault||revoked,fresh,h_fresh,drained,h_drained};
    10:begin
     sv=a;stores=0;reads=0;acks=0;ck(pc==POLL_PC&&sel==0&&gate_free&&!notice_live&&!rearm_busy,"new ordinary scheduler event");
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
     key=0;run_cpu=1;k=0;while(!(sel==0&&pc==POLL_PC&&gate_free&&native_clean_latched)&&k<40000)begin tick;k++;end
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
     run_cpu=1;k=0;tick;tick;while(!(sel==0&&pc==POLL_PC&&ram[155]==14)&&k<3000000)begin tick;k++;end
     ck(k<3000000&&sel==0&&pc==POLL_PC&&ram[155]==14&&gate_free,"actual app redraw");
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
     ck(RESULT_CDC&&!run_cpu&&sel==0&&pc==POLL_PC&&ram[155]==14&&!rearm_busy&&!notice_live&&!choice_pending&&
       gate_free&&aor_closed&&aor_cd&&aor_close_sync[1]&&rearms==a&&supervisor.serial_high==a&&supervisor.ticket_high==b&&
       ram[3610]==c[15:0]&&expected_profile==c[23:16]&&ram[2805]==c[31:24]&&ram[2806]==c[32]&&!c[33],
       "exact actual post-rearm OPEN identity and result closure");val=1;
    end
    25:begin ck(a<104&&!confirm_sync[1]&&!stores,"independent expected page scoreboard only");page[a]=b;end
    12:val=checks;
    13:val=retired;
    default:$fatal(1,"unknown fixture command");
   endcase
   @(posedge h_clk);#0.1;
   if(op>=40&&op<=59)$display("R %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",
    mailbox_state,armed,fenced,req_valid,req_id,req_boot,req_lease,req_owner,1'b0,host_rejected,1'b0,16'd0,(op==46&&host_result_valid),(op==46?host_result_data:16'd0),cpu_words,host_words,arm_ready,
    scope,open_event,pc,clocks,checks,version,witness_session,witness_freeze,witness_profile,{4'd0,current_bank,old_bank,witness_mode[1:0]},witness_offset,witness_count,witness_total,
    witness_receiving,witness_verified,witness_exclusive,witness_scrubbed,witness_id,delivered_id,(op==56||op==57||op==59?aow_readback:candidate_crc),0,0);
   else $display("R %h %h %h",val,h_drained,drained);$fflush();
   avs_read=0;avs_write=0;avs_byteenable=15;aoi_read=0;aoi_write=0;aor_read=0;aor_write=0;ow_avs_read=0;ow_avs_write=0;offer_rd=0;offer_wr=0;
   rc=$fscanf(32'h80000000,"%h %h %h %h %h",op,a,b,c,d);
  end
  $fclose(f);$finish;
 end
endmodule
