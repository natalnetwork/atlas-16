// AFSB: source-only full-frame HPS window. Control CDC uses the
// exact frozen DOS2n command/response protocol; packed payload uses
// two phase-exclusive dual-clock RAMs instead of per-word CDC.
// Separate CPU/HPS clocks, coordinated reset, bundled data CDC.
// Not a physical address allocation, Qsys component or owner authority.
module atlas_file_hps_bulk_bridge #(
 parameter bit WITNESS_SNAP=1'b0 // opt-in ADW1 integration only
)(
 input logic h_clk,cpu_clk,reset,h_access,cpu_reset,
 input logic owner_live,owner_recovered,
 input logic [63:0] owner_boot,owner_lease,
 input logic [15:0] owner_id,
 input logic [7:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output logic avs_waitrequest,
 input logic cpu_cmd_valid,
 input logic [2:0] cpu_cmd,
 input logic cpu_io_valid,cpu_io_write,
 input logic [15:0] cpu_wdata,
 output logic cpu_io_ready,cpu_rvalid,
 output logic [15:0] cpu_rdata,
 output logic cpu_rejected,
 output logic [8:0] cpu_words,
 output logic armed,guest_live,
 output logic [2:0] state_code,
 output logic fenced,req_valid,
 output logic [63:0] req_boot,req_lease,
 output logic [15:0] req_owner,
 output logic [31:0] req_id,
 // Host-clock witness: same STOP/drained condition as status bit 6.
 output wire host_quiescent,
 // HPS-clock coherent acknowledged SNAP context, only for WNS1.
 output wire host_witness_live,
 output wire [63:0] host_witness_boot,host_witness_lease,
 output wire [15:0] host_witness_owner,
 output wire [31:0] host_witness_id
);
 localparam logic [31:0] CAP=32'h41465342,GO=32'h474f2121,CLR=32'h434c5221;
 // "AFSB" relative candidate marker. Distinct from guest file aperture.
 localparam logic [2:0] SNAP=0,ARM=1,CLAIM=2,READ=3,RBEGIN=4,WRITE=5,PUBLISH=6,REVOKE=7;
 (* async_reg = "true" *) logic [1:0] h_release,d_release;
 wire h_up=h_release[1]&&!reset,d_up=d_release[1]&&!reset;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;else h_release<={h_release[0],1'b1};
 end
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)d_release<=0;else d_release<={d_release[0],1'b1};
 end
 logic stop_req;
 wire stop_effective=stop_req||!h_access||!h_up;
 (* async_reg = "true" *) logic [1:0] stop_sync,stop_return,d_drain_return;
 wire d_stop=stop_sync[1]||!d_up;
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)stop_sync<=2'b11;
  else if(!d_up)stop_sync<=2'b11;
  else stop_sync<={stop_sync[0],stop_effective};
 end
 logic h_drained,d_drained;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)begin stop_return<=0;d_drain_return<=0;end
  else if(!h_up)begin stop_return<=0;d_drain_return<=0;end
  else begin stop_return<={stop_return[0],d_stop};d_drain_return<={d_drain_return[0],d_drained};end
 end
 // Exactly one staged command and one outstanding accepted-edge result.
 logic [7:0] stage_mask;
 logic [31:0] seq_next,stage_seq,stage_id;
 logic [2:0] stage_action;
 logic [15:0] stage_owner,stage_word;
 logic [63:0] stage_boot,stage_lease;
 logic pending,outstanding,discard,bus_fault;
 localparam logic [2:0] H_IDLE=0,H_CAP_WAIT=1,H_CAP_READ=2,H_RSP_WRITE=3,H_RSP_WAIT=4;
 logic [2:0] h_phase;
 logic [7:0] cap_count;
 logic [5:0] rsp_count;
 logic [63:0] frame_boot,frame_lease;
 logic [15:0] frame_owner;
 logic [31:0] frame_id;
 logic [31:0] capture_mem[0:140],response_mem[0:30];
 logic cap_done,bulk_fault,bulk_busy,bulk_published,bulk_publish_edge;
 (* async_reg = "true" *) logic [1:0] cap_return;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)cap_return<=0;
  else if(!h_up)cap_return<=0;
  else cap_return<={cap_return[0],cap_done};
 end
 logic [31:0] h_read_q;
 logic [7:0] h_read_index;
 logic h_read_valid;
 wire h_readable=h_up&&h_access&&!stop_effective&&!bus_fault&&h_phase==H_CAP_READ&&cap_return[1]&&cap_count<141;
 wire h_writable=h_up&&h_access&&!stop_effective&&!bus_fault&&h_phase==H_RSP_WRITE&&cap_return[1]&&rsp_count<31;
 wire data_address=avs_address>=32&&avs_address<=172;
 wire exact_read=h_readable&&avs_address==32+cap_count&&avs_read&&!avs_write&&avs_byteenable==4'hf;
 wire exact_write=h_writable&&avs_address==32+rsp_count&&avs_write&&!avs_read&&avs_byteenable==4'hf;
 wire cache_ready=h_read_valid&&h_read_index==cap_count;
 // Synchronous HPS-side prefetch: an accepted read advances exactly
 // once; a subsequent read waits for the indexed RAM output.
 assign avs_waitrequest=exact_read&&!cache_ready;
 always_ff @(posedge h_clk)begin
  if(!h_up)begin h_read_valid<=0;h_read_q<=0;h_read_index<=0;end
  else if(h_readable)begin h_read_q<=capture_mem[cap_count];h_read_index<=cap_count;h_read_valid<=1;end
  else begin h_read_valid<=0;h_read_q<=0;h_read_index<=0;end
  if(exact_write)response_mem[rsp_count]<=avs_writedata;
 end
 wire same_frame=stage_boot==frame_boot&&stage_lease==frame_lease&&stage_owner==frame_owner&&stage_id==frame_id;
 // ADW1 needs a fresh actual CLAIMED snapshot on either side of
 // its query, not cached capture metadata. No other command or
 // partial payload state is opened. Default existing profile unchanged.
 wire witness_snapshot=WITNESS_SNAP&&h_phase==H_RSP_WRITE&&stage_action==SNAP&&
      stage_boot==0&&stage_lease==0&&stage_owner==0&&stage_id==0&&
      cap_count==141&&rsp_count==0&&cap_return[1]&&!stop_effective;
 wire allowed_go=stage_word==0&&(witness_snapshot||(h_phase==H_IDLE&&(stage_action==SNAP||stage_action==ARM||stage_action==REVOKE||stage_action==CLAIM))||
         (h_phase==H_RSP_WRITE&&stage_action==PUBLISH&&cap_count==141&&rsp_count==31&&same_frame&&cap_return[1]));
 wire capture_result=h_reply[31:0]=={6'b0,9'd282,9'd282,4'b0000,1'b1,3'd3}&&
                     h_reply[223:160]==frame_boot&&h_reply[159:96]==frame_lease&&h_reply[95:80]==frame_owner&&h_reply[79:48]==frame_id;
 wire publish_result=h_reply[31:0]=={6'b0,9'd62,9'd0,4'b0000,1'b1,3'd5}&&
                     h_reply[223:160]==frame_boot&&h_reply[159:96]==frame_lease&&h_reply[95:80]==frame_owner&&h_reply[79:48]==frame_id;
 wire [226:0] h_payload={stage_seq,stage_action,stage_word,stage_boot,stage_lease,stage_owner,stage_id};
 wire h_req_ready,h_rsp_valid,c_req_valid,c_req_ready,c_rsp_valid,c_rsp_ready;
 wire [226:0] c_payload;
 wire [255:0] h_reply,c_reply;
 wire h_idle=h_up&&h_drained&&!pending&&!outstanding;
 wire bridge_quiet=h_idle&&d_drain_return[1]&&stop_effective&&stop_return[1];
 assign host_quiescent=bridge_quiet;
 wire can_submit=h_access&&h_idle&&!bus_fault&&seq_next!=0;
 wire visible=h_up&&h_access&&outstanding&&!pending&&!discard&&h_rsp_valid;
 wire full_write=avs_write&&!avs_read&&avs_byteenable==4'hf;
 wire ack_ok=full_write&&avs_address==17&&visible&&avs_writedata==h_reply[255:224];
 wire consume=h_up&&h_rsp_valid&&(ack_ok||discard||!h_access);
 // ADW1 association comes ONLY from the returned actual CPU snapshot
 // after exact host ACK, never from staged fields or raw async signals.
 logic witness_valid;
 logic [63:0] witness_boot,witness_lease;
 logic [15:0] witness_owner;
 logic [31:0] witness_id;
 wire witness_idle_sample=h_phase==H_IDLE&&h_reply[31:0]==32'h00000008;
 wire witness_claimed_sample=h_phase==H_RSP_WRITE&&cap_count==141&&rsp_count==0&&cap_return[1]&&capture_result;
 wire witness_sample=WITNESS_SNAP&&ack_ok&&stage_action==SNAP&&
      (witness_idle_sample||witness_claimed_sample)&&h_reply[223:160]!=0&&h_reply[159:96]!=0&&
      h_reply[95:80]!=0&&h_reply[79:48]!=0&&h_reply[47:32]==0;
 wire witness_phase=h_phase==H_IDLE||(h_phase==H_RSP_WRITE&&cap_count==141&&rsp_count==0&&cap_return[1]);
 assign host_witness_live=WITNESS_SNAP&&h_up&&h_access&&!stop_effective&&!bus_fault&&
      h_idle&&witness_valid&&witness_phase&&!avs_write;
 assign host_witness_boot=host_witness_live?witness_boot:64'd0;
 assign host_witness_lease=host_witness_live?witness_lease:64'd0;
 assign host_witness_owner=host_witness_live?witness_owner:16'd0;
 assign host_witness_id=host_witness_live?witness_id:32'd0;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)begin witness_valid<=0;witness_boot<=0;witness_lease<=0;witness_owner<=0;witness_id<=0;end
  else if(!WITNESS_SNAP||!h_up||!h_access||stop_effective||bus_fault||
          (avs_write&&((avs_address>=8&&avs_address<=16)||avs_address==18||data_address)))begin
   witness_valid<=0;witness_boot<=0;witness_lease<=0;witness_owner<=0;witness_id<=0;
  end else if(consume)begin
   witness_valid<=witness_sample;
   witness_boot<=witness_sample?h_reply[223:160]:64'd0;
   witness_lease<=witness_sample?h_reply[159:96]:64'd0;
   witness_owner<=witness_sample?h_reply[95:80]:16'd0;
   witness_id<=witness_sample?h_reply[79:48]:32'd0;
  end
 end
 atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(227),.RESPONSE_BITS(256)) channel(
  .h_clk(h_clk),.d_clk(cpu_clk),.reset(reset),.h_stop(!h_up||!h_access),
  .h_req_valid(pending&&h_access&&h_up),.h_req_ready(h_req_ready),.h_req_payload(h_payload),
  .h_rsp_valid(h_rsp_valid),.h_rsp_ready(consume),.h_rsp_payload(h_reply),.h_drained(h_drained),
  .d_req_valid(c_req_valid),.d_req_ready(c_req_ready),.d_req_payload(c_payload),
  .d_rsp_valid(c_rsp_valid),.d_rsp_ready(c_rsp_ready),.d_rsp_payload(c_reply),.d_drained(d_drained));
 task automatic clear_frame;
  begin h_phase<=H_IDLE;cap_count<=0;rsp_count<=0;frame_boot<=0;frame_lease<=0;frame_owner<=0;frame_id<=0;end
 endtask
 task automatic clear_stage;
  begin
   stage_mask<=0;stage_seq<=0;stage_id<=0;stage_action<=0;stage_owner<=0;stage_word<=0;stage_boot<=0;stage_lease<=0;
  end
 endtask
 always @* begin
  avs_readdata=0;
  if(h_up&&avs_read&&!avs_write&&avs_byteenable==4'hf)begin
   case(avs_address)
    0:avs_readdata=CAP;
    1:begin
     avs_readdata[0]=h_access;avs_readdata[1]=can_submit;avs_readdata[2]=visible;avs_readdata[3]=bus_fault;
     avs_readdata[4]=stop_effective;avs_readdata[5]=stop_return[1];avs_readdata[6]=bridge_quiet;
     avs_readdata[7]=pending;avs_readdata[8]=outstanding;
    end
    2:if(h_access)avs_readdata=seq_next;
    3:if(h_access)avs_readdata={24'b0,stage_mask};
    20:if(visible)avs_readdata=h_reply[255:224]; // sequence
    21:if(visible)avs_readdata=h_reply[191:160]; // boot low
    22:if(visible)avs_readdata=h_reply[223:192]; // boot high
    23:if(visible)avs_readdata=h_reply[127:96]; // lease low
    24:if(visible)avs_readdata=h_reply[159:128]; // lease high
    25:if(visible)avs_readdata=h_reply[79:48]; // request ID
    26:if(visible)avs_readdata={h_reply[47:32],h_reply[95:80]}; // read word, owner
    27:if(visible)avs_readdata=h_reply[31:0]; // coherent snapshot
    28:if(h_access&&!stop_effective)avs_readdata={24'b0,cap_count};
    29:if(h_access&&!stop_effective)avs_readdata={26'b0,rsp_count};
    30:if(h_access&&WITNESS_SNAP)avs_readdata=32'h31534e57; // WNS1 capability
    default:if(exact_read&&cache_ready)avs_readdata=h_read_q;
   endcase
  end
 end
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)begin
   clear_stage();clear_frame();seq_next<=1;stop_req<=1;pending<=0;outstanding<=0;discard<=0;bus_fault<=0;
  end else if(!h_up)begin
   clear_stage();clear_frame();seq_next<=1;stop_req<=1;pending<=0;outstanding<=0;discard<=0;bus_fault<=0;
  end else begin
   if(pending&&h_req_ready&&h_access)pending<=0;
   if(consume)begin
    outstanding<=0;pending<=0;discard<=0;clear_stage();
    if(!stop_effective&&!discard&&h_access&&!bus_fault)begin
     if(h_phase==H_CAP_WAIT)begin
      if(capture_result)h_phase<=H_CAP_READ;
      else begin clear_frame();stop_req<=1;bus_fault<=1;end
     end else if(h_phase==H_RSP_WAIT)begin
      if(publish_result)clear_frame();
      else begin clear_frame();stop_req<=1;bus_fault<=1;end
     end
    end
   end
   if(avs_read&&data_address&&!avs_waitrequest)begin
    if(exact_read&&cache_ready)begin
     cap_count<=cap_count+1'b1;
     if(cap_count==140)h_phase<=H_RSP_WRITE;
    end else bus_fault<=1;
   end
   if(stop_effective)clear_frame();
   if(!h_access)begin
    // Stop dominates immediately on the host side, then crosses the
    // independent CPU stop synchronizer. Discard in-flight status only
    // when actually returned; no stale response on access restoration.
    stop_req<=1;bus_fault<=1;clear_frame();
    if(pending)begin pending<=0;outstanding<=0;discard<=0;clear_stage();end
    else if(outstanding&&!consume)discard<=1;
    else if(!outstanding)clear_stage();
   end else if(avs_write)begin
    if(!full_write)bus_fault<=1;
    else if(avs_address==18)begin
     if(avs_writedata==1)begin stop_req<=1;clear_frame();end
     else if(avs_writedata==0&&bridge_quiet&&!bus_fault)stop_req<=0;
     else bus_fault<=1;
    end else if(avs_address==17)begin
     if(!ack_ok)bus_fault<=1;
    end else if(outstanding||pending)bus_fault<=1;
    else if(data_address)begin
     if(exact_write)rsp_count<=rsp_count+1'b1;
     else bus_fault<=1;
    end else case(avs_address)
     8:if(avs_writedata[15:3]==0)begin stage_action<=avs_writedata[2:0];stage_word<=avs_writedata[31:16];stage_mask[0]<=1;end
       else bus_fault<=1;
     9:begin stage_boot[31:0]<=avs_writedata;stage_mask[1]<=1;end
     10:begin stage_boot[63:32]<=avs_writedata;stage_mask[2]<=1;end
     11:begin stage_lease[31:0]<=avs_writedata;stage_mask[3]<=1;end
     12:begin stage_lease[63:32]<=avs_writedata;stage_mask[4]<=1;end
     13:if(avs_writedata[31:16]==0)begin stage_owner<=avs_writedata[15:0];stage_mask[5]<=1;end
        else bus_fault<=1;
     14:begin stage_id<=avs_writedata;stage_mask[6]<=1;end
     15:begin stage_seq<=avs_writedata;stage_mask[7]<=1;end
     16:if(avs_writedata==GO&&can_submit&&stage_mask==8'hff&&stage_seq==seq_next&&allowed_go)begin
          pending<=1;outstanding<=1;seq_next<=seq_next+1'b1;
          if(stage_action==CLAIM)begin
           h_phase<=H_CAP_WAIT;cap_count<=0;rsp_count<=0;
           frame_boot<=stage_boot;frame_lease<=stage_lease;frame_owner<=stage_owner;frame_id<=stage_id;
          end else if(stage_action==PUBLISH)h_phase<=H_RSP_WAIT;
        end else bus_fault<=1;
     19:if(avs_writedata==CLR&&bridge_quiet)begin clear_stage();bus_fault<=0;end
        else bus_fault<=1;
     default:bus_fault<=1;
    endcase
   end
  end
 end

 // Device-side command is captured, executed for exactly one edge,
 // then the *result of that edge* is captured before a subsequent guest
 // edge can alter the state. The snapshot is immutable through CDC/ACK.
 localparam logic [2:0] E_IDLE=0,E_EXEC=1,E_CAPTURE=2,E_REPLY=3,E_WAIT=4;
 logic [2:0] ep;
 logic [31:0] e_seq,e_id;
 logic [2:0] e_action;
 logic [15:0] e_word,e_owner;
 logic [63:0] e_boot,e_lease;
 logic local_deny;
 logic [255:0] e_reply;
 assign c_req_ready=d_up&&ep==E_IDLE;
 assign c_rsp_valid=d_up&&ep==E_REPLY;
 assign c_reply=e_reply;
 wire auth=owner_live&&owner_boot!=0&&owner_lease!=0&&owner_id!=0;
 wire owner_match=e_boot==owner_boot&&e_lease==owner_lease&&e_owner==owner_id;
 wire existing_match=req_boot==owner_boot&&req_lease==owner_lease&&req_owner==owner_id;
 wire execute=d_up&&ep==E_EXEC;
 wire permitted=auth&&!d_stop&&owner_match;
 wire arm_pulse=execute&&e_action==ARM&&permitted&&owner_recovered&&e_id==0&&e_word==0;
 wire start_capture=execute&&e_action==CLAIM&&permitted&&e_word==0&&e_id!=0;
 wire start_response=execute&&e_action==PUBLISH&&permitted&&e_word==0&&e_id!=0;
 wire host_pulse,host_data,host_write;
 wire [2:0] hcmd;
 wire [63:0] host_boot,host_lease;
 wire [31:0] host_id;
 wire [15:0] hwd;
 wire mover_revoke;
 wire revoke=d_stop||cpu_reset||!auth||(armed&&!existing_match)||(execute&&e_action==REVOKE)||mover_revoke;
 assign guest_live=d_up&&!revoke&&armed&&auth&&existing_match;
 wire arm_ready,host_cmd_ready,host_io_ready,host_rvalid,host_rejected;
 wire [15:0] host_rdata;
 wire [8:0] host_words;
 wire cap_we,mem_read;
 wire [7:0] cap_index;
 wire [31:0] cap_data;
 wire [4:0] mem_index;
 logic mem_valid;
 logic [4:0] mem_id;
 logic [31:0] mem_data;
 always_ff @(posedge cpu_clk)begin
  if(cap_we)capture_mem[cap_index]<=cap_data;
  if(!d_up)begin mem_valid<=0;mem_id<=0;mem_data<=0;end
  else begin
   mem_valid<=mem_read;
   if(mem_read)begin mem_id<=mem_index;mem_data<=response_mem[mem_index];end
   else begin mem_id<=0;mem_data<=0;end
  end
 end
 atlas_file_bulk_mover mover(
  .clk(cpu_clk),.rst(!d_up),.trusted_live(auth),.stop(d_stop||cpu_reset),.clear(d_stop),
  .trusted_boot(owner_boot),.trusted_lease(owner_lease),.trusted_owner(owner_id),
  .start_capture(start_capture),.start_reply(start_response),.start_id(e_id),
  .armed(armed),.state_code(state_code),.req_valid(req_valid),.req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),.cpu_words(cpu_words),.host_words(host_words),
  .host_cmd_valid(host_pulse),.host_cmd(hcmd),.host_boot(host_boot),.host_lease(host_lease),.host_id(host_id),.host_cmd_ready(host_cmd_ready),
  .host_io_valid(host_data),.host_io_write(host_write),.host_wdata(hwd),.host_io_ready(host_io_ready),.host_rvalid(host_rvalid),.host_rdata(host_rdata),.host_rejected(host_rejected),
  .capture_write(cap_we),.capture_index(cap_index),.capture_data(cap_data),.capture_done(cap_done),
  .response_read(mem_read),.response_index(mem_index),.response_valid(mem_valid),.response_read_index(mem_id),.response_data(mem_data),
  .published(bulk_published),.publish_edge(bulk_publish_edge),.busy(bulk_busy),.fault(bulk_fault),.revoke(mover_revoke));
 atlas_file_transport transport(
  .clk(cpu_clk),.rst(!d_up),.trusted_arm_valid(arm_pulse),.trusted_recovered(owner_recovered),
  .trusted_boot(e_boot),.trusted_lease(e_lease),.trusted_owner(e_owner),.trusted_arm_ready(arm_ready),
  .trusted_revoke(revoke),.armed(armed),.state_code(state_code),.fenced(fenced),.req_valid(req_valid),
  .req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),
  .cpu_cmd_valid(cpu_cmd_valid),.cpu_cmd(cpu_cmd),.cpu_io_valid(cpu_io_valid),.cpu_io_write(cpu_io_write),
  .cpu_wdata(cpu_wdata),.cpu_io_ready(cpu_io_ready),.cpu_rvalid(cpu_rvalid),.cpu_rdata(cpu_rdata),
  .cpu_rejected(cpu_rejected),.cpu_words(cpu_words),
  .host_cmd_valid(host_pulse),.host_cmd(hcmd),.host_boot(host_boot),.host_lease(host_lease),.host_id(host_id),
  .host_cmd_ready(host_cmd_ready),.host_io_valid(host_data),.host_io_write(host_write),.host_wdata(hwd),
  .host_io_ready(host_io_ready),.host_rvalid(host_rvalid),.host_rdata(host_rdata),
  .host_rejected(host_rejected),.host_words(host_words));
 wire quiet_sample=d_stop&&!armed&&!req_valid&&!host_rvalid&&!bulk_busy&&!cap_done&&!bulk_published&&cpu_words==0&&host_words==0&&
                   (state_code==0||state_code==6);
 wire rejected_sample=local_deny||host_rejected||(!quiet_sample&&bulk_fault);
 wire [31:0] stat={6'b0,host_words,cpu_words,quiet_sample,rejected_sample,host_rvalid,req_valid,armed,state_code};
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)begin ep<=E_IDLE;e_seq<=0;e_id<=0;e_action<=0;e_word<=0;e_owner<=0;e_boot<=0;e_lease<=0;local_deny<=0;e_reply<=0;end
  else if(!d_up)begin ep<=E_IDLE;e_seq<=0;e_id<=0;e_action<=0;e_word<=0;e_owner<=0;e_boot<=0;e_lease<=0;local_deny<=0;e_reply<=0;end
  else case(ep)
   E_IDLE:if(c_req_valid&&c_req_ready)begin
     {e_seq,e_action,e_word,e_boot,e_lease,e_owner,e_id}<=c_payload;ep<=E_EXEC;local_deny<=0;
   end
   E_EXEC:begin
    case(e_action)
     SNAP:local_deny<=e_word!=0||e_id!=0||e_boot!=0||e_lease!=0||e_owner!=0;
     REVOKE:local_deny<=!d_stop||e_word!=0;
     ARM:local_deny<=!arm_pulse||!arm_ready;
     CLAIM:local_deny<=!start_capture;
     PUBLISH:local_deny<=!start_response;
     READ,RBEGIN,WRITE:local_deny<=1;
     default:local_deny<=1;
    endcase
    if(start_capture||start_response)ep<=E_WAIT;
    else ep<=E_CAPTURE;
   end
   E_WAIT:begin
    if(bulk_fault||d_stop||!auth)begin local_deny<=1;ep<=E_CAPTURE;end
    else if((e_action==CLAIM&&cap_done)||(e_action==PUBLISH&&bulk_publish_edge))begin
     e_reply<={e_seq,req_boot,req_lease,req_owner,req_id,16'b0,stat};ep<=E_REPLY;
    end
   end
   E_CAPTURE:begin
    e_reply<={e_seq,req_boot,req_lease,req_owner,req_id,host_rdata,stat};ep<=E_REPLY;
   end
   E_REPLY:if(c_rsp_valid&&c_rsp_ready)begin
    e_reply<=0;e_seq<=0;e_id<=0;e_action<=0;e_word<=0;e_owner<=0;e_boot<=0;e_lease<=0;local_deny<=0;ep<=E_IDLE;
   end
  endcase
 end
endmodule
