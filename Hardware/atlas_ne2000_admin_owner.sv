// MIT — retained FPGA admin owner. All ports synchronous to admin source clk.
// Only coordinated reset clears a transaction; ingress fences never do.
// Protected adapter, unique boot lifetime and external peer proof are separate.
module atlas_ne2000_admin_owner(
    input logic clk,rst,ingress_fence,
    input logic [63:0] boot_lifetime,access_lifetime,access_generation,
    input logic offer_valid,
    output logic offer_ready,
    input logic [63:0] offer_epoch,offer_arg,offer_expected_last,
    input logic [2:0] offer_op,
    input logic retire_valid,
    output logic retire_ready,
    input logic [194:0] retire_key,
    output logic command_valid,
    input logic command_ready,
    output logic [194:0] command,
    input logic response_valid,
    output logic response_ready,
    input logic [396:0] response,
    output logic [63:0] view_lifetime,view_generation,last_id,
    output logic [2:0] view_state,
    output logic [194:0] view_key,
    output logic [396:0] view_response,
    output logic view_response_valid,ingress_locked
);
    localparam [2:0] IDLE=0,OFFER=1,WAIT_REPLY=2,REPLY=3,FAULT=4;
    logic fence_q,generation_exhausted,identity_fault,offer_armed,retire_armed;
    wire bad_lifetime=boot_lifetime==0||boot_lifetime!=view_lifetime;
    assign ingress_locked=identity_fault||generation_exhausted||bad_lifetime||view_state==FAULT;
    wire ingress_allowed=!rst&&!ingress_fence&&!ingress_locked&&
                         access_lifetime==view_lifetime&&access_generation==view_generation;
    assign offer_ready=ingress_allowed&&view_state==IDLE&&offer_armed&&
                       !(&last_id)&&offer_expected_last==last_id;
    assign retire_ready=ingress_allowed&&view_state==REPLY&&retire_armed&&retire_key==view_key;

    // The admin wire is independent of HPS ingress and remains live
    // while the service cannot submit or retire. The packet peer proof
    // does not enter this block at all.
    assign command_valid=!rst&&view_state==OFFER;
    assign command=view_key;
    assign response_ready=!rst&&view_state==WAIT_REPLY;
    wire [194:0] response_key={response[396:333],response[332:269],response[268:205],response[140:138]};
    wire response_ok=response_key==view_key&&response[137:136]!=2'b11;

    always_ff @(posedge clk)begin
        if(rst)begin
            view_lifetime<=boot_lifetime;
            view_generation<=64'd1;
            last_id<=0;view_state<=IDLE;
            view_key<=0;view_response<=0;view_response_valid<=0;
            fence_q<=1;generation_exhausted<=0;identity_fault<=boot_lifetime==0;
            offer_armed<=0;retire_armed<=0;
        end else begin
            fence_q<=ingress_fence;
            if(bad_lifetime)identity_fault<=1;
            if(ingress_fence&&!fence_q)begin
                if(&view_generation)generation_exhausted<=1;
                else view_generation<=view_generation+64'd1;
            end
            if(ingress_fence||ingress_locked||(offer_valid&&offer_ready))offer_armed<=0;
            else if(!offer_valid)offer_armed<=1;
            if(ingress_fence||ingress_locked||(retire_valid&&retire_ready))retire_armed<=0;
            else if(!retire_valid)retire_armed<=1;

            case(view_state)
                IDLE:if(offer_valid&&offer_ready)begin
                    last_id<=last_id+64'd1;
                    view_key<={offer_epoch,last_id+64'd1,offer_arg,offer_op};
                    view_response<=0;view_response_valid<=0;
                    view_state<=OFFER;
                end
                OFFER:if(command_valid&&command_ready)view_state<=WAIT_REPLY;
                WAIT_REPLY:if(response_valid&&response_ready)begin
                    if(response_ok)begin
                        view_response<=response;view_response_valid<=1;
                        view_state<=REPLY;
                    end else view_state<=FAULT;
                end
                REPLY:if(retire_valid&&retire_ready)view_state<=IDLE;
                FAULT:begin end
                default:view_state<=FAULT;
            endcase
        end
    end
endmodule
