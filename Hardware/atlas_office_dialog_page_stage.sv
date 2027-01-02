// Source-only bounded OfficeDialog1 catalog page stage. One synchronous
// 104x16 RAM; no CPU RAM access, file effect, physical MMIO or grant.
// The independently authenticated context is local to this CPU clock.
// Ordered HPS write + exact readback + publish; native CPU read-only
// stream is separately qualified and cannot grant storage authority.
module atlas_office_dialog_page_stage(
 input logic clk,rst,trusted_live,
 // {boot,generation,owner,profile,mode,bank,save,serial,ticket,first,rows,keyseq}
 input logic [253:0] trusted_context,
 input logic req_valid,
 output wire req_ready,
 input logic [2:0] req_op, // 1 BEGIN, 2 WORD, 3 READBACK, 4 PUBLISH
 input logic [6:0] req_index,
 input logic [15:0] req_data,
 input logic [253:0] req_context,
 output wire rsp_valid,rsp_ok,
 input logic rsp_ready,
 output wire [2:0] rsp_op,
 output wire [6:0] rsp_index,
 output wire [15:0] rsp_data,
 input logic cpu_scope_live,cpu_req_valid,
 input logic [6:0] cpu_index,
 output wire cpu_req_ready,cpu_rsp_valid,
 input logic cpu_rsp_ready,
 output wire [15:0] cpu_rsp_data,
 input logic cpu_capture_verified,cpu_release,
 output wire cpu_complete,cpu_page_verified,drained,fresh,fault,revoked,
 output wire [2:0] state_code
);
 localparam [2:0] SCRUB=0,IDLE=1,WRITING=2,VERIFY=3,SEALED=4,PUBLISHED=5,COMPLETE=6;
 localparam [6:0] WORDS=104,LAST=103;
 logic [2:0] state;
 logic [253:0] bound;
 logic [31:0] last_serial,last_ticket;
 logic [6:0] count,cpu_count,scrub_index;
 logic [15:0] sum;
 logic fault_q,revoked_q,cpu_started,host_pending,host_ok,host_read,cpu_pending;
 logic [2:0] host_op;
 logic [6:0] host_index;
 logic [15:0] ram_q;
 (* ramstyle = "M10K, no_rw_check" *) logic [15:0] ram[0:103];
 wire [63:0] boot,generation;
 wire [15:0] owner,keyseq;
 wire [7:0] profile,mode;
 wire bank,save;
 wire [31:0] serial,ticket;
 wire [8:0] first;
 wire [2:0] rows;
 assign {boot,generation,owner,profile,mode,bank,save,serial,ticket,first,rows,keyseq}=trusted_context;
 wire [9:0] end_row={1'b0,first}+{7'd0,rows};
 wire context_valid=trusted_live&&boot!=0&&generation!=0&&owner!=0&&profile>=1&&profile<=3&&
    mode==2&&serial!=0&&ticket!=0&&first<=252&&first[1:0]==0&&rows<=4&&end_row<=256&&(rows!=0||first==0);
 wire current=context_valid&&trusted_context==bound;
 wire busy=state!=IDLE&&state!=SCRUB;
 wire lost=busy&&(!current||(cpu_started&&!cpu_scope_live));
 wire request_exact=context_valid&&req_context==trusted_context;
 wire bound_request=request_exact&&current;
 wire fresh_pair=serial>last_serial&&ticket>last_ticket;
 wire [16:0] after_total={1'b0,req_data}-{8'd0,first};
 logic header_ok;
 always_comb begin
  header_ok=1;
  case(req_index)
   0:header_ok=req_data==16'h5044;
   1:header_ok=req_data==1;
   2:header_ok=req_data==serial[15:0];
   3:header_ok=req_data==serial[31:16];
   4:header_ok=req_data==owner;
   5:header_ok=req_data=={8'd0,profile};
   6:header_ok=req_data=={8'd0,mode};
   7:header_ok=req_data=={15'd0,bank};
   8:header_ok=req_data=={15'd0,save};
   9:header_ok=req_data==keyseq;
   10:header_ok=req_data<=256&&((rows==0&&req_data==0)||(rows!=0&&req_data>first&&
      ((after_total>=4&&rows==4)||(after_total<4&&after_total=={14'd0,rows}))));
   11:header_ok=req_data=={7'd0,first};
   12:header_ok=req_data=={13'd0,rows};
   33:header_ok=req_data>=2&&!req_data[15];
   34:header_ok=req_data==0;
   default:header_ok=1;
  endcase
 end
 wire [15:0] sum_next=sum+req_data;
 wire begin_ok=!fault_q&&state==IDLE&&request_exact&&fresh_pair&&req_op==1&&req_index==0&&req_data==0;
 wire write_ok=state==WRITING&&bound_request&&req_op==2&&req_index==count&&count<WORDS&&header_ok&&
    (count!=LAST||sum_next==0);
 wire verify_ok=state==VERIFY&&bound_request&&req_op==3&&req_index==count&&count<WORDS&&req_data==0;
 wire publish_ok=state==SEALED&&bound_request&&req_op==4&&req_index==0&&req_data==0&&count==WORDS;
 wire operation_ok=begin_ok||write_ok||verify_ok||publish_ok;
 assign req_ready=!rst&&state!=SCRUB&&!host_pending;
 wire host_fire=req_valid&&req_ready;
 wire bad_host=host_fire&&busy&&bound_request&&!operation_ok;
 wire host_wr=host_fire&&write_ok&&!lost&&!fault_q;
 wire host_rd=host_fire&&verify_ok&&!lost&&!fault_q;
 assign cpu_req_ready=!rst&&!fault_q&&!lost&&!req_valid&&state==PUBLISHED&&current&&cpu_scope_live&&
    !cpu_pending&&!host_pending&&cpu_count<WORDS&&cpu_index==cpu_count;
 wire cpu_fire=cpu_req_valid&&cpu_req_ready;
 wire bad_cpu=!rst&&state==PUBLISHED&&current&&cpu_scope_live&&cpu_req_valid&&!cpu_pending&&!req_valid&&cpu_index!=cpu_count;
 assign rsp_valid=!rst&&host_pending;
 assign rsp_ok=rsp_valid&&host_ok&&!fault_q&&current&&state!=SCRUB;
 assign rsp_op=rsp_valid?host_op:0;
 assign rsp_index=rsp_valid?host_index:0;
 assign rsp_data=rsp_ok&&host_read?ram_q:0;
 assign cpu_rsp_valid=!rst&&state==PUBLISHED&&current&&cpu_scope_live&&cpu_pending&&!fault_q;
 assign cpu_rsp_data=cpu_rsp_valid?ram_q:0;
 assign cpu_complete=!rst&&state==COMPLETE&&current&&cpu_scope_live&&!fault_q;
 assign cpu_page_verified=cpu_complete&&cpu_capture_verified;
 assign state_code=state;
 assign fault=!rst&&fault_q;
 assign revoked=!rst&&revoked_q;
 assign drained=!rst&&state==IDLE&&!host_pending&&!cpu_pending;
 assign fresh=drained&&!fault_q&&last_serial==0&&last_ticket==0;
 // Single physical port. Host WRITE/READBACK and CPU stream never own
 // the RAM simultaneously; scrub has priority and no data is exported.
 wire scrub_fire=!rst&&state==SCRUB;
 wire [6:0] ram_addr=scrub_fire?scrub_index:(host_wr||host_rd)?count:cpu_count;
 always @(posedge clk)begin
  if(scrub_fire)ram[ram_addr]<=16'd0;
  else if(host_wr)ram[ram_addr]<=req_data;
  else if(host_rd||cpu_fire)ram_q<=ram[ram_addr];
 end
 always_ff @(posedge clk)begin
  if(rst)begin
   state<=SCRUB;bound<=0;last_serial<=0;last_ticket<=0;count<=0;cpu_count<=0;scrub_index<=0;sum<=0;
   fault_q<=0;revoked_q<=0;cpu_started<=0;host_pending<=0;host_ok<=0;host_read<=0;host_op<=0;host_index<=0;cpu_pending<=0;
  end else begin
   if(rsp_valid&&rsp_ready)begin host_pending<=0;host_ok<=0;host_read<=0;end
   if(host_fire)begin
    host_pending<=1;host_ok<=operation_ok&&!lost&&!fault_q;host_read<=host_rd;host_op<=req_op;host_index<=req_index;
   end
   if(state==SCRUB)begin
    if(scrub_index==LAST)begin state<=IDLE;scrub_index<=0;end
    else scrub_index<=scrub_index+1'b1;
   end else if(lost||bad_host||bad_cpu||(busy&&cpu_release&&!cpu_page_verified))begin
    // Lost context never becomes valid again within this generation.
    // Keep a pending transport reply, but permanently mask its data.
    state<=SCRUB;scrub_index<=0;count<=0;cpu_count<=0;sum<=0;cpu_pending<=0;cpu_started<=0;
    host_ok<=0;host_read<=0;
    if(lost)revoked_q<=1;
    if(bad_host||bad_cpu||(busy&&cpu_release&&!cpu_page_verified&&!lost))fault_q<=1;
   end else if(host_fire&&begin_ok)begin
    bound<=trusted_context;last_serial<=serial;last_ticket<=ticket;revoked_q<=0;
    count<=0;cpu_count<=0;sum<=0;cpu_started<=0;state<=WRITING;
   end else if(host_wr)begin
    sum<=sum_next;
    if(count==LAST)begin count<=0;state<=VERIFY;end
    else count<=count+1'b1;
   end else if(host_rd)begin
    count<=count+1'b1;
    if(count==LAST)state<=SEALED;
   end else if(host_fire&&publish_ok)begin
    state<=PUBLISHED;cpu_count<=0;cpu_started<=0;
   end else if(cpu_fire)begin cpu_pending<=1;cpu_started<=1;end
   else if(cpu_rsp_valid&&cpu_rsp_ready)begin
    cpu_pending<=0;cpu_count<=cpu_count+1'b1;
    if(cpu_count==LAST)state<=COMPLETE;
   end else if(cpu_release&&cpu_page_verified)begin
    state<=SCRUB;scrub_index<=0;count<=0;cpu_count<=0;sum<=0;cpu_started<=0;
    host_ok<=0;host_read<=0;
   end
  end
 end
endmodule
