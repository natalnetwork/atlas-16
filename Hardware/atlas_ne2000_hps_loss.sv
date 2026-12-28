// MIT — HPS reset *indicates loss*, never establishes peer-reset proof.
// Raw reset assertion is captured even between/stopped NIC clock edges;
// a separately synchronized level drives the NIC-clock supervisor.
// The input and physical pulse/STA qualification are external obligations.
module atlas_ne2000_hps_loss(
    input logic clk,rst,hps_reset_active,service_loss,
    output logic loss
);
    wire capture_reset=rst||hps_reset_active;
    // Asynchronous assertion, synchronous release. Capture a short
    // reset and stretch it over two clock edges, independently of service.
    (* async_reg = "true" *) logic [1:0] reset_hold;
    always_ff @(posedge clk or posedge capture_reset)begin
        if(capture_reset)reset_hold<=2'b11;
        else reset_hold<={reset_hold[0],1'b0};
    end
    // Assertion of reset_hold[1] remains asynchronous even though
    // release is synchronous, so resynchronize before using it.
    (* async_reg = "true" *) logic [1:0] reset_sample;
    always_ff @(posedge clk)begin
        if(rst)begin
            reset_sample<=2'b11;
            loss<=1'b1;
        end else begin
            reset_sample<={reset_sample[0],reset_hold[1]};
            loss<=reset_sample[1]||service_loss;
        end
    end
endmodule
