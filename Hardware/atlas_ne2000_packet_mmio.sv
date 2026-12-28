// MIT — protected ordinary packet relative MMIO, one live envelope.
// All ports are synchronous to h_clk. Trusted service authorization,
// lease and the actual accepted session are provided independently.
// The adapter never proves external drain, never replays automatically.
module atlas_ne2000_packet_mmio(
    input logic clk,rst,ingress_fence,service_authorized,
    input logic [63:0] lease_token,authorized_session,
    input logic bus_req_valid,bus_req_write,
    input logic [5:0] bus_req_offset,
    input logic [31:0] bus_req_wdata,
    input logic [3:0] bus_req_byteenable,
    output logic bus_req_ready,bus_rsp_valid,bus_rsp_error,
    output logic [31:0] bus_rsp_rdata,
    input logic bus_rsp_ready,
    output logic h_req_valid,
    input logic h_req_ready,
    output logic [182:0] h_req_payload,
    input logic h_rsp_valid,
    output logic h_rsp_ready,
    input logic [185:0] h_rsp_payload,
    input logic h_drained
);
    localparam [2:0] IDLE=0,WAIT_REPLY=1,REPLY=2,FAULT=3,LOST=4;
    localparam [1:0] NONE=0,REQUEST_STAGE=1,ACK_STAGE=2;
    logic [2:0] state;
    logic [182:0] retained_request;
    logic [185:0] retained_response;
    logic has_request,response_valid;
    logic [63:0] lease_q,session_q;
    logic [1:0] stage_kind;
    logic [5:0] stage_mask,read_mask;
    logic [191:0] stage_data;
    logic captured;
    logic [2:0] snap_state;
    logic [182:0] snap_request;
    logic [185:0] snap_response;
    logic snap_has_request,snap_response_valid;
    logic armed,rsp_pending,rsp_error_q;
    logic [31:0] rsp_data_q;
    wire allowed=!rst&&!ingress_fence&&service_authorized&&lease_token!=0&&
                 lease_token==lease_q&&authorized_session==session_q;
    assign bus_req_ready=allowed&&armed&&!rsp_pending;
    assign bus_rsp_valid=allowed&&rsp_pending;
    assign bus_rsp_error=bus_rsp_valid&&rsp_error_q;
    assign bus_rsp_rdata=bus_rsp_valid?rsp_data_q:32'b0;
    wire take=bus_req_valid&&bus_req_ready;
    wire full_word=bus_req_byteenable==4'hf;
    wire control_write=take&&bus_req_write&&full_word&&bus_req_offset==0;
    wire complete_stage=(&stage_mask)&&stage_data[191:183]==0;
    wire submit=control_write&&bus_req_wdata==2&&stage_kind==REQUEST_STAGE&&complete_stage&&
                state==IDLE&&authorized_session!=0&&stage_data[179:116]==authorized_session;
    // The local mailbox ready is register-derived and independent of
    // valid. If not ready, refuse SUBMIT without presenting an offer.
    assign h_req_valid=submit&&h_req_ready;
    assign h_req_payload=stage_data[182:0];
    wire echo_matches=h_rsp_payload[185:35]==retained_request[182:32];
    wire exact_live=h_rsp_valid&&h_rsp_payload==retained_response;
    wire ack=control_write&&bus_req_wdata==5&&stage_kind==ACK_STAGE&&complete_stage&&
             state==REPLY&&captured&&snap_state==REPLY&&snap_response_valid&&(&read_mask)&&
             stage_data[182:0]==retained_request&&snap_request==retained_request&&
             snap_response==retained_response&&exact_live;
    assign h_rsp_ready=ack;
    // Only an already accepted, greater trusted session may clear local
    // lost bookkeeping. This is not a NIC OPEN or external proof.
    wire recover=control_write&&bus_req_wdata==7&&stage_kind==NONE&&state==LOST&&
                 h_drained&&!h_rsp_valid&&authorized_session>retained_request[179:116];
    wire stage_offset=bus_req_offset>=6'h10&&bus_req_offset<=6'h15;
    wire [2:0] stage_index=bus_req_offset[2:0];
    wire request_offset=bus_req_offset>=6'h21&&bus_req_offset<=6'h26;
    wire response_offset=bus_req_offset>=6'h27&&bus_req_offset<=6'h2c;
    wire [2:0] request_index=3'(bus_req_offset-6'h21);
    wire [2:0] response_index=3'(bus_req_offset-6'h27);
    wire [191:0] snap_req_words={9'b0,snap_request};
    wire [191:0] snap_rsp_words={6'b0,snap_response};

    // Local owner is not erased on service replacement. The underlying
    // mailbox remains occupied until explicit exact acknowledgement or
    // an independently observed loss/drained return, which is ambiguous.
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;retained_request<=0;retained_response<=0;
            has_request<=0;response_valid<=0;
        end else begin
            case(state)
                IDLE:if(h_req_valid&&h_req_ready)begin
                    retained_request<=h_req_payload;retained_response<=0;
                    has_request<=1;response_valid<=0;state<=WAIT_REPLY;
                end
                WAIT_REPLY:if(h_drained)state<=LOST;
                    else if(h_rsp_valid)begin
                        if(echo_matches)begin retained_response<=h_rsp_payload;response_valid<=1;state<=REPLY;end
                        else state<=FAULT;
                    end
                REPLY:if(h_rsp_valid&&h_rsp_ready)state<=IDLE;
                    else if(h_drained)state<=LOST;
                    else if(h_rsp_valid&&!exact_live)state<=FAULT;
                FAULT:if(h_drained)state<=LOST;
                LOST:if(recover)state<=IDLE;
                default:state<=FAULT;
            endcase
        end
    end

    always_ff @(posedge clk)begin
        if(rst)begin lease_q<=0;session_q<=0;end
        else begin lease_q<=lease_token;session_q<=authorized_session;end
        if(!allowed)begin
            stage_kind<=NONE;stage_mask<=0;stage_data<=0;
            captured<=0;snap_state<=IDLE;snap_request<=0;snap_response<=0;
            snap_has_request<=0;snap_response_valid<=0;read_mask<=0;
            armed<=0;rsp_pending<=0;rsp_error_q<=0;rsp_data_q<=0;
        end else begin
            if(!bus_req_valid)armed<=1;
            if(rsp_pending&&bus_rsp_ready)rsp_pending<=0;
            if(take)begin
                armed<=0;rsp_pending<=1;rsp_error_q<=1;rsp_data_q<=0;
                if(bus_req_write)begin
                    if(!full_word)begin stage_kind<=NONE;stage_mask<=0;stage_data<=0;end
                    else if(bus_req_offset==0)begin
                        case(bus_req_wdata)
                            1,4:begin
                                stage_kind<=bus_req_wdata==1?REQUEST_STAGE:ACK_STAGE;
                                stage_mask<=0;stage_data<=0;rsp_error_q<=0;
                            end
                            2:begin
                                rsp_error_q<=!h_req_valid;
                                stage_kind<=NONE;stage_mask<=0;stage_data<=0;
                                if(h_req_valid)begin captured<=0;read_mask<=0;end
                            end
                            3:begin
                                captured<=1;snap_state<=state;snap_request<=retained_request;
                                snap_response<=retained_response;snap_response_valid<=response_valid;
                                snap_has_request<=has_request;read_mask<=0;rsp_error_q<=0;
                            end
                            5:begin
                                rsp_error_q<=!ack;
                                stage_kind<=NONE;stage_mask<=0;stage_data<=0;
                                if(ack)begin captured<=0;read_mask<=0;end
                            end
                            6:begin stage_kind<=NONE;stage_mask<=0;stage_data<=0;rsp_error_q<=0;end
                            7:begin
                                rsp_error_q<=!recover;stage_kind<=NONE;stage_mask<=0;stage_data<=0;
                                if(recover)begin captured<=0;read_mask<=0;end
                            end
                            default:begin stage_kind<=NONE;stage_mask<=0;stage_data<=0;end
                        endcase
                    end else if(stage_offset&&stage_kind!=NONE&&!stage_mask[stage_index])begin
                        stage_data[stage_index*32+:32]<=bus_req_wdata;
                        stage_mask[stage_index]<=1;rsp_error_q<=0;
                    end else begin stage_kind<=NONE;stage_mask<=0;stage_data<=0;end
                end else if(full_word)begin
                    if(bus_req_offset==0)begin rsp_data_q<=32'h4e4f3031;rsp_error_q<=0;end
                    else if(bus_req_offset==1)begin
                        rsp_data_q<={14'b0,state,read_mask,stage_mask,stage_kind,captured};rsp_error_q<=0;
                    end else if(captured&&bus_req_offset==6'h20)begin
                        rsp_data_q<={27'b0,snap_has_request,snap_response_valid,snap_state};rsp_error_q<=0;
                    end else if(captured&&request_offset)begin
                        rsp_data_q<=snap_req_words[request_index*32+:32];rsp_error_q<=0;
                    end else if(captured&&response_offset)begin
                        rsp_data_q<=snap_rsp_words[response_index*32+:32];read_mask[response_index]<=1;rsp_error_q<=0;
                    end
                end
            end
        end
    end
endmodule
