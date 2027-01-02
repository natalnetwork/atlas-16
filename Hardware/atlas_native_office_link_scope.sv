// Linked protected-GUI Office witness, synchronous CPU domain only.
// No physical mapping, native grant minting, or guest register.
// PC parameters must be derived from the exact trusted image. A real
// integration must independently prove trusted ROM/code/owner inputs and
// coherent crossing into the protected HPS observation domain.
module atlas_native_office_link_scope #(
 parameter integer ENTRY_PC=-1,DONE_PC=-1,STOP_PC=-1,GATE_STOP_PC=-1,TX_START=-1,TX_END=-1,
 FAIL_PC=-1,ECHO_START=-1,ECHO_END=-1,SCRUB_START=-1,SCRUB_READ=-1,SCRUB_END=-1,
 parameter integer CHUNK_START=5650,STAGE_END=6012
)(
 input logic clk,reset,cpu_rst,rom_trusted,hack_plus,code_protected,
 input logic owner_live,grant_active,irq_context,
 input logic [15:0] expected_owner,
 input logic [7:0] expected_profile,
 input logic cpu_retire,cpu_read_intent,cpu_mem_write,bank_owned,
 input logic [15:0] cpu_addr,cpu_wdata,cpu_rdata,
 input logic [14:0] cpu_pc,
 input logic [2:0] selected_page,
 input logic mailbox_armed,mailbox_fenced,mailbox_submit_accepted,mailbox_ack_accepted,
 input logic witness_drained, // coherent CPU-side query endpoint, not arbitrary guest data
 input logic [2:0] mailbox_state,
 input logic [8:0] mailbox_words,
 input logic [31:0] mailbox_request_id,
 output wire echo_scope,service_active,
 output wire [2:0] scope,
 output wire [31:0] witness_request_id,delivered_request_id,native_version,
 output wire [15:0] native_session,freeze_epoch,
 output wire [7:0] profile,flags,
 output wire [15:0] offset,count,total,
 output wire marker,frozen,exclusive,scrubbed
);
 localparam [2:0] IDLE=0,FILL=1,QUEUED=2,READY=5;
 localparam integer CHUNK_END=CHUNK_START+256,STAGE_WORDS=STAGE_END-5500;
 localparam bit CONFIGURED=CHUNK_START==5650&&STAGE_END==6012&&ENTRY_PC>=0&&ENTRY_PC<24576&&DONE_PC>=0&&DONE_PC<24576&&GATE_STOP_PC>=0&&GATE_STOP_PC<24576&&STOP_PC>=24576&&TX_START>=24576&&
   TX_START>=0&&TX_END>TX_START&&FAIL_PC>=0&&STOP_PC>FAIL_PC&&
   ECHO_START>=0&&ECHO_END>ECHO_START&&SCRUB_START>=0&&SCRUB_READ>SCRUB_START&&SCRUB_END>SCRUB_READ&&
   DONE_PC<32768&&STOP_PC<32768&&TX_END<32768&&ECHO_END<32768&&SCRUB_END<32768;
 logic started,bad,identity,scrub_started,scrub_ok,release_acked,delivered_q;
 logic [15:0] owner_q,mode_q,bank_q,lock_q,freeze_q,marker_q,phase_q,cursor_q,ready_q;
 logic [15:0] gate_q,event_q,saved_page_q,saved_d_q,actual_vlo,actual_vhi,actual_vowner;
 logic [2:0] entry_page;
 logic [15:0] op_q,offset_q,flag_q,total_q,version_lo,version_hi,session_q,epoch_q,profile_q,next_q;
 logic [15:0] id_owner,id_mode,id_bank,id_session,id_epoch,id_total;
 logic [7:0] id_profile,id_flags;
 logic [31:0] id_version,pending_id,ack_id;
 logic [1:0] pending_role;
 logic pending_new;
 logic [9:0] scrub_count;
 wire trusted=CONFIGURED&&rom_trusted&&hack_plus&&!cpu_rst&&!reset;
 wire live=trusted&&code_protected&&owner_live&&grant_active&&mailbox_armed&&!mailbox_fenced&&expected_owner!=0;
 wire authorized=live&&!irq_context;
 wire wr=cpu_retire&&cpu_mem_write&&!bank_owned;
 wire rd=cpu_retire&&cpu_read_intent&&!cpu_mem_write&&!bank_owned;
 wire page4=selected_page==3'd4;
 wire gate_idle=gate_q==0&&event_q==0&&saved_page_q==0&&saved_d_q==0;
 wire gate_live=gate_q==11&&event_q==23&&saved_page_q=={13'd0,entry_page}&&saved_d_q==~{13'd0,entry_page};
 wire in_transport=page4&&int'(cpu_pc)>=TX_START&&int'(cpu_pc)<TX_END;
 wire in_cancel=page4&&int'(cpu_pc)>=FAIL_PC&&int'(cpu_pc)<STOP_PC;
 wire profile_valid=(expected_profile==1&&total_q==4348)||(expected_profile==2&&total_q==4374)||(expected_profile==3&&total_q==4394);
 wire context_valid=gate_live&&page4&&actual_vowner==expected_owner&&actual_vlo==version_lo&&actual_vhi==version_hi&&owner_q==expected_owner&&(mode_q==1||mode_q==2)&&bank_q<=1&&
    profile_q=={8'd0,expected_profile}&&profile_valid&&flag_q==mode_q+{13'd0,bank_q[0],2'b00}&&
    (version_lo!=0||version_hi!=0)&&session_q!=0&&!session_q[15]&&epoch_q==session_q;
 wire same_identity=!identity||(id_owner==expected_owner&&mode_q==id_mode&&bank_q==id_bank&&
   {version_hi,version_lo}==id_version&&session_q==id_session&&epoch_q==id_epoch&&
   total_q==id_total&&profile_q=={8'd0,id_profile}&&flag_q=={8'd0,id_flags});
 wire [16:0] byte_cursor={cursor_q,1'b0},byte_ready={ready_q,1'b0};
 wire capture_valid=live&&started&&!bad&&context_valid&&same_identity&&lock_q==1&&freeze_q==1&&
   phase_q==1&&marker_q==1&&ready_q!=0&&ready_q<=256&&op_q==1&&
   byte_cursor=={1'b0,offset_q}&&byte_cursor+byte_ready=={1'b0,next_q}&&next_q<=total_q&&
   (ready_q==256||next_q==total_q);
 wire release_valid=live&&started&&!bad&&identity&&context_valid&&same_identity&&lock_q==0&&freeze_q==0&&
   phase_q==2&&marker_q==0&&ready_q==0&&scrub_ok&&op_q==2&&offset_q==total_q&&next_q==total_q;
 wire pending_transport=mailbox_state>=QUEUED&&mailbox_state<=READY&&!pending_new&&
   pending_id!=0&&pending_id==mailbox_request_id;
 wire capture=pending_transport&&pending_role==1&&capture_valid;
 wire release_scope=pending_transport&&pending_role==2&&release_valid;
 wire after_ack=live&&started&&!bad&&identity&&scrub_ok&&release_acked&&actual_vowner==expected_owner&&{actual_vhi,actual_vlo}==id_version&&
   owner_q==id_owner&&expected_owner==id_owner&&mode_q==id_mode&&bank_q==id_bank&&
   lock_q==0&&freeze_q==0&&marker_q==0&&ready_q==0&&mailbox_state==IDLE&&ack_id!=0&&mailbox_request_id==ack_id;
 wire delivered=after_ack&&delivered_q&&gate_idle&&selected_page==entry_page;
 wire draining=after_ack&&!delivered_q;
 assign echo_scope=authorized&&started&&!bad&&gate_live&&page4&&lock_q==1&&freeze_q==1&&
    int'(cpu_pc)>=ECHO_START&&int'(cpu_pc)<ECHO_END;
 assign service_active=authorized&&((in_transport&&(capture_valid||release_valid))||(started&&gate_live&&in_cancel));
 assign scope=capture?3'd1:release_scope?3'd2:delivered?3'd3:draining?3'd4:3'd0;
 assign witness_request_id=scope!=0?mailbox_request_id:32'd0;
 assign delivered_request_id=delivered?ack_id:32'd0;
 assign native_version=scope!=0?id_version:32'd0;
 assign native_session=scope!=0?id_session:16'd0;
 assign freeze_epoch=scope!=0?id_epoch:16'd0;
 assign profile=scope!=0?id_profile:8'd0;
 assign flags=scope!=0?id_flags:8'd0;
 assign offset=capture?offset_q:(scope!=0?id_total:16'd0);
 assign count=capture?byte_ready[15:0]:16'd0;
 assign total=scope!=0?id_total:16'd0;
 assign marker=capture&&marker_q==1;
 assign frozen=capture&&freeze_q==1;
 assign exclusive=capture||release_scope||draining;
 assign scrubbed=(release_scope||draining||delivered)&&scrub_ok;
 // A completed gate can be reused only after its exact delivered return,
 // grant withdrawal, idle/unarmed transport and drained query endpoint.
 // A failed/abandoned gate never recovers from a new grant alone.
 wire clean_withdraw=trusted&&started&&delivered_q&&!bad&&gate_idle&&
    !grant_active&&!mailbox_armed&&!mailbox_fenced&&mailbox_state==IDLE&&witness_drained;
 always_ff @(posedge clk)begin
  if(!trusted||clean_withdraw)begin
   started<=0;bad<=0;identity<=0;scrub_started<=0;scrub_ok<=0;release_acked<=0;delivered_q<=0;
   owner_q<=0;mode_q<=0;bank_q<=0;gate_q<=0;event_q<=0;saved_page_q<=0;saved_d_q<=0;actual_vlo<=0;actual_vhi<=0;actual_vowner<=0;entry_page<=0;lock_q<=0;freeze_q<=0;marker_q<=0;phase_q<=0;cursor_q<=0;ready_q<=0;
   op_q<=0;offset_q<=0;flag_q<=0;total_q<=0;version_lo<=0;version_hi<=0;session_q<=0;epoch_q<=0;profile_q<=0;next_q<=0;
   id_owner<=0;id_mode<=0;id_bank<=0;id_session<=0;id_epoch<=0;id_total<=0;id_profile<=0;id_flags<=0;id_version<=0;
   pending_id<=0;pending_role<=0;pending_new<=0;ack_id<=0;scrub_count<=0;
  end else begin
   if(rd||wr)case(cpu_addr)
    3610:owner_q<=wr?cpu_wdata:cpu_rdata;
    2805:mode_q<=wr?cpu_wdata:cpu_rdata;
    2806:bank_q<=wr?cpu_wdata:cpu_rdata;
    3526:gate_q<=wr?cpu_wdata:cpu_rdata;
    3525:event_q<=wr?cpu_wdata:cpu_rdata;
    3524:saved_page_q<=wr?cpu_wdata:cpu_rdata;
    3523:saved_d_q<=wr?cpu_wdata:cpu_rdata;
    3764:actual_vlo<=wr?cpu_wdata:cpu_rdata;
    3765:actual_vhi<=wr?cpu_wdata:cpu_rdata;
    3766:actual_vowner<=wr?cpu_wdata:cpu_rdata;
    default:begin end
   endcase
   if(wr)case(cpu_addr)
    3780:lock_q<=cpu_wdata;
    3732:freeze_q<=cpu_wdata;
    3738:marker_q<=cpu_wdata;
    3736:phase_q<=cpu_wdata; // compact link remaps sender phase; 3765 is real VHI
    3767:cursor_q<=cpu_wdata;
    3776:ready_q<=cpu_wdata;
    3810:op_q<=cpu_wdata;
    3811:offset_q<=cpu_wdata;
    3812:flag_q<=cpu_wdata;
    3813:total_q<=cpu_wdata;
    3814:version_lo<=cpu_wdata;
    3815:version_hi<=cpu_wdata;
    3816:session_q<=cpu_wdata;
    3817:epoch_q<=cpu_wdata;
    3818:profile_q<=cpu_wdata;
    3819:next_q<=cpu_wdata;
    default:begin end
   endcase
   if(authorized&&cpu_retire&&int'(cpu_pc)==ENTRY_PC&&!started&&gate_idle)begin started<=1;entry_page<=selected_page;end
   if(started&&!live&&!delivered_q)bad<=1;
   if(started&&cpu_retire&&((page4&&int'(cpu_pc)==STOP_PC)||int'(cpu_pc)==GATE_STOP_PC))bad<=1;
   if(started&&lock_q==1&&cpu_retire&&cpu_mem_write&&bank_owned&&cpu_addr[15:12]==4'h7)bad<=1;
   if(started&&identity&&!release_acked&&!same_identity)bad<=1;
   if(started&&wr&&lock_q==1&&((cpu_addr>=14752&&cpu_addr<16384)||(cpu_addr>=2368&&cpu_addr<2784)))bad<=1;
   if(started&&wr&&ready_q!=0&&cpu_addr>=CHUNK_START&&cpu_addr<CHUNK_END)bad<=1;
   if(started&&wr&&phase_q==1&&cpu_addr>=5500&&cpu_addr<STAGE_END&&(cpu_addr<CHUNK_START||cpu_addr>=CHUNK_END))bad<=1;
   if(started&&wr&&scrub_ok&&cpu_addr>=5500&&cpu_addr<STAGE_END)bad<=1;
   if(authorized&&started&&identity&&gate_live&&page4&&cpu_retire&&int'(cpu_pc)==SCRUB_START)begin
    if(lock_q==0&&freeze_q==0&&ready_q==0&&marker_q==0&&phase_q==2)begin scrub_started<=1;scrub_count<=0;scrub_ok<=0;end
    else bad<=1;
   end
   if(authorized&&scrub_started&&gate_live&&page4&&rd&&int'(cpu_pc)==SCRUB_READ)begin
    if(scrub_count<STAGE_WORDS&&cpu_addr==16'd5500+{6'd0,scrub_count}&&cpu_rdata==0)scrub_count<=scrub_count+1'b1;
    else bad<=1;
   end
   if(authorized&&started&&gate_live&&page4&&cpu_retire&&int'(cpu_pc)==SCRUB_END)begin
    if(scrub_started&&scrub_count==STAGE_WORDS&&!bad)begin scrub_ok<=1;scrub_started<=0;end
    else bad<=1;
   end
   if(mailbox_submit_accepted&&wr&&cpu_addr==26304&&cpu_wdata==2&&service_active&&in_transport&&mailbox_state==FILL&&mailbox_words==282)begin
    if(capture_valid||release_valid)begin
     if(!identity)begin
      identity<=1;id_owner<=owner_q;id_mode<=mode_q;id_bank<=bank_q;id_session<=session_q;id_epoch<=epoch_q;
      id_total<=total_q;id_profile<=profile_q[7:0];id_flags<=flag_q[7:0];id_version<={version_hi,version_lo};
     end
     pending_role<=capture_valid?1:2;pending_new<=1;pending_id<=0;
    end
   end
   if(pending_new&&mailbox_state>=QUEUED&&mailbox_state<=READY&&mailbox_request_id!=0)begin
    pending_id<=mailbox_request_id;pending_new<=0;
   end
   if(pending_role!=0&&!pending_new&&mailbox_state>=QUEUED&&mailbox_state<=READY&&pending_id!=mailbox_request_id)bad<=1;
   if(mailbox_ack_accepted&&wr&&cpu_addr==26304&&cpu_wdata==3&&service_active&&in_transport&&mailbox_state==READY&&mailbox_words==62)begin
    if(release_scope)begin release_acked<=1;ack_id<=mailbox_request_id;end
    pending_role<=0;pending_id<=0;pending_new<=0;
   end
   if(release_acked&&mailbox_request_id!=ack_id)bad<=1;
   if(authorized&&cpu_retire&&int'(cpu_pc)==DONE_PC&&after_ack&&gate_idle&&selected_page==entry_page)delivered_q<=1;
  end
 end
endmodule
