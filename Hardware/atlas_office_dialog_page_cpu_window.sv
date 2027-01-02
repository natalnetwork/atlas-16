// Source-only CPU capture window tied to exact retired instructions.
// A read stream is not proof of capture: verify zero destination, actual
// data read, exact local RAM write, exact local readback, then ACK.
// No physical map, guest grant or trusted release is produced here.
module atlas_office_dialog_page_cpu_window #(
 parameter integer BASE=-1,ENTRY=-1,ZERO_PC=-1,INDEX_PC=-1,DATA_PC=-1,
 STORE_PC=-1,READBACK_PC=-1,ACK_PC=-1,EXIT_PC=-1,STOP_PC=-1,
 parameter bit REARM_ENABLED=0
)(
 input logic clk,reset,cpu_rst,rom_trusted,hack_plus,code_protected,
 input logic notice_live,gate_owned,irq_context,
 input logic lifecycle_release,lifecycle_rearm,
 input logic [253:0] context_value,
 input logic cpu_retire,cpu_read_intent,cpu_mem_write,
 input logic [14:0] cpu_pc,
 input logic [2:0] selected_page,
 input logic [15:0] cpu_addr,cpu_wdata,cpu_rdata,
 output logic [15:0] window_rdata,
 output wire stream_scope_live,stream_req_valid,
 output wire [6:0] stream_index,
 input logic stream_req_ready,stream_rsp_valid,
 output wire stream_rsp_ready,
 input logic [15:0] stream_rsp_data,
 input logic stream_complete,
 output wire capture_verified,fault
);
 localparam bit CONFIGURED=BASE>=24577&&BASE<=32764&&ENTRY>=24576&&
  ENTRY<ZERO_PC&&ZERO_PC<INDEX_PC&&INDEX_PC<DATA_PC&&DATA_PC<STORE_PC&&
  STORE_PC<READBACK_PC&&READBACK_PC<ACK_PC&&ACK_PC<EXIT_PC&&EXIT_PC<STOP_PC&&STOP_PC<32768;
 localparam [3:0] WAIT_ENTRY=0,WAIT_ZERO=1,WAIT_INDEX=2,WAIT_DATA=3,WAIT_STORE=4,
  WAIT_READBACK=5,WAIT_ACK=6,DONE=7,RELEASED=8;
 logic [3:0] state;
 logic [31:0] serial_high,ticket_high;logic [127:0] epoch;logic epoch_set;
 logic [253:0] bound;
 logic [6:0] pos;
 logic [15:0] sample;
 logic fault_q;
 wire carrier_live=CONFIGURED&&!reset&&!cpu_rst&&rom_trusted&&hack_plus&&code_protected;
 wire live=carrier_live&&notice_live&&gate_owned&&!irq_context;
 wire fresh=!REARM_ENABLED||(context_value[91:60]>serial_high&&context_value[59:28]>ticket_high&&(!epoch_set||context_value[253:126]==epoch));
 wire release_req=REARM_ENABLED&&lifecycle_release;wire rearm_req=REARM_ENABLED&&lifecycle_rearm;
 wire current=live&&context_value==bound;
 wire active=state!=WAIT_ENTRY&&state!=DONE&&state!=RELEASED;
 wire local_retire=cpu_retire&&selected_page==5&&!irq_context;
 wire wr=cpu_retire&&cpu_mem_write;
 wire rd=cpu_retire&&cpu_read_intent&&!cpu_mem_write;
 wire page_addr=cpu_addr>=3616&&cpu_addr<3720;
 wire port_addr=int'(cpu_addr)>=BASE&&int'(cpu_addr)<BASE+4;
 wire [15:0] destination=16'd3616+{9'd0,pos};
 wire entry=local_retire&&int'(cpu_pc)==ENTRY;
 wire zero_good=local_retire&&rd&&state==WAIT_ZERO&&int'(cpu_pc)==ZERO_PC&&cpu_addr==destination&&cpu_rdata==0;
 wire index_good=local_retire&&wr&&state==WAIT_INDEX&&int'(cpu_pc)==INDEX_PC&&int'(cpu_addr)==BASE+1&&
    cpu_wdata=={9'd0,pos}&&stream_req_ready;
 wire data_good=local_retire&&rd&&state==WAIT_DATA&&int'(cpu_pc)==DATA_PC&&int'(cpu_addr)==BASE+2&&
    stream_rsp_valid&&cpu_rdata==stream_rsp_data;
 wire store_good=local_retire&&wr&&state==WAIT_STORE&&int'(cpu_pc)==STORE_PC&&cpu_addr==destination&&cpu_wdata==sample;
 wire readback_good=local_retire&&rd&&state==WAIT_READBACK&&int'(cpu_pc)==READBACK_PC&&cpu_addr==destination&&cpu_rdata==sample;
 wire ack_good=local_retire&&wr&&state==WAIT_ACK&&int'(cpu_pc)==ACK_PC&&int'(cpu_addr)==BASE+3&&
    cpu_wdata=={9'd0,pos}&&stream_rsp_valid&&stream_rsp_data==sample;
 wire status_read=local_retire&&rd&&int'(cpu_addr)==BASE;
 wire expected_pc=local_retire&&(int'(cpu_pc)==ZERO_PC||int'(cpu_pc)==INDEX_PC||int'(cpu_pc)==DATA_PC||
    int'(cpu_pc)==STORE_PC||int'(cpu_pc)==READBACK_PC||int'(cpu_pc)==ACK_PC);
 wire step_good=zero_good||index_good||data_good||store_good||readback_good||ack_good;
 // Anything unexpected in protected page RAM or the relative port
 // revokes capture, including foreign writes after the last ACK.
 wire bad_active=active&&(selected_page!=5||(cpu_retire&&(!local_retire||entry||int'(cpu_pc)==STOP_PC||int'(cpu_pc)==EXIT_PC||
    ((rd||wr)&&page_addr&&!step_good)||((rd||wr)&&port_addr&&!status_read&&!step_good)||(expected_pc&&!step_good))));
 // Do not feed bad_active into stream_scope_live combinationally:
 // readiness/data depend on scope; fault is latched at retirement.
 wire bad_done=state==DONE&&((wr&&page_addr)||entry||((rd||wr)&&port_addr&&!status_read));
 assign fault=!reset&&fault_q;
 assign stream_scope_live=current&&!fault_q&&state!=WAIT_ENTRY&&state!=RELEASED&&(!active||selected_page==5);
 assign stream_req_valid=stream_scope_live&&index_good;
 assign stream_index=pos;
 assign stream_rsp_ready=stream_scope_live&&ack_good;
 assign capture_verified=stream_scope_live&&state==DONE&&stream_complete&&!bad_done;
 wire release_ok=state==DONE&&capture_verified;
 wire rearm_ok=state==RELEASED&&carrier_live&&!irq_context&&!notice_live&&!gate_owned&&!stream_complete&&!stream_rsp_valid;
 always_comb begin
  window_rdata=0;
  if(!reset&&selected_page==5&&!irq_context&&port_addr)begin
   if(int'(cpu_addr)==BASE)
    window_rdata={12'd0,fault_q,(capture_verified),stream_scope_live&&state==WAIT_DATA&&stream_rsp_valid,
      stream_scope_live&&state==WAIT_INDEX&&stream_req_ready};
   else if(int'(cpu_addr)==BASE+2&&stream_scope_live&&state==WAIT_DATA&&stream_rsp_valid)
    window_rdata=stream_rsp_data;
  end
 end
 always_ff @(posedge clk) begin
  if(reset)begin state<=WAIT_ENTRY;bound<=0;pos<=0;sample<=0;fault_q<=0;serial_high<=0;ticket_high<=0;epoch<=0;epoch_set<=0;end
  else if(!fault_q)begin
   if(release_req||rearm_req)begin
    if(release_req&&!rearm_req&&release_ok)begin state<=RELEASED;sample<=0;end
    else if(rearm_req&&!release_req&&rearm_ok)begin state<=WAIT_ENTRY;bound<=0;pos<=0;sample<=0;end
    else fault_q<=1;
   end else if(state==RELEASED)begin
    // The admission scope now owns native-page cleanup. No live staged
    // data may return; a second entry before coordinated rearm fences.
    if(!carrier_live||entry||(cpu_retire&&(rd||wr)&&port_addr))fault_q<=1;
   end else if(state==WAIT_ENTRY)begin
    if(entry&&live&&fresh)begin bound<=context_value;state<=WAIT_ZERO;pos<=0;
     if(REARM_ENABLED)begin serial_high<=context_value[91:60];ticket_high<=context_value[59:28];epoch<=context_value[253:126];epoch_set<=1;end
    end else if(REARM_ENABLED&&entry&&live&&!fresh)fault_q<=1;
    else if(cpu_retire&&((wr&&page_addr&&selected_page==5)||((rd||wr)&&port_addr)))fault_q<=1;
   end else if(!current||bad_active||bad_done)begin fault_q<=1;sample<=0;end
   else if(zero_good)state<=WAIT_INDEX;
   else if(index_good)state<=WAIT_DATA;
   else if(data_good)begin sample<=stream_rsp_data;state<=WAIT_STORE;end
   else if(store_good)state<=WAIT_READBACK;
   else if(readback_good)state<=WAIT_ACK;
   else if(ack_good)begin
    sample<=0;
    if(pos==103)state<=DONE;
    else begin pos<=pos+1'b1;state<=WAIT_ZERO;end
   end
  end
 end
endmodule
