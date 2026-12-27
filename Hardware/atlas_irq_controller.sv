// Standalone Hack+ IRQ MMIO/controller contract. Offsets relative to
// proposed 0x6470. Source events must already be synchronized to clk.
// CPU context/entry/return are NOT implemented by this block.
// Accept only at precise architectural retirement, no active transaction;
// Return_commit only when CPU has restored saved context.
module atlas_irq_controller (
    input logic clk,rst,hack_plus,
    input logic [7:0] source_events,
    input logic mmio_write,
    input logic [3:0] mmio_offset,
    input logic [15:0] mmio_wdata,
    output logic [15:0] mmio_rdata,
    output logic irq_valid,
    output logic [2:0] irq_source,
    output logic [14:0] irq_vector,
    input logic irq_accept,
    output logic in_service,
    output logic [2:0] active_source,
    output logic return_request,
    input logic return_commit
);
    logic enable;
    logic [7:0] mask,pending;
    logic [14:0] vectors[0:7];
    wire [7:0] eligible=mask&pending;
    wire [7:0] clear_pending=mmio_write&&mmio_offset==3 ? mmio_wdata[7:0] : 8'b0;
    integer i;
    always_comb begin
        irq_valid=0;irq_source=0;irq_vector=0;
        return_request=0;mmio_rdata=0;
        if(hack_plus&&!rst) begin
            // Any controller write serializes interrupt steering. A mask,
            // vector or ACK update is visible before the next eligibility
            // decision. Sources remain sticky even while masked/disabled.
            if(enable&&!in_service&&!mmio_write&&(|eligible)) begin
                // Explicit priority encoder: no conditionally assigned
                // module-scope for-loop variable (Quartus latch inference).
                irq_valid=1;
                if(eligible[0]) begin irq_source=0;irq_vector=vectors[0];end
                else if(eligible[1]) begin irq_source=1;irq_vector=vectors[1];end
                else if(eligible[2]) begin irq_source=2;irq_vector=vectors[2];end
                else if(eligible[3]) begin irq_source=3;irq_vector=vectors[3];end
                else if(eligible[4]) begin irq_source=4;irq_vector=vectors[4];end
                else if(eligible[5]) begin irq_source=5;irq_vector=vectors[5];end
                else if(eligible[6]) begin irq_source=6;irq_vector=vectors[6];end
                else if(eligible[7]) begin irq_source=7;irq_vector=vectors[7];end
                else irq_valid=0;
            end
            if(in_service&&mmio_write&&mmio_offset==5&&mmio_wdata[0])
                return_request=1;
            case(mmio_offset)
                0: mmio_rdata={15'b0,enable};
                1: mmio_rdata={8'b0,mask};
                2: mmio_rdata={8'b0,pending};
                4: mmio_rdata={5'b0,active_source,6'b0,irq_valid,in_service};
                default: if(mmio_offset[3])mmio_rdata={1'b0,vectors[mmio_offset[2:0]]};
            endcase
        end
    end
    always_ff @(posedge clk) begin
        if(rst||!hack_plus) begin
            enable<=0;mask<=0;pending<=0;in_service<=0;active_source<=0;
            for(i=0;i<8;i=i+1)vectors[i]<=0;
        end else begin
            // Capture always; event dominates W1C on the same cycle.
            pending<=(pending&~clear_pending)|source_events;
            if(mmio_write) begin
                case(mmio_offset)
                    0: enable<=mmio_wdata[0];
                    1: mask<=mmio_wdata[7:0];
                    default: if(mmio_offset[3])vectors[mmio_offset[2:0]]<=mmio_wdata[14:0];
                endcase
            end
            if(in_service&&return_commit) begin
                in_service<=0;active_source<=0;
            end else if(irq_accept&&irq_valid) begin
                in_service<=1;active_source<=irq_source;
            end
        end
    end
endmodule
