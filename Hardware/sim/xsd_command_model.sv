// Simulation-only independent command-level checker and sparse SDRAM memory.
// Models 2 chips, one globally active row (conservative controller contract),
// CL3 plus registered PHY delivery. Not a device or electrical timing model.
`timescale 1ns/1ps
module xsd_command_model #(parameter REGISTER_PHY_OUTPUT=0, parameter integer REFRESH_LIMIT=350) (
    input wire clk,rst,
    input wire [2:0] cmd,
    input wire chip,
    input wire [12:0] addr,
    input wire [1:0] bank,
    input wire dq_oe,
    input wire [15:0] dq_out,
    output wire [15:0] dq_sample,
    output wire dq_read_valid
);
    reg [15:0] device_sample;
    reg device_valid;
    generate if(REGISTER_PHY_OUTPUT) begin : logical_phy
        reg [15:0] sample_q;
        reg valid_q;
        always @(posedge clk) begin
            if(rst) begin sample_q<=16'hxxxx; valid_q<=0; end
            else begin sample_q<=device_sample; valid_q<=device_valid; end
        end
        assign dq_sample=sample_q;
        assign dq_read_valid=valid_q;
    end else begin : physical_device
        assign dq_sample=device_sample;
        assign dq_read_valid=device_valid;
    end endgenerate
    localparam [2:0] NOP=3'b111,ACT=3'b011,READ=3'b101,WRITE=3'b100,PRE=3'b010,REF=3'b001,MRS=3'b000;
    integer tick=0,checks=0,read_count=0,write_count=0,refresh_count0=0,refresh_count1=0,max_refresh_gap=0;
    integer step[0:1],last_cmd[0:1],last_refresh[0:1],last_pre[0:1],last_mrs[0:1];
    integer first_data=-999,last_act=-999,last_write=-999,n_write=0,i,gap,write_slot;
    reg opened=0,open_chip=0;
    reg [1:0] open_bank=0;
    reg [12:0] open_row=0;
    reg [25:0] read_base=0;
    reg [25:0] written_addr[0:255];
    reg [15:0] written_data[0:255];
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"XSD command model %s tick=%0d chip=%0d cmd=%b",msg,tick,chip,cmd); end
    endtask
    function automatic [15:0] word_value(input [25:0] a);
        integer j;
        reg [15:0] value;
        begin
            value=a[15:0]^{a[23:16]^8'had,{6'b010110,a[25:24]}};
            for(j=0;j<n_write;j=j+1)
                if(written_addr[j]==a) value=written_data[j];
            word_value=value;
        end
    endfunction
    always @(posedge clk) begin
        if(rst) begin
            tick=0; opened=0; first_data=-999; last_act=-999; last_write=-999; n_write=0;
            for(i=0;i<2;i=i+1) begin
                step[i]=0; last_cmd[i]=-999; last_refresh[i]=-999; last_pre[i]=-999; last_mrs[i]=-999;
            end
            device_sample<=16'hxxxx; device_valid<=0;
        end else begin
            tick=tick+1;
            device_sample<=16'hxxxx; device_valid<=0;
            if(tick<=10000) ck(cmd==NOP&&addr[12:11]==2'b11&&!dq_oe,"power-up NOP/masked/high-Z");
            if(step[0]==4&&step[1]==4) begin
                ck(tick-last_refresh[0]<=REFRESH_LIMIT&&tick-last_refresh[1]<=REFRESH_LIMIT,"per-chip refresh deadline even when bus client stalls");
            end
            // DQM read mask is pipelined before data; require it deasserted
            // from READ through the whole eight-word read window.
            if(tick>=first_data-3&&tick<first_data+8)
                ck(!dq_oe&&addr[12:11]==0,"DQM/drive during read must stay unmasked and FPGA high-Z");
            if(tick>=first_data&&tick<first_data+8) begin
                device_sample<=word_value(read_base+26'(tick-first_data)); device_valid<=1;
            end
            if(dq_oe) ck(cmd==WRITE,"DQ driven only for physical write");
            if(cmd!=NOP) begin
                ck(tick>10000&&tick-last_mrs[chip]>=2,"init and mode settle");
                if(step[chip]<4) begin
                    ck(!opened&&tick>=first_data+9,"no traffic during initialization");
                    case(step[chip])
                        0: ck(cmd==PRE && addr[10],"initial PRE ALL");
                        1: ck(cmd==REF && tick-last_cmd[chip]>=2,"first REF tRP");
                        2: ck(cmd==REF && tick-last_cmd[chip]>=4,"second REF tRFC");
                        3: ck(cmd==MRS && addr==13'h0233 && tick-last_cmd[chip]>=4,"BL8 CL3 single WRITE MRS");
                    endcase
                    step[chip]=step[chip]+1;
                    if(cmd==REF) last_refresh[chip]=tick;
                    if(cmd==MRS) last_mrs[chip]=tick;
                    if(cmd==PRE) last_pre[chip]=tick;
                end else begin
                    ck(step[0]==4&&step[1]==4,"both chips initialized before traffic");
                    case(cmd)
                        ACT: begin
                            ck(!opened&&tick-last_pre[chip]>=2&&tick-last_refresh[chip]>=4&&tick>=first_data+9,"ACT safe after tRP/tRFC/read");
                            opened=1;open_chip=chip;open_bank=bank;open_row=addr;last_act=tick;
                        end
                        READ: begin
                            ck(opened&&open_chip==chip&&open_bank==bank&&tick-last_act>=2,"READ active row and tRCD");
                            ck(addr[12:10]==0&&addr[2:0]==0&&tick>=first_data+9,"aligned BL8 unmasked/no overlap");
                            read_base={chip,bank,open_row,addr[9:0]};first_data=tick+3;
                            read_count=read_count+1;
                        end
                        WRITE: begin
                            ck(opened&&open_chip==chip&&open_bank==bank&&tick-last_act>=2,"WRITE active row and tRCD");
                            ck(dq_oe&&addr[12:10]==0&&tick>=first_data+9,"single WRITE unmasked/no overlap");
                            write_slot=n_write;
                            for(i=0;i<n_write;i=i+1)
                                if(written_addr[i]=={chip,bank,open_row,addr[9:0]}) write_slot=i;
                            ck(write_slot<256,"sparse write capacity");
                            written_addr[write_slot]={chip,bank,open_row,addr[9:0]};
                            written_data[write_slot]=dq_out;
                            if(write_slot==n_write)n_write=n_write+1;
                            write_count=write_count+1;last_write=tick;
                        end
                        PRE: begin
                            ck(tick>=first_data+9&&tick-last_write>=1,"precharge after data");
                            if(opened) begin
                                ck(open_chip==chip&&(addr[10]||open_bank==bank)&&tick-last_act>=3,"PRE open row after tRAS");
                                opened=0;
                            end else ck(addr[10],"maintenance precharges all banks");
                            last_pre[chip]=tick;
                        end
                        REF: begin
                            ck(!opened&&tick-last_pre[chip]>=2&&tick-last_refresh[chip]>=4,"REF safe closed banks and tRP/tRFC");
                            gap=tick-last_refresh[chip];
                            if(gap>max_refresh_gap) max_refresh_gap=gap;
                            ck(gap<=REFRESH_LIMIT,"REF interval bounded");
                            last_refresh[chip]=tick;
                            if(chip)refresh_count1=refresh_count1+1;
                            else refresh_count0=refresh_count0+1;
                        end
                        default: ck(0,"unexpected operational command");
                    endcase
                end
                last_cmd[chip]=tick;
            end
        end
    end
endmodule
