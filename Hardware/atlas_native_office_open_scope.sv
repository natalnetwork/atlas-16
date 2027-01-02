// Retired-event witness, private ADC1 v3 isolated receive ROM.
// Parameters must be pinned to the exact trusted executable. This is
// not an HPS address map, CDC crossing, or deployed grant authority.
module atlas_native_office_open_scope #(
 parameter integer ENTRY_PC=-1,DONE_PC=-1,STOP_PC=-1,TX_START=-1,TX_END=-1,
 FAIL_PC=-1,ECHO_START=-1,ECHO_END=-1,STAGE_READY=-1,STAGE_WRITE=-1,
 CRC_OK=-1,SCRUB_WORD=-1,SCRUB_DONE=-1
)(
 input logic clk,reset,cpu_rst,rom_trusted,hack_plus,code_protected,
 input logic owner_live,grant_active,irq_context,
 input logic [15:0] expected_owner,
 input logic [7:0] expected_profile,
 input logic cpu_retire,cpu_read_intent,cpu_mem_write,bank_owned,
 input logic [15:0] cpu_addr,cpu_wdata,cpu_rdata,
 input logic [14:0] cpu_pc,
 input logic mailbox_armed,mailbox_fenced,mailbox_submit_accepted,mailbox_ack_accepted,
 input logic [2:0] mailbox_state,
 input logic [8:0] mailbox_words,
 input logic [31:0] mailbox_request_id,
 output wire echo_scope,service_active,
 output wire [2:0] scope,
 output wire [31:0] witness_request_id,delivered_request_id,native_version,candidate_crc,
 output wire [15:0] native_session,freeze_epoch,
 output wire [7:0] profile,mode,
 output wire old_bank,current_bank,exclusive,receiving,scrubbed,crc_verified,
 output wire [15:0] offset,count,total
);
 localparam [2:0] IDLE=0,FILL=1,QUEUED=2,READY=5;
 localparam bit CONFIGURED=ENTRY_PC>=0&&DONE_PC>ENTRY_PC&&STOP_PC>DONE_PC&&STOP_PC<32768&&
  TX_START>ENTRY_PC&&TX_END>TX_START&&FAIL_PC>TX_END&&STOP_PC>FAIL_PC&&
  ECHO_START>ENTRY_PC&&ECHO_END>ECHO_START&&TX_START>ECHO_END&&
  STAGE_READY>ENTRY_PC&&ECHO_START>STAGE_READY&&STAGE_WRITE>TX_START&&TX_END>STAGE_WRITE&&
  CRC_OK>TX_END&&SCRUB_WORD>CRC_OK&&SCRUB_DONE>SCRUB_WORD&&DONE_PC>SCRUB_DONE;
 logic started,bad,identity,stage_ready,verified,scrub_ok,commit_acked,delivered_q,pending_new;
 logic [15:0] owner_q,mode_q,bank_q,marker_q,phase_q,status_q;
 logic [15:0] op_q,offset_q,flag_q,total_q,version_lo,version_hi,session_q,epoch_q,profile_q,next_q,count_q,crc_lo,crc_hi;
 logic [15:0] id_owner,id_mode,id_bank,id_total,id_session,id_epoch;
 logic [7:0] id_profile;
 logic [31:0] id_version,pending_id,ack_id,id_crc;
 logic [1:0] pending_role;
 logic [8:0] stage_words,scrub_words,initial_words;
 wire trusted=CONFIGURED&&rom_trusted&&hack_plus&&!cpu_rst&&!reset;
 wire live=trusted&&code_protected&&owner_live&&grant_active&&mailbox_armed&&!mailbox_fenced&&expected_owner!=0;
 wire authorized=live&&!irq_context;
 wire wr=cpu_retire&&cpu_mem_write&&!bank_owned;
 wire rd=cpu_retire&&cpu_read_intent&&!cpu_mem_write&&!bank_owned;
 wire in_tx=int'(cpu_pc)>=TX_START&&int'(cpu_pc)<TX_END;
 wire in_cancel=int'(cpu_pc)>=FAIL_PC&&int'(cpu_pc)<DONE_PC;
 wire profile_valid=(expected_profile==1&&total_q==260)||(expected_profile==2&&total_q==286)||(expected_profile==3&&total_q==298);
 wire ctx=owner_q==expected_owner&&(mode_q==1||mode_q==2)&&bank_q<=1&&profile_q=={8'd0,expected_profile}&&profile_valid&&
   flag_q==mode_q+{13'd0,bank_q[0],2'b00}&&(version_lo!=0||version_hi!=0)&&session_q!=0&&!session_q[15]&&epoch_q!=0&&!epoch_q[15];
 wire same_id=!identity||(owner_q==id_owner&&expected_owner==id_owner&&mode_q==id_mode&&bank_q==id_bank&&{version_hi,version_lo}==id_version&&session_q==id_session&&
   epoch_q==id_epoch&&profile_q=={8'd0,id_profile}&&total_q==id_total);
 wire chunk_shape=op_q==1&&phase_q==1&&count_q!=0&&count_q<=60&&!count_q[0]&&!offset_q[0]&&
   {1'b0,offset_q}+{1'b0,count_q}=={1'b0,next_q}&&next_q<=total_q&&(count_q==60||next_q==total_q);
 wire commit_shape=op_q==2&&phase_q==2&&count_q==0&&offset_q==total_q&&next_q==total_q&&verified&&
   {crc_hi,crc_lo}==id_crc&&{6'd0,stage_words,1'b0}==total_q;
 wire shape=ctx&&same_id&&stage_ready&&marker_q==3&&!commit_acked;
 wire chunk_ok=live&&started&&!bad&&shape&&chunk_shape&&!verified;
 wire commit_ok=live&&started&&!bad&&shape&&commit_shape;
 wire pending=mailbox_state>=QUEUED&&mailbox_state<=READY&&!pending_new&&pending_id!=0&&pending_id==mailbox_request_id;
 wire capture=pending&&pending_role==1&&chunk_ok;
 wire commit=pending&&pending_role==2&&commit_ok;
 wire after_ack=live&&started&&!bad&&identity&&commit_acked&&owner_q==id_owner&&expected_owner==id_owner&&expected_profile==id_profile&&mailbox_state==IDLE&&ack_id!=0&&mailbox_request_id==ack_id;
 wire draining=after_ack&&!delivered_q;
 wire delivered=after_ack&&delivered_q;
 assign echo_scope=authorized&&started&&!bad&&stage_ready&&marker_q==3&&int'(cpu_pc)>=ECHO_START&&int'(cpu_pc)<ECHO_END;
 assign service_active=authorized&&((in_tx&&(chunk_ok||commit_ok||(after_ack&&cpu_read_intent&&!cpu_mem_write&&cpu_addr==26305)))||(started&&in_cancel));
 assign scope=capture?3'd1:commit?3'd2:delivered?3'd3:draining?3'd4:3'd0;
 assign witness_request_id=scope!=0?mailbox_request_id:32'd0;
 assign delivered_request_id=delivered?ack_id:32'd0;
 assign native_version=scope!=0?id_version:32'd0;
 assign native_session=scope!=0?id_session:16'd0;
 assign freeze_epoch=scope!=0?id_epoch:16'd0;
 assign profile=scope!=0?id_profile:8'd0;
 assign mode=scope!=0?id_mode[7:0]:8'd0;
 assign old_bank=scope!=0&&id_bank[0];
 assign current_bank=scope!=0&&bank_q[0];
 assign exclusive=capture||commit||draining;
 assign receiving=(capture||commit||draining)&&marker_q==3;
 assign scrubbed=(draining||delivered)&&scrub_ok;
 assign crc_verified=(commit||draining||delivered)&&verified;
 assign candidate_crc=crc_verified?id_crc:32'd0;
 assign offset=capture?offset_q:(scope!=0?id_total:16'd0);
 assign count=capture?count_q:16'd0;
 assign total=scope!=0?id_total:16'd0;
 always_ff @(posedge clk)begin
   if(!trusted)begin
     started<=0;bad<=0;identity<=0;stage_ready<=0;verified<=0;scrub_ok<=0;commit_acked<=0;delivered_q<=0;pending_new<=0;
     owner_q<=0;mode_q<=0;bank_q<=0;marker_q<=0;phase_q<=0;status_q<=0;op_q<=0;offset_q<=0;flag_q<=0;total_q<=0;
     version_lo<=0;version_hi<=0;session_q<=0;epoch_q<=0;profile_q<=0;next_q<=0;count_q<=0;crc_lo<=0;crc_hi<=0;
     id_owner<=0;id_mode<=0;id_bank<=0;id_total<=0;id_session<=0;id_epoch<=0;id_profile<=0;id_version<=0;pending_id<=0;ack_id<=0;
     id_crc<=0;pending_role<=0;stage_words<=0;scrub_words<=0;initial_words<=0;
   end else begin
     if(authorized&&cpu_retire&&int'(cpu_pc)==ENTRY_PC&&!started)started<=1;
     if(started&&!live)bad<=1;
     if(started&&identity&&(expected_owner!=id_owner||expected_profile!=id_profile))bad<=1;
     if(started&&cpu_retire&&int'(cpu_pc)==STOP_PC)bad<=1;
     if(rd||wr)case(cpu_addr)
      3610:owner_q<=wr?cpu_wdata:cpu_rdata;
      2805:mode_q<=wr?cpu_wdata:cpu_rdata;
      2806:begin
       if(wr&&started&&identity&&(!commit_acked||cpu_wdata>1||cpu_wdata==id_bank))bad<=1;
       bank_q<=wr?cpu_wdata:cpu_rdata;
      end
      default:begin end
     endcase
     if(wr)case(cpu_addr)
      3786:marker_q<=cpu_wdata;
      3808:phase_q<=cpu_wdata;
      3809:status_q<=cpu_wdata;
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
      3826:crc_lo<=cpu_wdata;
      3827:crc_hi<=cpu_wdata;
      3834:count_q<=cpu_wdata;
      default:begin end
     endcase
     if(started&&wr&&cpu_addr>=5500&&cpu_addr<5649)begin
       if(!stage_ready)begin
         if(initial_words<149&&cpu_addr==16'd5500+{7'd0,initial_words}&&cpu_wdata==0)initial_words<=initial_words+1'b1;
         else bad<=1;
       end else if(!commit_acked)begin
         if(capture&&mailbox_state==READY&&int'(cpu_pc)==STAGE_WRITE&&stage_words<149&&
              cpu_addr==16'd5500+{7'd0,stage_words}&&{6'd0,stage_words,1'b0}<next_q)
           stage_words<=stage_words+1'b1;
         else bad<=1;
       end else if(scrub_ok||cpu_wdata!=0)bad<=1;
     end
     if(started&&authorized&&cpu_retire&&int'(cpu_pc)==STAGE_READY)begin
       if(initial_words==149&&marker_q==3&&phase_q==1&&!bad)stage_ready<=1;
       else bad<=1;
     end
     if(started&&authorized&&cpu_retire&&int'(cpu_pc)==CRC_OK)begin
       if(identity&&!bad&&!commit_acked&&!verified&&mailbox_state==IDLE&&pending_role==0&&marker_q==3&&
          {6'd0,stage_words,1'b0}==id_total&&offset_q==id_total)begin verified<=1;id_crc<={crc_hi,crc_lo};end
       else bad<=1;
     end
     if(mailbox_submit_accepted&&wr&&cpu_addr==26304&&cpu_wdata==2&&service_active&&in_tx&&mailbox_state==FILL&&mailbox_words==282)begin
       if(chunk_ok||commit_ok)begin
         if(!identity)begin
           identity<=1;id_owner<=owner_q;id_mode<=mode_q;id_bank<=bank_q;id_total<=total_q;id_session<=session_q;id_epoch<=epoch_q;
           id_profile<=profile_q[7:0];id_version<={version_hi,version_lo};
         end
         if(chunk_ok&&{6'd0,stage_words,1'b0}!=offset_q)bad<=1;
         pending_role<=chunk_ok?1:2;pending_new<=1;pending_id<=0;
       end
     end
     if(pending_new&&mailbox_state>=QUEUED&&mailbox_state<=READY&&mailbox_request_id!=0)begin
       pending_id<=mailbox_request_id;pending_new<=0;
     end
     if(pending_role!=0&&!pending_new&&mailbox_state>=QUEUED&&mailbox_state<=READY&&pending_id!=mailbox_request_id)bad<=1;
     if(mailbox_ack_accepted&&wr&&cpu_addr==26304&&cpu_wdata==3&&service_active&&in_tx&&mailbox_state==READY&&mailbox_words==62)begin
       if(capture&&{6'd0,stage_words,1'b0}!=next_q)bad<=1;
       if(commit)begin commit_acked<=1;ack_id<=mailbox_request_id;end
       pending_id<=0;pending_role<=0;pending_new<=0;
     end
     if(commit_acked&&mailbox_request_id!=ack_id)bad<=1;
     if(after_ack&&rd&&int'(cpu_pc)==SCRUB_WORD)begin
       if(marker_q==0&&bank_q<=1&&bank_q!=id_bank&&scrub_words<149&&cpu_addr==16'd5500+{7'd0,scrub_words}&&cpu_rdata==0)
         scrub_words<=scrub_words+1'b1;
       else bad<=1;
     end
     if(after_ack&&cpu_retire&&int'(cpu_pc)==SCRUB_DONE)begin
       if(scrub_words==149&&!bad)scrub_ok<=1;
       else bad<=1;
     end
     if(after_ack&&cpu_retire&&int'(cpu_pc)==DONE_PC)begin
       if(scrub_ok&&marker_q==0&&phase_q==4&&status_q==1&&bank_q<=1&&bank_q!=id_bank&&mode_q==id_mode)delivered_q<=1;
       else bad<=1;
     end
   end
 end
endmodule
