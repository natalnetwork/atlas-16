// Private pre-integration prototype: autonomous fixed-frame mover in
// file transport clock domain. No arbitrary address or length, and no
// physical mapping. Future CDC owner controller owns the local packed
// memory and proves exact host read/write counts before start_reply.
module atlas_file_bulk_mover(
 input logic clk,rst,trusted_live,stop,clear,
 input logic [63:0] trusted_boot,trusted_lease,
 input logic [15:0] trusted_owner,
 input logic start_capture,start_reply,
 input logic [31:0] start_id,
 input logic armed,
 input logic [2:0] state_code,
 input logic req_valid,
 input logic [63:0] req_boot,req_lease,
 input logic [15:0] req_owner,
 input logic [31:0] req_id,
 input logic [8:0] cpu_words,host_words,
 output logic host_cmd_valid,
 output logic [2:0] host_cmd,
 output logic [63:0] host_boot,host_lease,
 output logic [31:0] host_id,
 input logic host_cmd_ready,
 output logic host_io_valid,host_io_write,
 output logic [15:0] host_wdata,
 input logic host_io_ready,host_rvalid,
 input logic [15:0] host_rdata,
 input logic host_rejected,
 output logic capture_write,
 output logic [7:0] capture_index,
 output logic [31:0] capture_data,
 output logic capture_done,
 output logic response_read,
 output logic [4:0] response_index,
 input logic response_valid,
 input logic [4:0] response_read_index,
 input logic [31:0] response_data,
 output logic published,publish_edge,busy,fault,revoke
);
 localparam [3:0] IDLE=0,CLAIM=1,READ_REQ=2,READ_TAKE=3,CAPTURED=4,
                  BEGIN_RSP=5,MEM_REQ=6,MEM_TAKE=7,WRITE_LOW=8,WRITE_HIGH=9,
                  PUBLISH=10,CHECK_PUB=11,WAIT_ACK=12,BAD=13;
 logic[3:0] state;
 logic [63:0] boot,lease;
 logic [15:0] owner,low_word;
 logic [31:0] id,packed_word;
 logic [8:0] count;
 logic [5:0] sent;
 wire external_exact=trusted_live&&trusted_boot!=0&&trusted_lease!=0&&trusted_owner!=0&&
                     req_boot==trusted_boot&&req_lease==trusted_lease&&req_owner==trusted_owner;
 wire bound=external_exact&&req_boot==boot&&req_lease==lease&&req_owner==owner&&req_id==id;
 wire invalid_start=(start_capture&&state!=IDLE)||(start_reply&&state!=CAPTURED)||(start_capture&&start_reply);
 wire qualified=!rst&&!stop&&armed&&bound&&state!=BAD&&!invalid_start;
 wire capture_valid=qualified&&!host_rejected&&state_code==3&&cpu_words==282&&host_rvalid&&host_words==count+1;
 wire response_phase=qualified&&!host_rejected&&state_code==4&&cpu_words==282&&host_words==sent;
 assign host_boot=boot;assign host_lease=lease;assign host_id=id;
 assign host_cmd_valid=qualified&&((state==CLAIM&&state_code==2&&req_valid&&cpu_words==282&&host_words==0)||
                 (state==BEGIN_RSP&&state_code==3&&host_words==282&&cpu_words==282)||
                 (state==PUBLISH&&state_code==4&&host_words==62&&sent==62));
 assign host_cmd=state==CLAIM?3'd1:state==BEGIN_RSP?3'd2:3'd3;
 assign host_io_valid=qualified&&((state==READ_REQ&&state_code==3&&cpu_words==282&&host_words==count)||
                                ((state==WRITE_LOW||state==WRITE_HIGH)&&response_phase));
 assign host_io_write=state==WRITE_LOW||state==WRITE_HIGH;
 assign host_wdata=state==WRITE_HIGH?packed_word[31:16]:packed_word[15:0];
 assign capture_write=state==READ_TAKE&&capture_valid&&count[0];
 assign capture_index=count[8:1];assign capture_data=capture_write?{host_rdata,low_word}:32'b0;
 assign capture_done=qualified&&state==CAPTURED;
 assign response_read=state==MEM_REQ&&response_phase;
 assign response_index=sent[5:1];
 assign published=qualified&&state==WAIT_ACK;
 // Coherent accepted-PUBLISH edge snapshot before the guest can
 // advance its read counter; the bridge captures it on this edge.
 assign publish_edge=qualified&&state==CHECK_PUB&&state_code==5&&host_words==62&&cpu_words==0;
 assign busy=state!=IDLE&&state!=BAD&&state!=CAPTURED&&state!=WAIT_ACK;
 assign fault=state==BAD;
 // The actual owner control plane still dominates independently.
 // Even loss before the state update masks all effectful strobes.
 assign revoke=!rst&&(stop||!trusted_live||fault||
                (state!=IDLE&&state!=BAD&&!bound));
 always_ff @(posedge clk)begin
  if(rst)begin
   state<=IDLE;boot<=0;lease<=0;owner<=0;id<=0;low_word<=0;packed_word<=0;count<=0;sent<=0;
  end else if(state==BAD)begin
   if(clear&&!armed&&!req_valid&&cpu_words==0&&host_words==0&&(state_code==0||state_code==6))begin
    state<=IDLE;boot<=0;lease<=0;owner<=0;id<=0;low_word<=0;packed_word<=0;count<=0;sent<=0;
   end
  end else if(state!=IDLE&&(!qualified||host_rejected))state<=BAD;
  else if(invalid_start)state<=BAD;
  else case(state)
   IDLE:if(start_capture)begin
    if(!stop&&armed&&external_exact&&start_id!=0&&start_id==req_id&&req_valid&&state_code==2&&cpu_words==282&&host_words==0)begin
     boot<=req_boot;lease<=req_lease;owner<=req_owner;id<=req_id;count<=0;sent<=0;low_word<=0;packed_word<=0;state<=CLAIM;
    end else state<=BAD;
   end
   CLAIM:state<=host_cmd_valid&&host_cmd_ready?READ_REQ:BAD;
   READ_REQ:state<=host_io_valid&&host_io_ready?READ_TAKE:BAD;
   READ_TAKE:if(capture_valid)begin
    if(!count[0])low_word<=host_rdata;else low_word<=0;
    count<=count+1'b1;state<=count==281?CAPTURED:READ_REQ;
   end else state<=BAD;
   CAPTURED:if(start_reply)begin
    if(start_id==id&&state_code==3&&cpu_words==282&&host_words==282&&count==282)begin sent<=0;state<=BEGIN_RSP;end
    else state<=BAD;
   end
   BEGIN_RSP:state<=host_cmd_valid&&host_cmd_ready?MEM_REQ:BAD;
   MEM_REQ:state<=response_read?MEM_TAKE:BAD;
   MEM_TAKE:if(response_phase&&response_valid&&response_read_index==response_index&&!sent[0])begin
    packed_word<=response_data;state<=WRITE_LOW;
   end else state<=BAD;
   WRITE_LOW:if(host_io_valid&&host_io_ready)begin sent<=sent+1'b1;state<=WRITE_HIGH;end else state<=BAD;
   WRITE_HIGH:if(host_io_valid&&host_io_ready)begin
    sent<=sent+1'b1;packed_word<=0;state<=sent==61?PUBLISH:MEM_REQ;
   end else state<=BAD;
   PUBLISH:state<=host_cmd_valid&&host_cmd_ready?CHECK_PUB:BAD;
   CHECK_PUB:state<=state_code==5&&host_words==62&&cpu_words==0?WAIT_ACK:BAD;
   WAIT_ACK:if(state_code==0&&cpu_words==0&&host_words==0)begin
    state<=IDLE;boot<=0;lease<=0;owner<=0;id<=0;count<=0;sent<=0;low_word<=0;packed_word<=0;
   end else if(state_code!=5||host_words!=62||cpu_words>62)state<=BAD;
   default:state<=BAD;
  endcase
 end
endmodule
