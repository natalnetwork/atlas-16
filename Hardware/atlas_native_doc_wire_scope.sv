// DOS2bh source-only witness for the exact DOS2bg document wire ROM:
// e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7.
// This is NOT a board mapping or a new guest register. An independently
// authenticated exact ROM, CPU-local code protection, existing native
// owner witness and authenticated mailbox must drive the trusted inputs.
// All state is CPU-clock local; external observation needs a coherent CDC.
module atlas_native_doc_wire_scope(
 input logic clk,reset,cpu_rst,rom_trusted,hack_plus,code_protected,
 input logic owner_live,grant_active,irq_context,
 input logic [15:0] expected_owner,
 input logic cpu_retire,cpu_read_intent,cpu_mem_write,bank_owned,
 input logic [15:0] cpu_addr,cpu_wdata,cpu_rdata,
 input logic [14:0] cpu_pc,
 input logic [2:0] selected_page,
 input logic mailbox_armed,mailbox_fenced,mailbox_submit_accepted,mailbox_ack_accepted,
 input logic [2:0] mailbox_state,
 input logic [8:0] mailbox_words,
 input logic [31:0] mailbox_request_id,
 output wire echo_scope,service_active,
 output wire [2:0] scope,
 output wire [31:0] native_version,delivered_request_id,witness_request_id,
 output wire [15:0] native_owner,active_mode,active_bank,
 output wire [15:0] snapshot_owner,snapshot_mode,snapshot_bank,snapshot_length,
 output wire marker,frozen,exclusive,scrubbed
);
 localparam [14:0] IDENTITY_STORE=15'd31786,ECHO_BEGIN=15'd29055,ECHO_END=15'd29139,
  TRANSPORT_BEGIN=15'd29634,TRANSPORT_END=15'd30445,
  CANCEL_BEGIN=15'd30635,CANCEL_END=15'd30639,
  SCRUB_BEGIN=15'd28614,SCRUB_WRITE=15'd28622,SCRUB_READ=15'd28635,SCRUB_DONE=15'd28698,
  GATE_DONE=15'd23455,GATE_TRAP=15'd23457,GATE_STOP=15'd23465;
 localparam [2:0] IDLE=3'd0,FILL=3'd1,QUEUED=3'd2,READY=3'd5;
 logic [15:0] gate,evt,mode_q,bank_q,gate_owner,gate_mode,gate_bank;
 logic [15:0] marker_q,freeze_q,ver_lo,ver_hi,ver_owner,snap_lo,snap_hi;
 logic [15:0] snap_owner,snap_mode,snap_bank,snap_length,snap_vlo,snap_vhi;
 logic [15:0] op,offset,flags,length_q,wire_lo,wire_hi;
 logic identity_ok,bad,scrub_started,scrub_ok,release_acked,delivery;
 logic [15:0] identity_owner,identity_mode,identity_bank;
 logic [31:0] ack_id,ack_version,pending_id;
 logic pending_new;
 logic [1:0] pending_role;
 logic [9:0] zero_count,read_count;
 wire trusted=rom_trusted&&hack_plus&&!cpu_rst&&!reset;
 wire live=trusted&&code_protected&&owner_live&&grant_active&&
  mailbox_armed&&!mailbox_fenced&&expected_owner!=0;
 wire authorized=live&&!irq_context;
 wire retired_write=cpu_retire&&cpu_mem_write&&!bank_owned;
 wire retired_read=cpu_retire&&cpu_read_intent&&!cpu_mem_write&&!bank_owned;
 wire page5=selected_page==3'd5;
 wire page6=selected_page==3'd6;
 wire in_transport=page5&&cpu_pc>=TRANSPORT_BEGIN&&cpu_pc<TRANSPORT_END;
 wire in_cancel=page5&&cpu_pc>=CANCEL_BEGIN&&cpu_pc<CANCEL_END;
 wire same_identity=identity_ok&&!bad&&expected_owner==identity_owner&&
  mode_q==identity_mode&&bank_q==identity_bank&&ver_owner==identity_owner;
 wire lease=gate==16'd10&&evt==16'd22;
 wire active_lease=lease&&gate_owner==identity_owner&&gate_mode==identity_mode&&gate_bank==identity_bank;
 wire version_match=ver_lo==wire_lo&&ver_hi==wire_hi&&(ver_lo!=0||ver_hi!=0);
 wire ready_slot=live&&same_identity&&active_lease&&marker_q==1&&freeze_q==1&&
  snap_lo==ver_lo&&snap_hi==ver_hi&&snap_vlo==ver_lo&&snap_vhi==ver_hi&&
  snap_owner==identity_owner&&snap_mode==mode_q&&snap_bank==bank_q&&snap_length<=1024;
 wire zero_metadata=marker_q==0&&freeze_q==0&&snap_lo==0&&snap_hi==0&&
  snap_owner==0&&snap_mode==0&&snap_bank==0&&snap_length==0&&snap_vlo==0&&snap_vhi==0;
 wire capture_valid=ready_slot&&op==1&&(offset==0||offset==512)&&
  version_match&&length_q==snap_length&&flags==mode_q+{13'd0,bank_q[0],2'b00};
 wire release_valid=live&&same_identity&&active_lease&&op==2&&offset==1024&&
  version_match&&scrub_ok&&zero_metadata&&flags==mode_q+{13'd0,bank_q[0],2'b00};
 // Retained native delivery is safe to observe after its one-cycle return.
 // Any owner/lease/version/mode/bank change, reset or new gate removes it.
 wire mailbox_pending=mailbox_state>=QUEUED&&mailbox_state<=READY&&mailbox_request_id!=0;
 wire pending_transport=mailbox_pending&&!pending_new&&pending_id==mailbox_request_id&&pending_id!=0;
 wire capture=pending_transport&&pending_role==1&&capture_valid;
 wire release_scope=pending_transport&&pending_role==2&&release_valid;
 wire ack_identity=live&&same_identity&&zero_metadata&&scrub_ok&&release_acked&&
  {ver_hi,ver_lo}==ack_version&&mailbox_state==IDLE&&mailbox_request_id==ack_id&&ack_id!=0;
 wire delivered=ack_identity&&delivery&&!lease;
 wire draining=ack_identity&&!delivery;
 assign echo_scope=authorized&&ready_slot&&page5&&cpu_pc>=ECHO_BEGIN&&cpu_pc<ECHO_END;
 // The actual cancel command after a failed reply is outside the normal
 // frame transfer region, but must be allowed to withdraw transport.
 assign service_active=authorized&&((in_transport&&(capture_valid||release_valid))||
  (identity_ok&&active_lease&&in_cancel));
 // A submitted role is retained across a timer ISR, but CPU MMIO itself
 // is never accessible from interrupt context. DRAINING is not delivery.
 assign scope=capture?3'd1:release_scope?3'd2:delivered?3'd3:draining?3'd4:3'd0;
 assign native_version=scope!=0?{ver_hi,ver_lo}:32'd0;
 assign delivered_request_id=delivered?ack_id:32'd0;
 assign witness_request_id=scope!=0?mailbox_request_id:32'd0;
 assign native_owner=scope!=0?identity_owner:16'd0;
 assign active_mode=scope!=0?mode_q:16'd0;
 assign active_bank=scope!=0?bank_q:16'd0;
 assign marker=scope==1&&marker_q==1;
 assign frozen=scope==1&&freeze_q==1;
 assign exclusive=scope!=0&&lease;
 assign scrubbed=(scope==2||scope==3||scope==4)&&scrub_ok;
 assign snapshot_owner=scope==1?snap_owner:16'd0;
 assign snapshot_mode=scope==1?snap_mode:16'd0;
 assign snapshot_bank=scope==1?snap_bank:16'd0;
 assign snapshot_length=scope==1?snap_length:16'd0;

 always_ff @(posedge clk)begin
  if(!trusted)begin
   gate<=0;evt<=0;mode_q<=0;bank_q<=0;gate_owner<=0;gate_mode<=0;gate_bank<=0;
   marker_q<=0;freeze_q<=0;ver_lo<=0;ver_hi<=0;ver_owner<=0;snap_lo<=0;snap_hi<=0;
   snap_owner<=0;snap_mode<=0;snap_bank<=0;snap_length<=0;snap_vlo<=0;snap_vhi<=0;
   op<=0;offset<=0;flags<=0;length_q<=0;wire_lo<=0;wire_hi<=0;
   identity_ok<=0;bad<=0;scrub_started<=0;scrub_ok<=0;release_acked<=0;delivery<=0;
   identity_owner<=0;identity_mode<=0;identity_bank<=0;ack_id<=0;ack_version<=0;pending_role<=0;pending_id<=0;pending_new<=0;zero_count<=0;read_count<=0;
  end else begin
   if(retired_write)case(cpu_addr)
    16'd3526:gate<=cpu_wdata;
    16'd3525:evt<=cpu_wdata;
    16'd2805:mode_q<=cpu_wdata;
    16'd2806:bank_q<=cpu_wdata;
    16'd3761:gate_owner<=cpu_wdata;
    16'd3762:gate_mode<=cpu_wdata;
    16'd3763:gate_bank<=cpu_wdata;
    16'd3732:freeze_q<=cpu_wdata;
    16'd3733:snap_lo<=cpu_wdata;
    16'd3734:snap_hi<=cpu_wdata;
    16'd3738:marker_q<=cpu_wdata;
    16'd3739:snap_length<=cpu_wdata;
    16'd3740:snap_owner<=cpu_wdata;
    16'd3741:snap_vlo<=cpu_wdata;
    16'd3742:snap_vhi<=cpu_wdata;
    16'd3743:snap_mode<=cpu_wdata;
    16'd3744:snap_bank<=cpu_wdata;
    16'd3764:ver_lo<=cpu_wdata;
    16'd3765:ver_hi<=cpu_wdata;
    16'd3766:ver_owner<=cpu_wdata;
    16'd3773:op<=cpu_wdata;
    16'd3774:offset<=cpu_wdata;
    16'd3775:flags<=cpu_wdata;
    16'd3776:length_q<=cpu_wdata;
    16'd3777:wire_lo<=cpu_wdata;
    16'd3778:wire_hi<=cpu_wdata;
    default:begin end
   endcase
   if(!live)begin
    identity_ok<=0;bad<=0;scrub_started<=0;scrub_ok<=0;release_acked<=0;delivery<=0;ack_id<=0;ack_version<=0;pending_role<=0;pending_id<=0;pending_new<=0;
    zero_count<=0;read_count<=0;
   end else if(retired_write&&cpu_addr==16'd3526&&cpu_wdata==10)begin
    identity_ok<=0;bad<=0;scrub_started<=0;scrub_ok<=0;release_acked<=0;delivery<=0;ack_id<=0;ack_version<=0;pending_role<=0;pending_id<=0;pending_new<=0;
    zero_count<=0;read_count<=0;
   end else begin
    // Exact successful identity-compare store and trusted current owner.
    if(authorized&&retired_write&&page6&&cpu_pc==IDENTITY_STORE&&cpu_addr==16'd3760&&cpu_wdata==1&&
       lease&&gate_owner==expected_owner&&gate_mode==mode_q&&gate_bank==bank_q&&
       (mode_q==1||mode_q==2)&&bank_q<=1)begin
     identity_ok<=1;identity_owner<=expected_owner;identity_mode<=mode_q;identity_bank<=bank_q;
    end
    // A code write after exact identity proof revokes that proof.
    if(identity_ok&&retired_write&&cpu_addr>=14752&&cpu_addr<16232)bad<=1;
    if(identity_ok&&(expected_owner!=identity_owner||mode_q!=identity_mode||bank_q!=identity_bank||
       (ver_owner!=0&&ver_owner!=identity_owner)))bad<=1;
    if(cpu_retire&&(cpu_pc==GATE_TRAP||cpu_pc==GATE_STOP))bad<=1;
    if(authorized&&identity_ok&&active_lease&&cpu_retire&&page5&&cpu_pc==SCRUB_BEGIN)begin
     scrub_started<=1;scrub_ok<=0;zero_count<=0;read_count<=0;
    end
    if(identity_ok&&active_lease&&retired_write&&cpu_addr>=5500&&cpu_addr<6012)begin
     if(marker_q==1||scrub_ok)bad<=1;
     if(scrub_started)begin
      if(authorized&&page5&&cpu_pc==SCRUB_WRITE&&cpu_wdata==0&&marker_q==0&&zero_count<512&&
         cpu_addr==16'd5500+{6'b0,zero_count})zero_count<=zero_count+1'b1;
      else bad<=1;
     end
    end
    if(authorized&&identity_ok&&active_lease&&scrub_started&&retired_read&&page5&&cpu_pc==SCRUB_READ)begin
     if(zero_count==512&&read_count<512&&cpu_addr==16'd5500+{6'b0,read_count}&&cpu_rdata==0)
      read_count<=read_count+1'b1;
     else bad<=1;
    end
    if(authorized&&identity_ok&&active_lease&&cpu_retire&&page5&&cpu_pc==SCRUB_DONE)begin
     if(scrub_started&&zero_count==512&&read_count==512&&zero_metadata&&!bad)begin
      scrub_ok<=1;scrub_started<=0;
     end else bad<=1;
    end
    // Latch the authenticated role only for an accepted complete-frame
    // SUBMIT, before the transport changes FILL to QUEUED.
    if(mailbox_submit_accepted&&retired_write&&cpu_addr==26304&&cpu_wdata==2&&
       service_active&&in_transport&&mailbox_state==FILL&&mailbox_words==282)begin
     if(capture_valid)begin pending_role<=1;pending_new<=1;pending_id<=0;end
     else if(release_valid)begin pending_role<=2;pending_new<=1;pending_id<=0;end
    end
    if(pending_new&&mailbox_pending)begin pending_id<=mailbox_request_id;pending_new<=0;end
    if(pending_role!=0&&!pending_new&&mailbox_pending&&mailbox_request_id!=pending_id)bad<=1;
    if(mailbox_ack_accepted&&retired_write&&cpu_addr==26304&&cpu_wdata==3&&
       service_active&&in_transport&&mailbox_state==READY&&mailbox_words==62)begin pending_role<=0;pending_id<=0;pending_new<=0;end
    // An observed CPU store isn't enough: frontend accepted the exact
    // release ACK, after every reply word, and later the real mailbox
    // must independently be idle with that same request ID.
    if(mailbox_ack_accepted&&retired_write&&cpu_addr==26304&&cpu_wdata==3&&
       service_active&&release_scope&&mailbox_state==READY&&mailbox_words==62&&mailbox_request_id!=0)begin
     release_acked<=1;ack_id<=mailbox_request_id;ack_version<={ver_hi,ver_lo};
    end
    if(release_acked&&(mailbox_request_id!=ack_id||{ver_hi,ver_lo}!=ack_version))bad<=1;
    if(authorized&&cpu_retire&&cpu_pc==GATE_DONE&&release_acked&&same_identity&&
       zero_metadata&&scrub_ok&&!lease&&gate==0&&evt==0&&mailbox_state==IDLE&&
       mailbox_request_id==ack_id&&ack_id!=0)delivery<=1;
   end
  end
 end
endmodule
