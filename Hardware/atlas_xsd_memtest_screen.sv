// Independent 640x480 raster using FPGA logic only. No SDRAM display
// reads; a faulty RAM can never prevent the test status being rendered.
// Text is a tiny original block font; hex fields show WORD addresses.
module atlas_xsd_memtest_screen #(parameter HPS_DDR_PROFILE=0) (
    input logic pix_clk,pix_rst,
    input logic [246:0] snapshot,
    output logic snapshot_request,
    output logic hs,vs,de,
    output logic [23:0] rgb,
    output logic [9:0] hcount,vcount
);
    wire [2:0] state_code;
    wire [1:0] phase,first_phase,last_phase;
    wire [25:0] position,first_addr,last_addr;
    wire [31:0] written,verified,errors;
    wire [15:0] first_expected,first_actual,last_expected,last_actual;
    assign {state_code,phase,position,written,verified,errors,
        first_addr,first_expected,first_actual,first_phase,
        last_addr,last_expected,last_actual,last_phase}=snapshot;
    assign snapshot_request=(hcount==0&&vcount==480);

    function automatic [7:0] hexchar(input [3:0] n);
        hexchar=n<10?8'h30+{4'b0,n}:8'h41+{4'b0,n}-8'd10;
    endfunction
    function automatic [63:0] hex8(input [31:0] value);
        integer i;
        begin for(i=0;i<8;i=i+1)hex8[(7-i)*8+:8]=hexchar(value[(7-i)*4+:4]);end
    endfunction
    function automatic [31:0] hex4(input [15:0] value);
        integer i;
        begin for(i=0;i<4;i=i+1)hex4[(3-i)*8+:8]=hexchar(value[(3-i)*4+:4]);end
    endfunction
    function automatic [319:0] textline(input [4:0] row);
        logic [159:0] status;
        begin
            case(state_code)
                3'd0: status=HPS_DDR_PROFILE?"WAIT FOR HPS START  ":"WAITING FOR SDRAM   ";
                3'd1: status="WRITING ALL WORDS   ";
                3'd2: status="VERIFYING ALL WORDS ";
                3'd3: status=errors==0?"DONE - PASS         ":"DONE - ERRORS       ";
                default: status="BUS OR INIT FAULT   ";
            endcase
            case(row)
                0: textline=HPS_DDR_PROFILE?" ATLAS-16   HPS DDR3 FULL RAM TEST      ":" ATLAS-16   XSD25 FULL RAM TEST         ";
                2: textline={" STATE: ",status,"            "};
                3: textline={" PATTERN: ",hexchar({2'b0,phase}+4'd1),"/4","                           "};
                4: textline={" WORD ADDRESS: ",hex8({6'b0,position}),"                 "};
                5: textline={" WRITTEN:     ",hex8(written)," /10000000        "};
                6: textline={" VERIFIED:    ",hex8(verified)," /10000000        "};
                7: textline={" ERRORS:      ",hex8(errors),"                  "};
                9: textline={" FIRST WORD:  ",hex8({6'b0,first_addr}),"  PATTERN: ",hexchar({2'b0,first_phase}+4'd1),"      "};
                10:textline={" EXPECTED: ",hex4(first_expected),"   ACTUAL: ",hex4(first_actual),"          "};
                12:textline={" LAST WORD:   ",hex8({6'b0,last_addr}),"  PATTERN: ",hexchar({2'b0,last_phase}+4'd1),"      "};
                13:textline={" EXPECTED: ",hex4(last_expected),"   ACTUAL: ",hex4(last_actual),"          "};
                15:textline=" WRITE PROGRESS (4 PASSES)              ";
                18:textline=" VERIFY PROGRESS (4 PASSES)             ";
                21:textline=" 128 MIB / 64M WORDS / 4 PATTERNS       ";
                22:textline=" LOW / HIGH ADDRESS AND COMPLEMENTS     ";
                24:textline=" ALL NUMBERS HEX EXCEPT PATTERN INDEX   ";
                25:textline=" KEY0 RESET - VOLATILE RAM OVERWRITTEN  ";
                26:textline=" NO HPS OR SD CARD ACCESS               ";
                28:textline=" ZERO ERRORS AT DONE = TEST PASSED      ";
                default:textline={40{8'h20}};
            endcase
        end
    endfunction

    // 5x7 pixel shapes, row 0 first; each pixel enlarged 2x2.
    function automatic [34:0] glyph(input [7:0] ch);
        begin
            case(ch)
                8'h30:glyph=35'b01110_10001_10011_10101_11001_10001_01110;
                8'h31:glyph=35'b00100_01100_00100_00100_00100_00100_01110;
                8'h32:glyph=35'b01110_10001_00001_00010_00100_01000_11111;
                8'h33:glyph=35'b11110_00001_00001_01110_00001_00001_11110;
                8'h34:glyph=35'b00010_00110_01010_10010_11111_00010_00010;
                8'h35:glyph=35'b11111_10000_10000_11110_00001_00001_11110;
                8'h36:glyph=35'b01110_10000_10000_11110_10001_10001_01110;
                8'h37:glyph=35'b11111_00001_00010_00100_01000_01000_01000;
                8'h38:glyph=35'b01110_10001_10001_01110_10001_10001_01110;
                8'h39:glyph=35'b01110_10001_10001_01111_00001_00001_01110;
                8'h41:glyph=35'b01110_10001_10001_11111_10001_10001_10001;
                8'h42:glyph=35'b11110_10001_10001_11110_10001_10001_11110;
                8'h43:glyph=35'b01111_10000_10000_10000_10000_10000_01111;
                8'h44:glyph=35'b11110_10001_10001_10001_10001_10001_11110;
                8'h45:glyph=35'b11111_10000_10000_11110_10000_10000_11111;
                8'h46:glyph=35'b11111_10000_10000_11110_10000_10000_10000;
                8'h47:glyph=35'b01111_10000_10000_10011_10001_10001_01111;
                8'h48:glyph=35'b10001_10001_10001_11111_10001_10001_10001;
                8'h49:glyph=35'b01110_00100_00100_00100_00100_00100_01110;
                8'h4a:glyph=35'b00111_00010_00010_00010_00010_10010_01100;
                8'h4b:glyph=35'b10001_10010_10100_11000_10100_10010_10001;
                8'h4c:glyph=35'b10000_10000_10000_10000_10000_10000_11111;
                8'h4d:glyph=35'b10001_11011_10101_10101_10001_10001_10001;
                8'h4e:glyph=35'b10001_11001_10101_10011_10001_10001_10001;
                8'h4f:glyph=35'b01110_10001_10001_10001_10001_10001_01110;
                8'h50:glyph=35'b11110_10001_10001_11110_10000_10000_10000;
                8'h51:glyph=35'b01110_10001_10001_10001_10101_10010_01101;
                8'h52:glyph=35'b11110_10001_10001_11110_10100_10010_10001;
                8'h53:glyph=35'b01111_10000_10000_01110_00001_00001_11110;
                8'h54:glyph=35'b11111_00100_00100_00100_00100_00100_00100;
                8'h55:glyph=35'b10001_10001_10001_10001_10001_10001_01110;
                8'h56:glyph=35'b10001_10001_10001_10001_10001_01010_00100;
                8'h57:glyph=35'b10001_10001_10001_10101_10101_11011_10001;
                8'h58:glyph=35'b10001_10001_01010_00100_01010_10001_10001;
                8'h59:glyph=35'b10001_10001_01010_00100_00100_00100_00100;
                8'h5a:glyph=35'b11111_00001_00010_00100_01000_10000_11111;
                8'h3a:glyph=35'b00000_00100_00100_00000_00100_00100_00000;
                8'h2f:glyph=35'b00001_00001_00010_00100_01000_10000_10000;
                8'h2d:glyph=35'b00000_00000_00000_11111_00000_00000_00000;
                8'h3d:glyph=35'b00000_11111_00000_11111_00000_00000_00000;
                8'h28:glyph=35'b00010_00100_01000_01000_01000_00100_00010;
                8'h29:glyph=35'b01000_00100_00010_00010_00010_00100_01000;
                default:glyph=0;
            endcase
        end
    endfunction
    logic [319:0] line;
    logic [7:0] ch;
    logic [34:0] dots;
    logic paint;
    logic [23:0] next_rgb;
    logic [9:0] wbar,rbar;
    logic [3:0] cx,cy;
    logic [5:0] col;
    logic [4:0] row;
    always_comb begin
        col=hcount[9:4];row=vcount[8:4];cx=hcount[3:0];cy=vcount[3:0];
        line=textline(row);ch=8'h20;
        if(col<40)ch=line[(39-col)*8+:8];
        dots=glyph(ch);paint=0;
        if(cx>=2&&cx<12&&cy>=2&&cy<16)
            paint=dots[34-((int'(cy)-2)/2)*5-((int'(cx)-2)/2)];
        // 4*2^26 words = 2^28, bar is 512 pixels wide.
        wbar=written>=32'h10000000 ? 10'd512:{1'b0,written[27:19]};
        rbar=verified>=32'h10000000 ? 10'd512:{1'b0,verified[27:19]};
        next_rgb=24'h102030;
        if(paint)begin
            next_rgb=24'hf0f4f8;
            if(row==0)next_rgb=24'h4fd8ff;
            if(row==2&&state_code==3&&errors==0)next_rgb=24'h66ff90;
            else if(row==2&&state_code==4||((row==7||row==9||row==10||row==12||row==13)&&errors!=0))next_rgb=24'hff7060;
        end
        if(hcount>=16&&hcount<528&&vcount>=258&&vcount<270)
            next_rgb=(hcount-10'd16<wbar)?24'h40a8ff:24'h304050;
        if(hcount>=16&&hcount<528&&vcount>=306&&vcount<318)
            next_rgb=(hcount-10'd16<rbar)?24'h50d890:24'h304050;
        if(hcount>=640||vcount>=480)next_rgb=0;
    end
    always_ff @(posedge pix_clk) begin
        if(pix_rst)begin hcount<=0;vcount<=0;hs<=1;vs<=1;de<=0;rgb<=0;end
        else begin
            hs<=!(hcount>=656&&hcount<752);vs<=!(vcount>=490&&vcount<492);
            de<=hcount<640&&vcount<480;rgb<=next_rgb;
            if(hcount==799)begin hcount<=0;if(vcount==524)vcount<=0;else vcount<=vcount+1'b1;end
            else hcount<=hcount+1'b1;
        end
    end
endmodule
