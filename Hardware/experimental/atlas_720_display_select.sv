// Fixed 720p display-source selector. One-bit request is held until
// returned acknowledgement; only a vertical blank boundary can apply it.
// Both renderers must share the same pixel clock and coordinated reset.
// Native text has two extra pipeline stages relative to RGB332 scanout.
// This is an experimental unit, not yet bound to physical board HDMI.
module atlas_720_display_select(
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,
    input logic request,
    input logic [15:0] requested_mode,
    input logic frame_start,
    input logic text_hs,text_vs,text_de,
    input logic [23:0] text_rgb,graphics_rgb,
    output logic busy,reject,active_mode,
    output logic hs,vs,de,
    output logic [23:0] rgb
);
    logic requested,selected;
    (* async_reg = "true" *) logic [1:0] request_sync,ack_sync;
    assign active_mode=ack_sync[1];
    assign busy=requested!=ack_sync[1];
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin requested<=0;ack_sync<=0;reject<=0;end
        else begin
            ack_sync<={ack_sync[0],selected};
            if(request)begin
                if(busy||requested_mode[15:1]!=0)reject<=1;
                else begin requested<=requested_mode[0];reject<=0;end
            end
        end
    end
    logic [23:0] graphics_q1,graphics_q2;
    always_ff @(posedge pixel_clk)begin
        if(pixel_rst)begin selected<=0;request_sync<=0;graphics_q1<=0;graphics_q2<=0;end
        else begin
            request_sync<={request_sync[0],requested};
            if(frame_start)selected<=request_sync[1];
            graphics_q1<=graphics_rgb;
            graphics_q2<=graphics_q1;
        end
    end
    // Canonical sync is always native raster; source changes only
    // RGB (with blanking masking), never clock or monitor timing.
    assign hs=!pixel_rst&&text_hs;
    assign vs=!pixel_rst&&text_vs;
    assign de=!pixel_rst&&text_de;
    assign rgb=de?(selected?graphics_q2:text_rgb):24'd0;
endmodule
