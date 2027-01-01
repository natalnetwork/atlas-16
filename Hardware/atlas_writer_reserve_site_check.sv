// Experimental allowlist for exact native accesses of the pinned Writer trial.
// ROM SHA256 e140341e943bbd49e6b1f1a963d01f6385a9eddff5d09053d55da43827eb3a5d.
// No production wiring, physical reservation, grant or proof of caller lifetime.
// All trust/owner/phase/front inputs must eventually come from independent
// protected hardware; a guest RAM magic value or program counter alone is
// insufficient. Sample allowed with the same CPU request acceptance edge.
module atlas_writer_reserve_site_check(
    input logic image_trusted,code_protected,owner_live,phase_authorized,
    input logic reset,irq_active,front_valid,front,
    input logic [2:0] page,
    input logic [14:0] pc,
    input logic [15:0] instruction,gate,event_id,
    input logic write_access,
    input logic [11:0] offset,
    output logic allowed
);
    function automatic logic inside_span(input logic [11:0] x,lo,hi);
        inside_span=(x>=lo)&&(x<=hi);
    endfunction
    logic header_span,text_span,font_span,hit;
    always_comb begin
        header_span=0;
        text_span=0;
        case(front)
            1'b0: begin
                header_span=inside_span(offset,12'd0,12'd7);
                text_span=inside_span(offset,12'd32,12'd87);
            end
            1'b1: begin
                header_span=inside_span(offset,12'd8,12'd15);
                text_span=inside_span(offset,12'd88,12'd143);
            end
            default: begin header_span=0;text_span=0;end
        endcase
        font_span=inside_span(offset,12'd200,12'd2202);
        hit=0;
        // Exact page, gate, event, opcode and direction. No casex/casez.
        case({page,gate,event_id,write_access,instruction,pc})
            {3'd2,16'd13,16'd25,1'b0,16'hfc10,15'd30629}: hit=inside_span(offset,12'd0,12'd7);
            {3'd2,16'd13,16'd25,1'b0,16'hfc10,15'd30651}: hit=inside_span(offset,12'd32,12'd87);
            {3'd2,16'd13,16'd25,1'b0,16'hfc10,15'd30673}: hit=inside_span(offset,12'd8,12'd15);
            {3'd2,16'd13,16'd25,1'b0,16'hfc10,15'd30695}: hit=inside_span(offset,12'd88,12'd143);
            {3'd2,16'd13,16'd25,1'b0,16'hf4d0,15'd31363}: hit=font_span;
            {3'd4,16'd12,16'd24,1'b1,16'he308,15'd28291}: hit=header_span;
            {3'd4,16'd12,16'd24,1'b1,16'he308,15'd28313}: hit=text_span;
            {3'd4,16'd12,16'd24,1'b0,16'hf4d0,15'd28348}: hit=header_span;
            {3'd4,16'd12,16'd24,1'b0,16'hf4d0,15'd28372}: hit=text_span;
            {3'd4,16'd12,16'd24,1'b1,16'he308,15'd28748}: hit=font_span;
            {3'd4,16'd12,16'd24,1'b0,16'hf4d0,15'd28785}: hit=font_span;
            default: hit=0;
        endcase
        allowed=0;
        case({image_trusted,code_protected,owner_live,phase_authorized,reset,irq_active,front_valid,front,hit})
            9'b111100101,9'b111100111: allowed=1;
            default: allowed=0;
        endcase
    end
endmodule
