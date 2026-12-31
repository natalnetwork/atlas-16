// DOS2ab: source-only HPS-relative grant offer and CPU read-only echo.
// The CPU-domain transport identity/live/armed/fenced witness is
// independent of this port. HPS access must be privileged and the offer
// must follow successful C admission. No physical address or guest writer.
// Coordinated reset required; the full payload is held across a single
// bundled-data CDC handshake. External timing/privilege qualification
// remains separate. Access/STOP/fault crosses a dominating level.
module atlas_file_grant_hps(
 input logic h_clk,cpu_clk,reset,h_access,cpu_rst,
 input logic transport_live,armed,fenced,
 input logic [63:0] transport_boot,transport_lease,
 input logic [15:0] transport_owner,
 input logic [4:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output wire avs_waitrequest,
 input logic hack_plus,native_scope,irq_context,cpu_select,cpu_read_intent,cpu_write_intent,
 input logic [2:0] cpu_offset,
 output wire [15:0] cpu_rdata,
 output wire grant_active,
 // Host-clock witness: STOP, full drain, no live or inhibited grant.
 output wire host_quiescent,
 // Synchronized actual echo-active, after the accepted offer ACK.
 output wire host_grant_active
);
 localparam logic [31:0] CAP=32'h41464745, GO=32'h474f2121, CLR=32'h434c5221;
 (* async_reg = "true" *) logic [1:0] h_release,d_release;
 wire h_up=h_release[1]&&!reset,d_up=d_release[1]&&!reset;
 always_ff @(posedge h_clk or posedge reset) begin
  if(reset)h_release<=0;else h_release<={h_release[0],1'b1};
 end
 always_ff @(posedge cpu_clk or posedge reset) begin
  if(reset)d_release<=0;else d_release<={d_release[0],1'b1};
 end
 logic stop_req,bus_fault,pending,outstanding,discard;
 logic [6:0] stage_mask;
 logic [31:0] seq_next,stage_seq,stage_epoch;
 logic [63:0] stage_boot,stage_lease;
 logic [15:0] stage_owner;
 wire stop_effective=stop_req||bus_fault||!h_access||!h_up;
 (* async_reg = "true" *) logic [1:0] stop_sync,stop_return,d_drain_return,active_return,inhibit_return;
 wire d_stop=stop_sync[1]||!d_up;
 // A local CPU reset may happen while the HPS mailbox carries a
 // previously authorized offer. Require a new observed STOP before
 // any install can proceed; deasserting cpu_rst alone is not consent.
 logic cpu_inhibit;
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)cpu_inhibit<=1;
  else if(!d_up||cpu_rst)cpu_inhibit<=1;
  else if(d_stop)cpu_inhibit<=0;
 end
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)stop_sync<=2'b11;
  else if(!d_up)stop_sync<=2'b11;
  else stop_sync<={stop_sync[0],stop_effective};
 end
 wire h_drained,d_drained;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)begin stop_return<=0;d_drain_return<=0;active_return<=0;inhibit_return<=2'b11;end
  else if(!h_up)begin stop_return<=0;d_drain_return<=0;active_return<=0;inhibit_return<=2'b11;end
  else begin
   stop_return<={stop_return[0],d_stop};
   d_drain_return<={d_drain_return[0],d_drained};
   active_return<={active_return[0],grant_active};inhibit_return<={inhibit_return[0],cpu_inhibit};
  end
 end
 wire h_req_ready,h_rsp_valid,d_req_valid,d_req_ready,d_rsp_valid,d_rsp_ready;
 wire [207:0] payload={stage_seq,stage_boot,stage_lease,stage_owner,stage_epoch};
 wire [207:0] d_payload;
 wire [208:0] h_reply,d_reply;
 wire quiet=h_up&&h_drained&&d_drain_return[1]&&!pending&&!outstanding&&stop_effective&&stop_return[1]&&!active_return[1]&&!inhibit_return[1];
 assign host_quiescent=quiet;
 wire can_stage=h_up&&h_access&&!stop_effective&&!stop_return[1]&&!inhibit_return[1]&&h_drained&&!pending&&!outstanding&&seq_next!=0;
 wire visible=h_up&&h_access&&!stop_effective&&!discard&&outstanding&&!pending&&h_rsp_valid;
 wire full_write=avs_write&&!avs_read&&avs_byteenable==4'hf;
 wire ack_ok=full_write&&avs_address==17&&visible&&avs_writedata==h_reply[208:177];
 wire explicit_stop=full_write&&avs_address==18&&avs_writedata==1;
 logic illegal_write;
 always_comb begin
  illegal_write=0;
  if(avs_write)begin
   if(!full_write)illegal_write=1;
   else case(avs_address)
    8,9,10,11,12,13,14:begin
     if(!can_stage||stage_mask[avs_address-8]||(avs_address==13&&avs_writedata[31:16]!=0))illegal_write=1;
    end
    16:if(!can_stage||avs_writedata!=GO||stage_mask!=7'h7f||stage_seq!=seq_next)illegal_write=1;
    17:if(!ack_ok)illegal_write=1;
    18:if(avs_writedata!=1&&(avs_writedata!=0||!quiet||bus_fault))illegal_write=1;
    19:if(avs_writedata!=CLR||!quiet)illegal_write=1;
    default:illegal_write=1;
   endcase
  end
 end
 // Prevent a queued source launch on the very edge of STOP or fault.
 // Drain a launched mailbox; never expose stale replies after loss.
 wire abort_now=stop_effective||explicit_stop||illegal_write;
 assign host_grant_active=h_up&&h_access&&active_return[1]&&!inhibit_return[1]&&
     !abort_now&&!pending&&!outstanding&&h_drained;
 wire consume=h_up&&h_rsp_valid&&(ack_ok||discard||abort_now);
 atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(208),.RESPONSE_BITS(209)) channel(
  .h_clk(h_clk),.d_clk(cpu_clk),.reset(reset),.h_stop(abort_now),
  .h_req_valid(pending&&!abort_now),.h_req_ready(h_req_ready),.h_req_payload(payload),
  .h_rsp_valid(h_rsp_valid),.h_rsp_ready(consume),.h_rsp_payload(h_reply),.h_drained(h_drained),
  .d_req_valid(d_req_valid),.d_req_ready(d_req_ready),.d_req_payload(d_payload),
  .d_rsp_valid(d_rsp_valid),.d_rsp_ready(d_rsp_ready),.d_rsp_payload(d_reply),.d_drained(d_drained));
 assign avs_waitrequest=0;
 always_comb begin
  avs_readdata=0;
  if(h_up&&avs_read&&!avs_write&&avs_byteenable==4'hf)begin
   case(avs_address)
    0:avs_readdata=CAP;
    1:begin
     avs_readdata[0]=h_access;avs_readdata[1]=can_stage;avs_readdata[2]=visible;avs_readdata[3]=bus_fault;
     avs_readdata[4]=stop_effective;avs_readdata[5]=stop_return[1];avs_readdata[6]=quiet;
     avs_readdata[7]=pending;avs_readdata[8]=outstanding;avs_readdata[9]=active_return[1]&&!stop_effective;avs_readdata[10]=inhibit_return[1];
    end
    2:if(h_access)avs_readdata=seq_next;
    3:if(h_access)avs_readdata={25'b0,stage_mask};
    20:if(visible)avs_readdata=h_reply[208:177];
    21:if(visible)avs_readdata={31'b0,h_reply[176]};
    22:if(visible)avs_readdata=h_reply[143:112];
    23:if(visible)avs_readdata=h_reply[175:144];
    24:if(visible)avs_readdata=h_reply[79:48];
    25:if(visible)avs_readdata=h_reply[111:80];
    26:if(visible)avs_readdata={16'b0,h_reply[47:32]};
    27:if(visible)avs_readdata=h_reply[31:0];
    default:begin end
   endcase
  end
 end
 task automatic clear_stage;
  begin stage_mask<=0;stage_seq<=0;stage_boot<=0;stage_lease<=0;stage_owner<=0;stage_epoch<=0;end
 endtask
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)begin clear_stage();seq_next<=1;stop_req<=1;bus_fault<=0;pending<=0;outstanding<=0;discard<=0;end
  else if(!h_up)begin clear_stage();seq_next<=1;stop_req<=1;bus_fault<=0;pending<=0;outstanding<=0;discard<=0;end
  else begin
   if(pending&&h_req_ready&&!abort_now)pending<=0;
   if(consume)begin pending<=0;outstanding<=0;discard<=0;clear_stage();end
   if(abort_now)begin
    stop_req<=1;
    if(illegal_write||!h_access)bus_fault<=1;
    if(pending)begin pending<=0;outstanding<=0;discard<=0;clear_stage();end
    else if(outstanding&&!consume)discard<=1;
    else if(!outstanding)clear_stage();
   end
   if(h_access&&full_write&&!illegal_write)begin
    case(avs_address)
     8:begin stage_seq<=avs_writedata;stage_mask[0]<=1;end
     9:begin stage_boot[31:0]<=avs_writedata;stage_mask[1]<=1;end
     10:begin stage_boot[63:32]<=avs_writedata;stage_mask[2]<=1;end
     11:begin stage_lease[31:0]<=avs_writedata;stage_mask[3]<=1;end
     12:begin stage_lease[63:32]<=avs_writedata;stage_mask[4]<=1;end
     13:begin stage_owner<=avs_writedata[15:0];stage_mask[5]<=1;end
     14:begin stage_epoch<=avs_writedata;stage_mask[6]<=1;end
     16:begin pending<=1;outstanding<=1;seq_next<=seq_next+1'b1;end
     18:if(avs_writedata==0)stop_req<=0;
     19:begin bus_fault<=0;clear_stage();end
     default:begin end
    endcase
   end
  end
 end
 // Actual accepted edge: no speculative ACK and no CPU-side staging
 // beyond the immutable mailbox capture. A stopped offer is rejected.
 logic reply_pending;
 logic [208:0] reply_snapshot;
 assign d_req_ready=d_up&&!reply_pending;
 assign d_rsp_valid=d_up&&reply_pending;
 assign d_reply=reply_snapshot;
 wire install_ready;
 wire install_pulse=d_req_valid&&d_req_ready&&!d_stop&&!cpu_inhibit&&install_ready;
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)begin reply_pending<=0;reply_snapshot<=0;end
  else if(!d_up)begin reply_pending<=0;reply_snapshot<=0;end
  else begin
   if(d_rsp_valid&&d_rsp_ready)begin reply_pending<=0;reply_snapshot<=0;end
   if(d_req_valid&&d_req_ready)begin
    reply_pending<=1;reply_snapshot<={d_payload[207:176],install_pulse,install_pulse?d_payload[175:0]:176'd0};
   end
  end
 end
 atlas_file_grant_echo echo(.clk(cpu_clk),.rst(!d_up),.cpu_rst(cpu_rst),
  .live(transport_live&&!d_stop&&!cpu_inhibit),.armed(armed),.fenced(fenced),.install(install_pulse),
  .transport_boot(transport_boot),.transport_lease(transport_lease),.transport_owner(transport_owner),
  .offer_boot(d_payload[175:112]),.offer_lease(d_payload[111:48]),.offer_owner(d_payload[47:32]),.offer_epoch(d_payload[31:0]),
  .hack_plus(hack_plus),.native_scope(native_scope),.irq_context(irq_context),.cpu_select(cpu_select),
  .cpu_read_intent(cpu_read_intent),.cpu_write_intent(cpu_write_intent),.cpu_offset(cpu_offset),
  .cpu_rdata(cpu_rdata),.install_ready(install_ready),.active(grant_active));
endmodule
