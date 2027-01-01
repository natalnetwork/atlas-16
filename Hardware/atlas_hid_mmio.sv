// AFSM v5 reserved-word extension, source-only. Typed HID command path
// with independent staging and sequence; no raw mailbox address or reset.
// A malformed/replayed HID operation permanently fences HID until the
// surrounding trusted configuration resets, not the file/loader state.
module atlas_hid_mmio(
 input logic clk,rst,permit,accept,read_en,write_en,
 input logic [4:0] address,
 input logic [3:0] byteenable,
 input logic [31:0] wdata,
 output logic [31:0] rdata,
 output wire [15:0] key,
 output wire [31:0] mouse_packed,
 output wire [13:0] mouse_sequence,
 output wire mouse_valid
);
 localparam [4:0] CAP=23,STATUS=24,STAGE_KEY=25,STAGE_MOUSE=26,COMMAND=27,NEXT=28,LAST=29,RESULT=30;
 localparam [7:0] OP_KEY=1,OP_MOUSE=2;
 localparam [2:0] ACCEPTED=1,DENIED=2,MALFORMED=3,LOST=4;
 logic sticky_fault,staged;logic [7:0] staged_op;
 logic [31:0] staged_data;
 logic [23:0] next_sequence,last_sequence;
 logic [2:0] result;
 wire gate_ready,gate_rejected;
 logic seen_permit,lost_pulse;
 wire lost_raw=rst||!permit;
 // A subcycle withdrawal cannot leave staged input or authorize its replay.
 always_ff @(posedge clk or posedge lost_raw)begin
    if(lost_raw)lost_pulse<=1;else lost_pulse<=0;
 end
 wire permit_lost=seen_permit&&lost_pulse;
 wire active_permit=permit&&!sticky_fault&&!permit_lost;
 wire full_access=byteenable==4'hf&&!(read_en&&write_en);
 wire key_ok=staged_data[31:16]==0&&(staged_data[15:0]==0||staged_data[15:0]==9||
       (staged_data[15:0]>=16'd32&&staged_data[15:0]<=16'd126)||
       (staged_data[15:0]>=16'd128&&staged_data[15:0]<=16'd152));
 wire mouse_ok=staged_data[31:24]==8'ha6&&staged_data[9:0]<10'd854&&staged_data[18:10]<9'd480&&
       (staged_data[23]||staged_data[22:19]==0);
 wire valid_command=accept&&write_en&&full_access&&address==COMMAND&&gate_ready&&staged&&
    next_sequence!=24'hffffff&&wdata[31:8]==next_sequence&&wdata[7:0]==staged_op&&
    ((staged_op==OP_KEY&&key_ok)||(staged_op==OP_MOUSE&&mouse_ok));
 atlas_hid_gate input_gate(.clk(clk),.rst(rst),.permit(active_permit),
    .key_write(valid_command&&staged_op==OP_KEY),.mouse_write(valid_command&&staged_op==OP_MOUSE),
    .key_data(staged_data),.mouse_data(staged_data),.key(key),.mouse_packed(mouse_packed),
    .mouse_sequence(mouse_sequence),.mouse_valid(mouse_valid),.rejected(gate_rejected),.ready(gate_ready));
 // The surrounding AFSM configuration continuity latch must prevent a
 // dropped permit from returning to a live configuration. Keep a separate
 // local sticky fault when a previously qualified HID lease is withdrawn.
 always_ff @(posedge clk or posedge rst)begin
    if(rst)begin sticky_fault<=0;seen_permit<=0;staged<=0;staged_op<=0;staged_data<=0;next_sequence<=1;last_sequence<=0;result<=0;end
    else begin
       if(gate_ready)seen_permit<=1;
       if(permit_lost||gate_rejected)begin sticky_fault<=1;staged<=0;result<=LOST;end
       else if(accept&&!sticky_fault)begin
          if(!full_access)begin sticky_fault<=1;staged<=0;result<=MALFORMED;end
          else if(write_en)begin
             if(!gate_ready)begin staged<=0;result<=DENIED;end
             else case(address)
                STAGE_KEY,STAGE_MOUSE:if(staged)begin sticky_fault<=1;staged<=0;result<=MALFORMED;end
                  else begin staged<=1;staged_op<=address==STAGE_KEY?OP_KEY:OP_MOUSE;staged_data<=wdata;result<=0;end
                COMMAND:if(valid_command)begin staged<=0;last_sequence<=next_sequence;next_sequence<=next_sequence+1'b1;result<=ACCEPTED;end
                  else begin sticky_fault<=1;staged<=0;result<=MALFORMED;end
                default:begin sticky_fault<=1;staged<=0;result<=MALFORMED;end
             endcase
          end
       end
    end
 end
 always_comb begin
    rdata=0;
    if(accept&&read_en&&full_access)case(address)
      CAP:rdata=32'h35444948; // HID5
      STATUS:rdata={28'b0,mouse_valid,staged,(sticky_fault||permit_lost),gate_ready};
      NEXT:rdata={8'b0,next_sequence};
      LAST:rdata={8'b0,last_sequence};
      RESULT:rdata={29'b0,result};
      default:;
    endcase
 end
endmodule
