// Private ordinary-user intent observer. Retired markers on an exact
// trusted ROM are requests for a file dialog, never a storage grant.
// The input context must be supplied independently by the protected
// app lifecycle/code authority. No MMIO/CDC mapping is implied.
module atlas_native_office_intent_scope #(
 parameter integer KEY_READ_PC=-1, KEY_STORE_PC=-1, KEY_SEQ_PC=-1, APP_KEY_PC=-1,
 APP_EVENT_PC=-1, APP_TOGGLE_PC=-1, APP_EXIT_PC=-1,
 OPEN1=-1,SAVE1=-1,OPEN2=-1,SAVE2=-1,OPEN3=-1,SAVE3=-1
)(
 input logic clk,reset,cpu_rst,rom_trusted,hack_plus,code_protected,
 input logic app_live,irq_context,
 input logic [15:0] expected_owner,
 input logic [7:0] expected_profile,expected_mode,
 input logic expected_bank,
 input logic cpu_retire,cpu_read_intent,cpu_mem_write,bank_owned,
 input logic [14:0] cpu_pc,
 input logic [15:0] cpu_addr,cpu_wdata,cpu_rdata,
 // CPU-clock trusted observer acknowledgment: exact serial only.
 // Not a guest register and not a file command.
 input logic notice_ack,
 input logic [31:0] notice_serial,
 output wire pending,
 output wire [31:0] serial,
 output wire [15:0] owner,key_sequence,
 output wire [7:0] profile,mode,
 output wire bank,save,
 output logic exhausted
);
 localparam bit CFG=KEY_READ_PC>=0&&KEY_SEQ_PC>=0&&KEY_STORE_PC>=0&&APP_KEY_PC>=0&&
    APP_EVENT_PC>=0&&APP_TOGGLE_PC>=0&&APP_EXIT_PC>=0&&
    OPEN1>=0&&SAVE1>=0&&OPEN2>=0&&SAVE2>=0&&OPEN3>=0&&SAVE3>=0&&
    KEY_READ_PC<24576&&KEY_SEQ_PC<24576&&KEY_STORE_PC<24576&&APP_KEY_PC<24576&&
    OPEN1<24576&&SAVE1<24576&&OPEN2<24576&&SAVE2<24576&&OPEN3<24576&&SAVE3<24576&&
    OPEN1!=SAVE1&&OPEN2!=SAVE2&&OPEN3!=SAVE3&&OPEN1!=OPEN2&&OPEN1!=OPEN3&&OPEN2!=OPEN3&&
    SAVE1!=SAVE2&&SAVE1!=SAVE3&&SAVE2!=SAVE3&&OPEN1!=SAVE2&&OPEN1!=SAVE3&&OPEN2!=SAVE1&&OPEN2!=SAVE3&&OPEN3!=SAVE1&&OPEN3!=SAVE2;
 localparam [15:0] KEY_OPEN=146,KEY_SAVE=147;
 wire trusted=CFG&&rom_trusted&&hack_plus&&!cpu_rst&&!reset;
 wire live=trusted&&code_protected&&app_live&&expected_owner!=0&&expected_profile>=1&&expected_profile<=3&&
     (expected_mode==1||expected_mode==2);
 wire auth=live&&!irq_context;
 wire wr=cpu_retire&&cpu_mem_write&&!bank_owned;
 wire rd=cpu_retire&&cpu_read_intent&&!cpu_mem_write&&!bank_owned;
 logic sample_ready,stored,fresh,entered,consumed,pending_q;
 logic [15:0] key_sample,seq_q,owner_q;
 logic [7:0] profile_q,mode_q;
 logic bank_q,save_q;
 logic [31:0] serial_high;
 logic [15:0] sample_owner;
 logic [7:0] sample_profile,sample_mode;
 logic sample_bank;
 wire sample_matching=sample_owner==expected_owner&&sample_profile==expected_profile&&
     sample_mode==expected_mode&&sample_bank==expected_bank;
 wire marker_open=int'(cpu_pc)==OPEN1||int'(cpu_pc)==OPEN2||int'(cpu_pc)==OPEN3;
 wire marker_save=int'(cpu_pc)==SAVE1||int'(cpu_pc)==SAVE2||int'(cpu_pc)==SAVE3;
 wire [7:0] marker_profile=(int'(cpu_pc)==OPEN1||int'(cpu_pc)==SAVE1)?8'd1:
     ((int'(cpu_pc)==OPEN2||int'(cpu_pc)==SAVE2)?8'd2:8'd3);
 wire matching=expected_owner==owner_q&&expected_profile==profile_q&&expected_mode==mode_q&&expected_bank==bank_q;
 assign pending=live&&pending_q&&matching;
 assign serial=pending?serial_high:0;
 assign owner=pending?owner_q:0;
 assign key_sequence=pending?seq_q:0;
 assign profile=pending?profile_q:0;
 assign mode=pending?mode_q:0;
 assign bank=pending&&bank_q;
 assign save=pending&&save_q;
 always_ff @(posedge clk)begin
   if(reset)begin
     sample_ready<=0;stored<=0;fresh<=0;entered<=0;consumed<=0;pending_q<=0;
     key_sample<=0;seq_q<=0;owner_q<=0;profile_q<=0;mode_q<=0;bank_q<=0;save_q<=0;
     sample_owner<=0;sample_profile<=0;sample_mode<=0;sample_bank<=0;
     serial_high<=0;exhausted<=0;
   end else if(!live)begin
     // Withdraw pending notice immediately and clear half an event.
     // Monotonic serial persists across owners until coordinated reset.
     sample_ready<=0;stored<=0;fresh<=0;entered<=0;consumed<=0;pending_q<=0;
   end else begin
     if(pending_q&&(!matching||(notice_ack&&notice_serial==serial_high)))pending_q<=0;
     // Do not migrate half an input event to another app/owner/mode.
     // A real new keyboard read may begin a new event after this.
     if(!sample_matching||irq_context)begin
       sample_ready<=0;stored<=0;fresh<=0;entered<=0;consumed<=0;
     end
     if(auth&&rd&&int'(cpu_pc)==KEY_READ_PC&&cpu_addr==24576)begin
       sample_ready<=1;stored<=0;fresh<=0;entered<=0;consumed<=0;key_sample<=cpu_rdata;
       sample_owner<=expected_owner;sample_profile<=expected_profile;
       sample_mode<=expected_mode;sample_bank<=expected_bank;
     end
     if(auth&&wr&&cpu_addr==25)begin
       stored<=int'(cpu_pc)==KEY_STORE_PC&&sample_ready&&sample_matching&&cpu_wdata==key_sample&&(cpu_wdata==KEY_OPEN||cpu_wdata==KEY_SAVE);
       pending_q<=0;fresh<=0;entered<=0;consumed<=0;
     end
     if(auth&&wr&&cpu_addr==24)begin
       fresh<=int'(cpu_pc)==KEY_SEQ_PC&&stored&&sample_matching;seq_q<=cpu_wdata;pending_q<=0;entered<=0;consumed<=0;stored<=0;sample_ready<=0;
     end
     if(auth&&cpu_retire&&int'(cpu_pc)==APP_KEY_PC)entered<=fresh&&sample_matching;
     if(auth&&wr&&cpu_addr==156)begin
       consumed<=entered&&fresh&&sample_matching&&cpu_wdata==seq_q;
     end
     if(auth&&cpu_retire&&(int'(cpu_pc)==APP_EVENT_PC||int'(cpu_pc)==APP_TOGGLE_PC||int'(cpu_pc)==APP_EXIT_PC))begin
       pending_q<=0;fresh<=0;entered<=0;consumed<=0;
     end
     if(auth&&cpu_retire&&(marker_open||marker_save))begin
       // A marker alone or a forged guest register cannot admit a notice.
       if(fresh&&entered&&consumed&&sample_matching&&marker_profile==expected_profile&&
          ((marker_open&&key_sample==KEY_OPEN)||(marker_save&&key_sample==KEY_SAVE)))begin
         if(serial_high==32'hffffffff)begin exhausted<=1;pending_q<=0;end
         else begin
           serial_high<=serial_high+1'b1;pending_q<=1;owner_q<=expected_owner;
           profile_q<=expected_profile;mode_q<=expected_mode;bank_q<=expected_bank;save_q<=marker_save;
         end
       end
       fresh<=0;entered<=0;consumed<=0;
     end
   end
 end
endmodule
