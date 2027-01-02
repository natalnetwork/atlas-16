// Independent CPU-domain retired witness for the source-only native modal.
// The exact ROM pin, admitted page, original AOI1 notice, active owner,
// presentation and modal lifetime must be independently supplied. A
// result is a selection proposal, NEVER file access/overwrite authority.
// No physical address, HPS crossing or guest acknowledgement is defined.
module atlas_native_office_dialog_scope #(
 parameter integer ENTRY=-1,VALID_START=-1,VALID_OK=-1,INIT_SELECTED=-1,PRESENTED=-1,
 KEY_SAMPLE=-1,UP_WRITE=-1,DOWN_WRITE=-1,CHOICE=-1,CANCEL=-1,DENIED=-1,TRAP=-1
)(
 input logic clk,reset,cpu_rst,rom_trusted,hack_plus,code_protected,
 input logic modal_live,notice_pending,page_verified,gate_owned,present_proven,irq_context,
 input logic [31:0] expected_serial,expected_ticket,
 input logic [15:0] expected_owner,
 input logic [7:0] expected_profile,expected_mode,
 input logic expected_bank,expected_save,
 input logic [8:0] expected_first,
 input logic [2:0] expected_rows,
 input logic cpu_retire,cpu_read_intent,cpu_mem_write,
 input logic [14:0] cpu_pc,
 input logic [2:0] selected_page,
 input logic [15:0] cpu_addr,cpu_wdata,cpu_rdata,
 input logic result_ack,
 input logic [31:0] ack_serial,ack_ticket,
 output wire pending,canceled,save,active,visible,bank,
 output wire [31:0] serial,ticket,
 output wire [15:0] owner,
 output wire [7:0] profile,mode,
 output wire [8:0] index
);
 localparam bit CONFIGURED=ENTRY>=24576&&ENTRY<32768&&VALID_START>=24576&&VALID_START<32768&&
  VALID_OK>=24576&&VALID_OK<32768&&INIT_SELECTED>=24576&&INIT_SELECTED<32768&&
  PRESENTED>=24576&&PRESENTED<32768&&KEY_SAMPLE>=24576&&KEY_SAMPLE<32768&&
  UP_WRITE>=24576&&UP_WRITE<32768&&DOWN_WRITE>=24576&&DOWN_WRITE<32768&&
  CHOICE>=24576&&CHOICE<32768&&CANCEL>=24576&&CANCEL<32768&&DENIED>=24576&&DENIED<32768&&TRAP>=24576&&TRAP<32768&&
  VALID_START<VALID_OK&&VALID_OK<INIT_SELECTED&&ENTRY<INIT_SELECTED&&ENTRY!=VALID_START&&ENTRY!=VALID_OK&&
  INIT_SELECTED<PRESENTED&&PRESENTED<KEY_SAMPLE&&KEY_SAMPLE<UP_WRITE&&KEY_SAMPLE<DOWN_WRITE&&UP_WRITE!=DOWN_WRITE&&
  UP_WRITE<CHOICE&&DOWN_WRITE<CHOICE&&UP_WRITE<CANCEL&&DOWN_WRITE<CANCEL&&CHOICE!=CANCEL&&
  DENIED>CHOICE&&DENIED>CANCEL&&TRAP>CHOICE&&TRAP>CANCEL&&DENIED!=TRAP;
 wire [9:0] end_row={1'b0,expected_first}+{7'd0,expected_rows};
 wire live=CONFIGURED&&!reset&&!cpu_rst&&rom_trusted&&hack_plus&&code_protected&&modal_live&&notice_pending&&page_verified&&
  expected_serial!=0&&expected_ticket!=0&&expected_owner!=0&&expected_profile>=1&&expected_profile<=3&&expected_mode==2&&
  expected_rows<=4&&expected_first<=252&&expected_first[1:0]==0&&end_row<=256&&(expected_rows!=0||expected_first==0);
 logic active_q,visible_q,pending_q,cancel_q,started,validated,initialized,armed,fresh;
 logic [31:0] serial_q,ticket_q,serial_high;
 logic [15:0] owner_q,key_q;
 logic [7:0] profile_q,mode_q;
 logic bank_q,save_q;
 logic [8:0] first_q,index_q;
 logic [2:0] rows_q,selected;
 wire matching=expected_serial==serial_q&&expected_ticket==ticket_q&&expected_owner==owner_q&&
   expected_profile==profile_q&&expected_mode==mode_q&&expected_bank==bank_q&&expected_save==save_q&&
   expected_first==first_q&&expected_rows==rows_q;
 assign active=live&&matching&&active_q&&gate_owned;
 assign visible=active&&visible_q&&present_proven;
 assign pending=live&&matching&&pending_q;
 assign serial=pending?serial_q:0;
 assign ticket=pending?ticket_q:0;
 assign owner=pending?owner_q:0;
 assign profile=pending?profile_q:0;
 assign mode=pending?mode_q:0;
 assign bank=pending&&bank_q;
 assign save=pending&&save_q;
 assign canceled=pending&&cancel_q;
 assign index=pending?index_q:0;
 wire local_retire=cpu_retire&&selected_page==0&&!irq_context;
 wire wr=cpu_retire&&cpu_mem_write;
 wire rd=local_retire&&cpu_read_intent&&!cpu_mem_write;
 wire entry=local_retire&&int'(cpu_pc)==ENTRY;
 wire decision=local_retire&&(int'(cpu_pc)==CHOICE||int'(cpu_pc)==CANCEL);
 wire cancel_decision=int'(cpu_pc)==CANCEL;
 wire table_write=wr&&cpu_addr>=3616&&cpu_addr<3720;
 wire status_write=wr&&cpu_addr==3724;
 wire selected_write=wr&&cpu_addr==3726;
 wire choice_good=active&&visible&&fresh&&initialized&&validated&&
   ((cancel_decision&&key_q==140)||(!cancel_decision&&key_q==128&&selected<rows_q));
 always_ff @(posedge clk)begin
  if(reset)begin
   active_q<=0;visible_q<=0;pending_q<=0;cancel_q<=0;started<=0;validated<=0;initialized<=0;armed<=0;fresh<=0;
   serial_q<=0;ticket_q<=0;serial_high<=0;owner_q<=0;key_q<=0;profile_q<=0;mode_q<=0;bank_q<=0;save_q<=0;
   first_q<=0;index_q<=0;rows_q<=0;selected<=0;
  end else if(!live||((active_q||pending_q)&&!matching))begin
   active_q<=0;visible_q<=0;pending_q<=0;started<=0;validated<=0;initialized<=0;armed<=0;fresh<=0;
  end else if(entry)begin
   // Exact nonreplayed admission; a second entry while active/pending
   // invalidates rather than recycling a modal or minted result.
   active_q<=0;visible_q<=0;pending_q<=0;started<=0;validated<=0;initialized<=0;armed<=0;fresh<=0;
   if(!active_q&&!pending_q&&gate_owned&&expected_serial>serial_high)begin
    active_q<=1;serial_high<=expected_serial;serial_q<=expected_serial;ticket_q<=expected_ticket;
    owner_q<=expected_owner;profile_q<=expected_profile;mode_q<=expected_mode;bank_q<=expected_bank;save_q<=expected_save;
    first_q<=expected_first;rows_q<=expected_rows;selected<=0;
   end
  end else if(active_q)begin
   if(!gate_owned||selected_page!=0||table_write||(visible_q&&!present_proven)||
      (local_retire&&(int'(cpu_pc)==TRAP||int'(cpu_pc)==DENIED)))begin
    active_q<=0;visible_q<=0;pending_q<=0;fresh<=0;
   end else if(status_write)begin
    if(local_retire&&int'(cpu_pc)==VALID_START&&cpu_wdata==0&&!started)started<=1;
    else if(local_retire&&int'(cpu_pc)==VALID_OK&&cpu_wdata==1&&started&&!validated)validated<=1;
    else begin active_q<=0;visible_q<=0;fresh<=0;end
   end else if(selected_write)begin
    // The parser owns this word as the bounded per-row counter
    // until its exact success write; it is not yet a selection.
    if(local_retire&&started&&!validated&&int'(cpu_pc)>VALID_START&&int'(cpu_pc)<VALID_OK)begin end
    else if(local_retire&&int'(cpu_pc)==INIT_SELECTED&&validated&&!initialized&&cpu_wdata==0)begin
     initialized<=1;selected<=0;
    end else if(local_retire&&visible&&initialized&&fresh&&
      ((int'(cpu_pc)==UP_WRITE&&key_q==131&&selected!=0&&cpu_wdata=={13'd0,selected}-16'd1)||
       (int'(cpu_pc)==DOWN_WRITE&&key_q==133&&selected+4'd1<{1'b0,rows_q}&&cpu_wdata=={13'd0,selected}+16'd1)))begin
     selected<=cpu_wdata[2:0];visible_q<=0;fresh<=0;
    end else begin active_q<=0;visible_q<=0;fresh<=0;end
   end else if(local_retire&&int'(cpu_pc)==PRESENTED)begin
    if(validated&&initialized&&!visible_q&&present_proven)visible_q<=1;
    else begin active_q<=0;visible_q<=0;fresh<=0;end
   end else if(rd&&int'(cpu_pc)==KEY_SAMPLE&&cpu_addr==24576)begin
    fresh<=0;
    if(visible)begin
     if(cpu_rdata==0)armed<=1;
     else if(armed)begin armed<=0;fresh<=1;key_q<=cpu_rdata;end
    end
   end else if(decision)begin
    active_q<=0;visible_q<=0;fresh<=0;
    if(choice_good)begin pending_q<=1;cancel_q<=cancel_decision;index_q<=cancel_decision?9'h1ff:first_q+{6'd0,selected};end
   end else if(irq_context)fresh<=0;
  end else if(pending_q)begin
   if(decision||(result_ack&&ack_serial==serial_q&&ack_ticket==ticket_q))pending_q<=0;
  end
 end
endmodule
