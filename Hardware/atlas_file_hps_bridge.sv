// Source-only relative HPS window for trusted file controller.
// Separate CPU/HPS clocks, coordinated reset, bundled data CDC.
// Not a physical address allocation, Qsys component or owner authority.
module atlas_file_hps_bridge(
 input logic h_clk,cpu_clk,reset,h_access,
 input logic owner_live,owner_recovered,
 input logic [63:0] owner_boot,owner_lease,
 input logic [15:0] owner_id,
 input logic [4:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output logic avs_waitrequest,
 input logic cpu_cmd_valid,
 input logic [2:0] cpu_cmd,
 input logic cpu_io_valid,cpu_io_write,
 input logic [15:0] cpu_wdata,
 output logic cpu_io_ready,cpu_rvalid,
 output logic [15:0] cpu_rdata,
 output logic cpu_rejected,
 output logic [8:0] cpu_words,
 output logic armed,
 output logic [2:0] state_code,
 output logic fenced,req_valid,
 output logic [63:0] req_boot,req_lease,
 output logic [15:0] req_owner,
 output logic [31:0] req_id
);
 localparam logic [31:0] CAP=32'h4146534d,GO=32'h474f2121,CLR=32'h434c5221;
 // "AFSM" relative candidate marker. Distinct from guest file aperture.
 localparam logic [2:0] SNAP=0,ARM=1,CLAIM=2,READ=3,RBEGIN=4,WRITE=5,PUBLISH=6,REVOKE=7;
 (* async_reg = "true" *) logic [1:0] h_release,d_release;
 wire h_up=h_release[1]&&!reset,d_up=d_release[1]&&!reset;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;else h_release<={h_release[0],1'b1};
 end
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)d_release<=0;else d_release<={d_release[0],1'b1};
 end
 logic stop_req;
 wire stop_effective=stop_req||!h_access||!h_up;
 (* async_reg = "true" *) logic [1:0] stop_sync,stop_return,d_drain_return;
 wire d_stop=stop_sync[1]||!d_up;
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)stop_sync<=2'b11;
  else if(!d_up)stop_sync<=2'b11;
  else stop_sync<={stop_sync[0],stop_effective};
 end
 logic h_drained,d_drained;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)begin stop_return<=0;d_drain_return<=0;end
  else if(!h_up)begin stop_return<=0;d_drain_return<=0;end
  else begin stop_return<={stop_return[0],d_stop};d_drain_return<={d_drain_return[0],d_drained};end
 end
 // Exactly one staged command and one outstanding accepted-edge result.
 logic [7:0] stage_mask;
 logic [31:0] seq_next,stage_seq,stage_id;
 logic [2:0] stage_action;
 logic [15:0] stage_owner,stage_word;
 logic [63:0] stage_boot,stage_lease;
 logic pending,outstanding,discard,bus_fault;
 wire [226:0] h_payload={stage_seq,stage_action,stage_word,stage_boot,stage_lease,stage_owner,stage_id};
 wire h_req_ready,h_rsp_valid,c_req_valid,c_req_ready,c_rsp_valid,c_rsp_ready;
 wire [226:0] c_payload;
 wire [255:0] h_reply,c_reply;
 wire h_idle=h_up&&h_drained&&!pending&&!outstanding;
 wire bridge_quiet=h_idle&&d_drain_return[1]&&stop_effective&&stop_return[1];
 wire can_submit=h_access&&h_idle&&!bus_fault&&seq_next!=0;
 wire visible=h_up&&h_access&&outstanding&&!pending&&!discard&&h_rsp_valid;
 wire full_write=avs_write&&!avs_read&&avs_byteenable==4'hf;
 wire ack_ok=full_write&&avs_address==17&&visible&&avs_writedata==h_reply[255:224];
 wire consume=h_up&&h_rsp_valid&&(ack_ok||discard||!h_access);
 assign avs_waitrequest=1'b0; // source-only zero-wait relative window
 atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(227),.RESPONSE_BITS(256)) channel(
  .h_clk(h_clk),.d_clk(cpu_clk),.reset(reset),.h_stop(!h_up||!h_access),
  .h_req_valid(pending&&h_access&&h_up),.h_req_ready(h_req_ready),.h_req_payload(h_payload),
  .h_rsp_valid(h_rsp_valid),.h_rsp_ready(consume),.h_rsp_payload(h_reply),.h_drained(h_drained),
  .d_req_valid(c_req_valid),.d_req_ready(c_req_ready),.d_req_payload(c_payload),
  .d_rsp_valid(c_rsp_valid),.d_rsp_ready(c_rsp_ready),.d_rsp_payload(c_reply),.d_drained(d_drained));
 task automatic clear_stage;
  begin
   stage_mask<=0;stage_seq<=0;stage_id<=0;stage_action<=0;stage_owner<=0;stage_word<=0;stage_boot<=0;stage_lease<=0;
  end
 endtask
 always @* begin
  avs_readdata=0;
  if(h_up&&avs_read&&!avs_write&&avs_byteenable==4'hf)begin
   case(avs_address)
    0:avs_readdata=CAP;
    1:begin
     avs_readdata[0]=h_access;avs_readdata[1]=can_submit;avs_readdata[2]=visible;avs_readdata[3]=bus_fault;
     avs_readdata[4]=stop_effective;avs_readdata[5]=stop_return[1];avs_readdata[6]=bridge_quiet;
     avs_readdata[7]=pending;avs_readdata[8]=outstanding;
    end
    2:if(h_access)avs_readdata=seq_next;
    3:if(h_access)avs_readdata={24'b0,stage_mask};
    20:if(visible)avs_readdata=h_reply[255:224]; // sequence
    21:if(visible)avs_readdata=h_reply[191:160]; // boot low
    22:if(visible)avs_readdata=h_reply[223:192]; // boot high
    23:if(visible)avs_readdata=h_reply[127:96]; // lease low
    24:if(visible)avs_readdata=h_reply[159:128]; // lease high
    25:if(visible)avs_readdata=h_reply[79:48]; // request ID
    26:if(visible)avs_readdata={h_reply[47:32],h_reply[95:80]}; // read word, owner
    27:if(visible)avs_readdata=h_reply[31:0]; // coherent snapshot
    default:avs_readdata=0;
   endcase
  end
 end
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)begin
   clear_stage();seq_next<=1;stop_req<=1;pending<=0;outstanding<=0;discard<=0;bus_fault<=0;
  end else if(!h_up)begin
   clear_stage();seq_next<=1;stop_req<=1;pending<=0;outstanding<=0;discard<=0;bus_fault<=0;
  end else begin
   if(pending&&h_req_ready&&h_access)pending<=0;
   if(consume)begin outstanding<=0;pending<=0;discard<=0;clear_stage();end
   if(!h_access)begin
    // Stop dominates immediately on the host side, then crosses the
    // independent CPU stop synchronizer. Discard in-flight status only
    // when actually returned; no stale response on access restoration.
    stop_req<=1;bus_fault<=1;
    if(pending)begin pending<=0;outstanding<=0;discard<=0;clear_stage();end
    else if(outstanding&&!consume)discard<=1;
    else if(!outstanding)clear_stage();
   end else if(avs_write)begin
    if(!full_write)bus_fault<=1;
    else if(avs_address==18)begin
     if(avs_writedata==1)stop_req<=1;
     else if(avs_writedata==0&&bridge_quiet&&!bus_fault)stop_req<=0;
     else bus_fault<=1;
    end else if(avs_address==17)begin
     if(!ack_ok)bus_fault<=1;
    end else if(outstanding||pending)bus_fault<=1;
    else case(avs_address)
     8:if(avs_writedata[15:3]==0)begin stage_action<=avs_writedata[2:0];stage_word<=avs_writedata[31:16];stage_mask[0]<=1;end
       else bus_fault<=1;
     9:begin stage_boot[31:0]<=avs_writedata;stage_mask[1]<=1;end
     10:begin stage_boot[63:32]<=avs_writedata;stage_mask[2]<=1;end
     11:begin stage_lease[31:0]<=avs_writedata;stage_mask[3]<=1;end
     12:begin stage_lease[63:32]<=avs_writedata;stage_mask[4]<=1;end
     13:if(avs_writedata[31:16]==0)begin stage_owner<=avs_writedata[15:0];stage_mask[5]<=1;end
        else bus_fault<=1;
     14:begin stage_id<=avs_writedata;stage_mask[6]<=1;end
     15:begin stage_seq<=avs_writedata;stage_mask[7]<=1;end
     16:if(avs_writedata==GO&&can_submit&&stage_mask==8'hff&&stage_seq==seq_next)begin
          pending<=1;outstanding<=1;seq_next<=seq_next+1'b1;
        end else bus_fault<=1;
     19:if(avs_writedata==CLR&&bridge_quiet)begin clear_stage();bus_fault<=0;end
        else bus_fault<=1;
     default:bus_fault<=1;
    endcase
   end
  end
 end

 // Device-side command is captured, executed for exactly one edge,
 // then the *result of that edge* is captured before a subsequent guest
 // edge can alter the state. The snapshot is immutable through CDC/ACK.
 localparam logic [1:0] E_IDLE=0,E_EXEC=1,E_CAPTURE=2,E_REPLY=3;
 logic [1:0] ep;
 logic [31:0] e_seq,e_id;
 logic [2:0] e_action;
 logic [15:0] e_word,e_owner;
 logic [63:0] e_boot,e_lease;
 logic local_deny;
 logic [255:0] e_reply;
 assign c_req_ready=d_up&&ep==E_IDLE;
 assign c_rsp_valid=d_up&&ep==E_REPLY;
 assign c_reply=e_reply;
 wire auth=owner_live&&owner_boot!=0&&owner_lease!=0&&owner_id!=0;
 wire owner_match=e_boot==owner_boot&&e_lease==owner_lease&&e_owner==owner_id;
 wire existing_match=req_boot==owner_boot&&req_lease==owner_lease&&req_owner==owner_id;
 wire execute=d_up&&ep==E_EXEC;
 wire permitted=auth&&!d_stop&&owner_match;
 wire arm_pulse=execute&&e_action==ARM&&permitted&&owner_recovered&&e_id==0&&e_word==0;
 wire host_pulse=execute&&permitted&&e_word==0&&
                  (e_action==CLAIM||e_action==RBEGIN||e_action==PUBLISH);
 wire host_data=execute&&permitted&&(e_action==WRITE||(e_action==READ&&e_word==0));
 wire revoke=d_stop||!auth||(armed&&!existing_match)||(execute&&e_action==REVOKE);
 wire [2:0] hcmd=e_action==CLAIM?3'd1:e_action==RBEGIN?3'd2:3'd3;
 wire arm_ready,host_cmd_ready,host_io_ready,host_rvalid,host_rejected;
 wire [15:0] host_rdata;
 wire [8:0] host_words;
 atlas_file_transport transport(
  .clk(cpu_clk),.rst(!d_up),.trusted_arm_valid(arm_pulse),.trusted_recovered(owner_recovered),
  .trusted_boot(e_boot),.trusted_lease(e_lease),.trusted_owner(e_owner),.trusted_arm_ready(arm_ready),
  .trusted_revoke(revoke),.armed(armed),.state_code(state_code),.fenced(fenced),.req_valid(req_valid),
  .req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),
  .cpu_cmd_valid(cpu_cmd_valid),.cpu_cmd(cpu_cmd),.cpu_io_valid(cpu_io_valid),.cpu_io_write(cpu_io_write),
  .cpu_wdata(cpu_wdata),.cpu_io_ready(cpu_io_ready),.cpu_rvalid(cpu_rvalid),.cpu_rdata(cpu_rdata),
  .cpu_rejected(cpu_rejected),.cpu_words(cpu_words),
  .host_cmd_valid(host_pulse),.host_cmd(hcmd),.host_boot(e_boot),.host_lease(e_lease),.host_id(e_id),
  .host_cmd_ready(host_cmd_ready),.host_io_valid(host_data),.host_io_write(e_action==WRITE),.host_wdata(e_word),
  .host_io_ready(host_io_ready),.host_rvalid(host_rvalid),.host_rdata(host_rdata),
  .host_rejected(host_rejected),.host_words(host_words));
 wire quiet_sample=d_stop&&!armed&&!req_valid&&!host_rvalid&&cpu_words==0&&host_words==0&&
                   (state_code==0||state_code==6);
 wire rejected_sample=local_deny||host_rejected;
 wire [31:0] stat={6'b0,host_words,cpu_words,quiet_sample,rejected_sample,host_rvalid,req_valid,armed,state_code};
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)begin ep<=E_IDLE;e_seq<=0;e_id<=0;e_action<=0;e_word<=0;e_owner<=0;e_boot<=0;e_lease<=0;local_deny<=0;e_reply<=0;end
  else if(!d_up)begin ep<=E_IDLE;e_seq<=0;e_id<=0;e_action<=0;e_word<=0;e_owner<=0;e_boot<=0;e_lease<=0;local_deny<=0;e_reply<=0;end
  else case(ep)
   E_IDLE:if(c_req_valid&&c_req_ready)begin
     {e_seq,e_action,e_word,e_boot,e_lease,e_owner,e_id}<=c_payload;ep<=E_EXEC;local_deny<=0;
   end
   E_EXEC:begin
    case(e_action)
     SNAP:local_deny<=e_word!=0||e_id!=0||e_boot!=0||e_lease!=0||e_owner!=0;
     REVOKE:local_deny<=!d_stop||e_word!=0;
     ARM:local_deny<=!arm_pulse||!arm_ready;
     CLAIM,RBEGIN,PUBLISH:local_deny<=!host_pulse||!host_cmd_ready;
     READ,WRITE:local_deny<=!host_data||!host_io_ready;
     default:local_deny<=1;
    endcase
    ep<=E_CAPTURE;
   end
   E_CAPTURE:begin
    e_reply<={e_seq,req_boot,req_lease,req_owner,req_id,host_rdata,stat};ep<=E_REPLY;
   end
   E_REPLY:if(c_rsp_valid&&c_rsp_ready)begin
    e_reply<=0;e_seq<=0;e_id<=0;e_action<=0;e_word<=0;e_owner<=0;e_boot<=0;e_lease<=0;local_deny<=0;ep<=E_IDLE;
   end
  endcase
 end
endmodule
