// MIT — protected synchronous relative admin register adapter.
// No physical address, authentication, lifetime minting or peer proof.
// A trusted exclusive ingress provider supplies authorization, lease
// tags and a source-clock fence held across every replacement/reset.
module atlas_ne2000_admin_mmio(
    input logic clk,rst,ingress_fence,service_authorized,
    input logic [63:0] lease_lifetime,lease_generation,
    input logic bus_req_valid,bus_req_write,
    input logic [5:0] bus_req_offset,
    input logic [31:0] bus_req_wdata,
    input logic [3:0] bus_req_byteenable,
    output logic bus_req_ready,bus_rsp_valid,bus_rsp_error,
    output logic [31:0] bus_rsp_rdata,
    input logic bus_rsp_ready,
    output logic owner_fence,
    output logic [63:0] access_lifetime,access_generation,
    output logic offer_valid,
    input logic offer_ready,
    output logic [63:0] offer_epoch,offer_arg,offer_expected_last,
    output logic [2:0] offer_op,
    output logic retire_valid,
    input logic retire_ready,
    output logic [194:0] retire_key,
    input logic [63:0] view_lifetime,view_generation,last_id,
    input logic [2:0] view_state,
    input logic [194:0] view_key,
    input logic [396:0] view_response,
    input logic view_response_valid,ingress_locked
);
    localparam [1:0] NONE=0,OFFER=1,RETIRE=2;
    logic [1:0] stage_kind;
    logic [6:0] stage_mask;
    logic [223:0] stage_data;
    logic captured;
    logic [863:0] snapshot_data;
    logic armed,rsp_pending,rsp_error_q;
    logic [31:0] rsp_data_q;
    assign owner_fence=ingress_fence||!service_authorized;
    assign access_lifetime=lease_lifetime;
    assign access_generation=lease_generation;
    wire allowed=!rst&&!owner_fence&&view_lifetime!=0&&
                 lease_lifetime==view_lifetime&&lease_generation==view_generation;
    // Mask all visible response fields immediately on a fence or access
    // loss; source-clock clearing below discards partial staging and data
    // without resetting the retained owner.
    assign bus_req_ready=allowed&&armed&&!rsp_pending;
    assign bus_rsp_valid=allowed&&rsp_pending;
    assign bus_rsp_error=bus_rsp_valid&&rsp_error_q;
    assign bus_rsp_rdata=bus_rsp_valid?rsp_data_q:32'b0;
    wire take=bus_req_valid&&bus_req_ready;
    wire full_word=bus_req_byteenable==4'hf;
    wire control_write=take&&bus_req_write&&full_word&&bus_req_offset==0;
    wire complete_stage=(&stage_mask)&&stage_data[223:195]==0;
    wire submit=control_write&&bus_req_wdata==4&&complete_stage;
    assign offer_valid=submit&&stage_kind==OFFER;
    assign retire_valid=submit&&stage_kind==RETIRE;
    assign offer_epoch=stage_data[63:0];
    assign offer_arg=stage_data[127:64];
    assign offer_expected_last=stage_data[191:128];
    assign offer_op=stage_data[194:192];
    assign retire_key=stage_data[194:0];
    wire stage_offset=bus_req_offset>=6'h10&&bus_req_offset<=6'h16;
    wire [2:0] stage_index=bus_req_offset[2:0];
    wire [863:0] live_snapshot={19'b0,view_response,29'b0,view_key,
        27'b0,ingress_locked,view_response_valid,view_state,last_id,view_generation,view_lifetime};
    wire snapshot_offset=bus_req_offset>=6'h20&&bus_req_offset<=6'h3a;
    wire [4:0] snapshot_index=bus_req_offset[4:0];

    always_ff @(posedge clk)begin
        if(!allowed)begin
            stage_kind<=NONE;stage_mask<=0;stage_data<=0;
            captured<=0;snapshot_data<=0;armed<=0;
            rsp_pending<=0;rsp_error_q<=0;rsp_data_q<=0;
        end else begin
            if(!bus_req_valid)armed<=1;
            if(rsp_pending&&bus_rsp_ready)rsp_pending<=0;
            if(take)begin
                armed<=0;rsp_pending<=1;rsp_error_q<=1;rsp_data_q<=0;
                if(bus_req_write)begin
                    if(!full_word)begin
                        stage_kind<=NONE;stage_mask<=0;stage_data<=0;
                    end else if(bus_req_offset==0)begin
                        case(bus_req_wdata)
                            1:begin
                                // All fields sampled on the same edge.
                                snapshot_data<=live_snapshot;
                                captured<=1;rsp_error_q<=0;
                            end
                            2,3:begin
                                stage_kind<=bus_req_wdata==2?OFFER:RETIRE;
                                stage_mask<=0;stage_data<=0;rsp_error_q<=0;
                            end
                            4:begin
                                // A bus success is the owner handshake,
                                // never a fabricated downstream verdict.
                                rsp_error_q<=!((offer_valid&&offer_ready)||(retire_valid&&retire_ready));
                                stage_kind<=NONE;stage_mask<=0;stage_data<=0;
                            end
                            5:begin
                                stage_kind<=NONE;stage_mask<=0;stage_data<=0;rsp_error_q<=0;
                            end
                            default:begin
                                stage_kind<=NONE;stage_mask<=0;stage_data<=0;
                            end
                        endcase
                    end else if(stage_offset&&stage_kind!=NONE&&!stage_mask[stage_index])begin
                        stage_data[stage_index*32+:32]<=bus_req_wdata;
                        stage_mask[stage_index]<=1;rsp_error_q<=0;
                    end else begin
                        // Duplicate and stray writes invalidate the whole
                        // stage, never permit mixed old/new command words.
                        stage_kind<=NONE;stage_mask<=0;stage_data<=0;
                    end
                end else if(full_word)begin
                    if(bus_req_offset==0)begin
                        rsp_data_q<=32'h4e413031;rsp_error_q<=0;
                    end else if(bus_req_offset==1)begin
                        rsp_data_q<={22'b0,stage_mask,stage_kind,captured};rsp_error_q<=0;
                    end else if(snapshot_offset&&captured)begin
                        rsp_data_q<=snapshot_data[snapshot_index*32+:32];rsp_error_q<=0;
                    end
                end
            end
        end
    end
endmodule
