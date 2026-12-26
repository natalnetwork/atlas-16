// XSD v2.5 command-level init/refresh scheduler for the 50 MHz profile.
// No FPGA pins or clock forwarding here. CS1 selects chip 0 when low,
// chip 1 when high; an idle command is RAS/CAS/WE all high (NOP).
// Worker contract: begin only when traffic_allowed; hold traffic_busy
// for a bounded <=96-cycle closed-row transaction. Release only after
// DQ/row timing is safe for PRE/REF. Reply stalls must be decoupled from
// worker busy by a buffer. The scheduler does not own DQ.
module atlas_xsd_maintenance (
    input logic clk,rst,traffic_busy,
    output logic traffic_allowed,initialized,deadline_fault,
    output logic maintenance_owner,
    output logic [2:0] cmd,
    output logic chip,
    output logic [12:0] addr,
    output logic [1:0] bank
);
    localparam [2:0] NOP=3'b111, PRE=3'b010, REF=3'b001, MRS=3'b000;
    // 20 ns profile; worst -7 timing: tRP 21 ns, tRFC 63 ns,
    // MRS settling >=2 clocks. Power wait 200 us.
    localparam integer POWER_CYCLES=10000, T_RP=2, T_RFC=4, T_MRD=2;
    // Start reservations well before the 350-cycle per-chip refresh
    // target, allowing the complete 96-cycle worker and two PRE/REFs.
    localparam integer REFRESH_CUTOFF=220, FAULT_CUTOFF=330;
    typedef enum logic [3:0] {POWER,INIT_PRE,INIT_REF1,INIT_REF2,INIT_MRS,
        INIT_NEXT,WAIT_DELAY,RUN,PER_PRE,PER_REF,PER_NEXT,FAILED} state_t;
    state_t state,resume_state;
    logic [13:0] power_count;
    logic [8:0] age;
    logic [2:0] delay_count;
    logic active_chip;

    always_comb begin
        cmd=NOP; chip=active_chip; addr=13'h1800; bank=0;
        maintenance_owner=0;
        traffic_allowed=0;
        if(!rst && !deadline_fault) begin
            if(state==RUN) begin
                // Once cutoff is reached a transaction already in progress
                // may finish, but no second request can begin.
                traffic_allowed=initialized && age<REFRESH_CUTOFF && !traffic_busy;
            end else if(state!=FAILED && !traffic_busy) begin
                maintenance_owner=1;
                case(state)
                    INIT_PRE,PER_PRE: begin cmd=PRE; addr=13'h1c00; end
                    INIT_REF1,INIT_REF2,PER_REF: cmd=REF;
                    INIT_MRS: begin cmd=MRS; addr=13'h0233; end
                    default: ;
                endcase
            end
        end
    end

    task automatic delay_to(input integer cycles,input state_t target);
        begin
            // Command sampled on entry's rising edge. WAIT_DELAY occupies
            // exactly cycles-1 intervening command slots (NOP).
            delay_count<=3'(cycles-2);
            resume_state<=target;
            state<=WAIT_DELAY;
        end
    endtask

    always_ff @(posedge clk) begin
        if(rst) begin
            state<=POWER; resume_state<=POWER;
            power_count<=0; age<=0; delay_count<=0;
            active_chip<=0; initialized<=0; deadline_fault<=0;
        end else begin
            if(initialized && age!=9'h1ff) age<=age+9'd1;
            // A worker must never take over during maintenance. Detection
            // is fail-stop; no new command driven while ownership is false.
            if((traffic_busy && state!=RUN && state!=FAILED) ||
                (state==RUN && traffic_busy && age>=FAULT_CUTOFF)) begin
                state<=FAILED; deadline_fault<=1;
            end else begin
                case(state)
                    POWER: begin
                        if(power_count==POWER_CYCLES-1) begin
                            state<=INIT_PRE; active_chip<=0;
                        end else power_count<=power_count+14'd1;
                    end
                    INIT_PRE: delay_to(T_RP,INIT_REF1);
                    INIT_REF1: delay_to(T_RFC,INIT_REF2);
                    INIT_REF2: delay_to(T_RFC,INIT_MRS);
                    INIT_MRS: delay_to(T_MRD,INIT_NEXT);
                    INIT_NEXT: begin
                        if(!active_chip) begin active_chip<=1; state<=INIT_PRE; end
                        else begin active_chip<=0; initialized<=1; age<=0; state<=RUN; end
                    end
                    WAIT_DELAY: begin
                        if(delay_count==0) state<=resume_state;
                        else delay_count<=delay_count-3'd1;
                    end
                    RUN: if(age>=REFRESH_CUTOFF && !traffic_busy) begin
                        active_chip<=0; state<=PER_PRE;
                    end
                    PER_PRE: delay_to(T_RP,PER_REF);
                    PER_REF: delay_to(T_RFC,PER_NEXT);
                    PER_NEXT: begin
                        if(!active_chip) begin active_chip<=1; state<=PER_PRE; end
                        else begin active_chip<=0; age<=0; state<=RUN; end
                    end
                    FAILED: state<=FAILED;
                    default: begin state<=FAILED; deadline_fault<=1; end
                endcase
            end
        end
    end
endmodule
