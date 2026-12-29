`timescale 1ns/1ps
module tb_ne2000_bulk_rx_handoff;
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;wire [15:0] rsp_rdata;
    logic ingress_fence=0,service_authorized=1,peer_reset_confirmed=1,open_valid=0;
    logic [63:0] open_session=0,boot_lifetime=64'h100000004,lease_token=64'h200000005,authorized_session=0;
    wire open_ready,open_accepted,open_rejected,active,drained;wire [63:0] active_session;
    logic stage_req_valid=0,stage_rsp_ready=0;
    logic [2:0] stage_req_op=0;
    logic [63:0] stage_req_frame=0,stage_req_lifetime=64'h100000004,stage_req_lease=64'h200000005,stage_req_session=0;
    logic [63:0] stage_rsp_lifetime=64'h100000004,stage_rsp_lease=64'h200000005,stage_rsp_session=0;
    logic [10:0] stage_req_length=0;logic [8:0] stage_req_index=0;
    logic [31:0] stage_req_wdata=0;logic [3:0] stage_req_be=15;
    wire stage_req_ready,stage_req_denied,stage_rsp_valid,stage_rsp_error;wire [31:0] stage_rsp_data;
    logic launch_valid=0,terminal_ready=0;
    logic [63:0] launch_frame=0,launch_lifetime=64'h100000004,launch_lease=64'h200000005,launch_session=0;
    logic [10:0] launch_length=0;
    logic [63:0] terminal_lifetime=64'h100000004,terminal_lease=64'h200000005,terminal_session=0;
    wire launch_ready,launch_denied,terminal_valid,terminal_local_error,busy;
    wire [63:0] terminal_frame;wire [3:0] terminal_code;wire [1:0] terminal_transport;
    atlas_ne2000_bulk_rx_handoff dut(.*);
    always #5 clk=~clk;
    integer checks=0,i,j,cycles,frames=0,ram_scans=0;
    logic [7:0] expected_ram [0:16383],payload[0:59],packet[0:67],odd61[0:68],odd63[0:70],maximum[0:1521];
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"check %0d: %s",checks,msg);
        checks=checks+1;
    endtask
    task tick; @(posedge clk);#1;endtask
    task cpu(input bit wr,input bit word_mode,input [4:0] port,input [15:0] data,input bit err,input [15:0] want_data);
        @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;
        #1;ck(req_ready,"CPU port readiness");tick();
        while(!rsp_valid)tick();
        ck(rsp_error==err&&rsp_rdata===want_data,$sformatf("CPU response frame=%0d port=%0d wr=%b data=%h err=%b expected=%h err=%b actual=%h",frames,port,wr,data,rsp_error,want_data,err,rsp_rdata));
        @(negedge clk);req_valid=0;rsp_ready=1;tick();ck(!rsp_valid,"response drained");
        @(negedge clk);rsp_ready=0;
    endtask
    task configure(input [7:0] tpsr,input [15:0] count);
        cpu(0,0,31,0,0,0);cpu(1,0,1,16'h46,0,0);cpu(1,0,2,16'h50,0,0);cpu(1,0,3,16'h4e,0,0);
        cpu(1,0,4,{8'b0,tpsr},0,0);cpu(1,0,5,{8'b0,count[7:0]},0,0);cpu(1,0,6,{8'b0,count[15:8]},0,0);
        cpu(1,0,12,16'h04,0,0);
        cpu(1,0,0,16'h61,0,0);
        cpu(1,0,1,2,0,0);cpu(1,0,2,8'h41,0,0);cpu(1,0,3,8'h54,0,0);
        cpu(1,0,4,8'h16,0,0);cpu(1,0,5,0,0,0);cpu(1,0,6,1,0,0);
        cpu(1,0,7,16'h46,0,0);cpu(1,0,0,16'h22,0,0);
    endtask
    task descriptor(input [15:0] address,count,input bit write_op);
        cpu(1,0,14,1,0,0);cpu(1,0,8,{8'b0,address[7:0]},0,0);cpu(1,0,9,{8'b0,address[15:8]},0,0);
        cpu(1,0,10,{8'b0,count[7:0]},0,0);cpu(1,0,11,{8'b0,count[15:8]},0,0);
        cpu(1,0,0,write_op?16'h12:16'h0a,0,0);
    endtask
    function automatic [7:0] pattern(input integer k);pattern=(k*73)^(k>>4)^8'hb5;endfunction

    task verify_ram;
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{expected_ram[2*i+1],expected_ram[2*i]});
        ram_scans=ram_scans+1;
    endtask

    task open_link(input [63:0] key);
        @(negedge clk);authorized_session=key;open_valid=0;tick();
        @(negedge clk);authorized_session=key;open_session=key;open_valid=1;#1;
        ck(open_ready&&open_accepted&&!open_rejected,"fresh session accepted");
        tick();ck(active&&active_session==key,"actual session active");
        @(negedge clk);open_valid=0;authorized_session=key;
    endtask

    task tags;
        stage_req_session=authorized_session;stage_rsp_session=authorized_session;
        launch_session=authorized_session;terminal_session=authorized_session;
        stage_req_lifetime=boot_lifetime;stage_rsp_lifetime=boot_lifetime;
        launch_lifetime=boot_lifetime;terminal_lifetime=boot_lifetime;
        stage_req_lease=lease_token;stage_rsp_lease=lease_token;
        launch_lease=lease_token;terminal_lease=lease_token;
    endtask
    task stage_op(input [2:0] op,input [63:0] id,input [10:0] len,input [8:0] index,
                  input [31:0] value,input [3:0] be,input bit error);
        @(negedge clk);stage_req_valid=1;stage_req_op=op;stage_req_frame=id;stage_req_length=len;
        stage_req_index=index;stage_req_wdata=value;stage_req_be=be;#1;
        ck(stage_req_ready&&!stage_req_denied,"stage offer ready");tick();
        @(negedge clk);stage_req_valid=0;stage_rsp_ready=1;#1;
        ck(stage_rsp_valid&&stage_rsp_error==error,"stage operation result");
        tick();@(negedge clk);stage_rsp_ready=0;
    endtask
    function automatic [7:0] frame_byte(input integer n,k);
        case(n)
          1514:frame_byte=maximum[k+4];
          61:frame_byte=odd61[k+4];
          63:frame_byte=odd63[k+4];
          default:frame_byte=payload[k];
        endcase
    endfunction
    task upload(input [63:0] id,input integer n,input bit seal);
        integer k,l;reg [31:0] worddata;reg [3:0] be;
        stage_op(0,id,n,0,0,15,0);
        for(k=0;k<(n+3)/4;k=k+1)begin
            worddata=32'hdeadbeef;be=0;
            for(l=0;l<4;l=l+1)if(k*4+l<n)begin
                worddata[l*8+:8]=frame_byte(n,k*4+l);
                be[l]=1;
            end
            stage_op(1,id,0,k,worddata,be,0);
        end
        if(seal)stage_op(2,id,0,0,0,15,0);
    endtask
    task launch(input [63:0] id,input integer n);
        @(negedge clk);launch_valid=1;launch_frame=id;launch_length=n;#1;
        ck(launch_ready&&!launch_denied,"exact launch ready");
        tick();@(negedge clk);launch_valid=0;ck(busy,"exclusive scheduler owns stage");
    endtask
    integer cycles_to_result=0,max_cycles=0;
    integer begins=0,bytes_accepted=0,commits=0,acks=0,frame_bytes=0,max_source_gap=0,source_gap=0;
    integer frame_len;
    bit source_owned=0;
    always @(posedge clk)begin
        if(rst||!active)begin source_owned=0;source_gap=0;end
        else begin
            if(source_owned)source_gap=source_gap+1;
            if(dut.msg_accepted)case(dut.msg_op)
                0:begin
                    begins=begins+1;frame_bytes=0;frame_len=dut.length_q;source_owned=1;source_gap=0;
                end
                1:begin
                    ck(source_owned&&dut.pos==frame_bytes&&dut.msg_last==(frame_bytes==frame_len-1),"exact ordered guard byte");
                    ck(dut.msg_data===frame_byte(frame_len,frame_bytes),"exact actual guard payload");
                    if(source_gap>max_source_gap)max_source_gap=source_gap;
                    source_gap=0;bytes_accepted=bytes_accepted+1;frame_bytes=frame_bytes+1;
                end
                2:begin
                    ck(source_owned&&frame_bytes==frame_len,"commit precisely complete frame");
                    commits=commits+1;source_owned=0;
                    if(source_gap>max_source_gap)max_source_gap=source_gap;
                end
                4:begin
                    acks=acks+1;source_owned=0;
                end
                default:ck(0,"unexpected accepted guard operation");
            endcase
        end
    end
    task terminal(input [63:0] id,input integer code,input bit local_error);
        cycles_to_result=0;
        while(!terminal_valid)begin tick();cycles_to_result=cycles_to_result+1;if(cycles_to_result>10000)$fatal(1,"terminal timeout");end
        if(cycles_to_result>max_cycles)max_cycles=cycles_to_result;
        ck(terminal_frame==id&&terminal_code==code&&terminal_local_error==local_error&&terminal_transport==0,
           $sformatf("terminal actual=%0d/%0d, expected=%0d/%0d",terminal_code,terminal_local_error,code,local_error));
        @(negedge clk);terminal_lease=lease_token^64'h100000000;terminal_ready=1;#1;
        ck(!terminal_valid&&terminal_frame==0&&terminal_code==0,"wrong reader masked");
        tick();@(negedge clk);terminal_lease=lease_token;terminal_lifetime=boot_lifetime^64'h100000000;#1;
        ck(!terminal_valid&&terminal_frame==0,"wrong lifetime masked");tick();
        @(negedge clk);terminal_lifetime=boot_lifetime;terminal_session=authorized_session^64'h100000000;#1;
        ck(!terminal_valid&&terminal_frame==0,"wrong session masked");tick();
        @(negedge clk);terminal_session=authorized_session;terminal_ready=0;#1;
        ck(terminal_valid&&terminal_frame==id,"wrong reader cannot consume");
        repeat(3)tick();
        @(negedge clk);terminal_ready=1;tick();@(negedge clk);terminal_ready=0;
        cycles=0;while(busy)begin tick();cycles=cycles+1;if(cycles>40)$fatal(1,"cleanup timeout");end
        ck(!terminal_valid&&drained,"actual ACK and cleanup completed");
    endtask
    task revoke(input bit after_commit);
        @(negedge clk);lease_token=lease_token+1;#1;
        ck(!active&&!terminal_valid&&!launch_ready,"lease change masks immediately");
        tick();ck(!busy,"private stage discarded on fence");
        cycles=0;while(!drained)begin tick();ck(!terminal_valid,"old result masked during drain");cycles=cycles+1;if(cycles>10000)$fatal(1,"drain timeout");end
        ck(irq==after_commit,"committed result survives revoke only if actual owner accepted");
    endtask
    initial begin
        $readmemh("packet.hex",packet);$readmemh("maximum.hex",maximum);
        $readmemh("odd61.hex",odd61);$readmemh("odd63.hex",odd63);
        for(i=0;i<60;i=i+1)payload[i]=packet[i+4];
        tick();@(negedge clk);rst=0;
        open_link(64'h300000001);tags();
        upload(1,60,0);launch(1,60);terminal(1,0,1); // unsealed, no NIC
        ck(begins==0&&commits==0&&acks==0,"unsealed preflight never touches NIC");
        stage_op(2,1,0,0,0,15,0);
        launch(1,61);terminal(1,0,1); // wrong length, no NIC
        ck(begins==0&&commits==0&&acks==0,"wrong length never touches NIC");
        launch(1,60);terminal(1,8,0); // stopped real terminal
        ck(begins==1&&bytes_accepted==0&&commits==0&&acks==1,"early actual stopped terminal");
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[2*i+1],expected_ram[2*i]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        upload(2,60,1);
        @(negedge clk);launch_valid=1;launch_frame=2;launch_length=60;launch_lifetime=boot_lifetime^64'h100000000;#1;
        ck(!launch_ready&&launch_denied,"wrong full launch identity denied");
        tick();@(negedge clk);launch_lifetime=boot_lifetime;launch_lease=lease_token^64'h100000000;#1;
        ck(!launch_ready&&launch_denied,"wrong lease denied");tick();
        @(negedge clk);launch_lease=lease_token;launch_session=authorized_session^64'h100000000;#1;
        ck(!launch_ready&&launch_denied,"wrong session denied");tick();
        @(negedge clk);launch_valid=0;launch_session=authorized_session;
        // Hold an outstanding upload-status reply. Launch must wait even
        // if the selected reader is incapable of seeing that response.
        stage_req_valid=1;stage_req_op=5;stage_req_frame=2;stage_req_length=0;stage_req_index=0;stage_req_wdata=0;stage_req_be=15;#1;
        ck(stage_req_ready,"status offer");tick();@(negedge clk);stage_req_valid=0;
        stage_rsp_session=authorized_session^64'h100000000;launch_valid=1;#1;
        ck(!stage_rsp_valid&&!launch_ready,"pending hidden stage reply prevents launch");tick();
        @(negedge clk);launch_valid=0;stage_rsp_session=authorized_session;stage_rsp_ready=1;#1;
        ck(stage_rsp_valid,"original status remains");tick();@(negedge clk);stage_rsp_ready=0;
        launch(2,60);
        stage_req_valid=1;stage_req_op=4;stage_req_frame=2;stage_req_length=0;stage_req_index=0;stage_req_wdata=0;stage_req_be=15;#1;
        ck(!stage_req_ready,"uploader cannot drop leased snapshot");tick();@(negedge clk);stage_req_valid=0;
        terminal(2,7,0);ck(irq,"actual PRX");
        ck(begins==2&&bytes_accepted==60&&commits==1&&acks==2,"single complete exact handoff");
        for(j=0;j<68;j=j+1)expected_ram[16'h0600+j]=packet[j];
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        stage_op(0,2,60,0,0,15,1); // cannot reuse
        // Guest DMA competes with the actual ring writer after the
        // local scheduler begins. The guest holds ownership until the
        // genuine claim deadline; accepted source COMMIT isn't PRX.
        upload(3,60,1);launch(3,60);
        cycles=0;while(begins<3)begin tick();cycles=cycles+1;if(cycles>100)$fatal(1,"no BEGIN");end
        descriptor(16'h4000,2,0);
        terminal(3,5,0);ck(!irq,"actual busy claim: no fabricated PRX");
        cpu(0,1,16,0,0,{expected_ram[1],expected_ram[0]});cpu(1,0,7,16'h7f,0,0);
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        upload(4,60,1);launch(4,60);
        cycles=0;while(begins<4||frame_bytes<6)begin tick();cycles=cycles+1;if(cycles>100)$fatal(1,"no byte");end
        revoke(0);verify_ram();cpu(1,0,7,16'h7f,0,0);
        ck(begins==4&&frame_bytes==6&&commits==2&&acks==3,"revocation did not replay or commit");
        @(negedge clk);open_session=authorized_session;open_valid=0;tick();
        @(negedge clk);open_valid=1;#1;ck(open_ready&&open_rejected&&!open_accepted,"same session cannot reopen with new lease");tick();
        @(negedge clk);open_valid=0;
        open_link(64'h400000001);tags();upload(1,60,1);launch(1,60);
        cycles=0;while(!dut.nic.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"no writer owner");end
        revoke(1);
        ck(begins==5&&commits==3&&acks==3,"accepted commit owned by writer, no fabricated ACK");
        for(j=0;j<68;j=j+1)expected_ram[16'h0700+j]=j==1?8'h48:packet[j];
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        open_link(64'h500000001);tags();
        upload(1,61,1);launch(1,61);terminal(1,7,0);ck(irq,"61-byte actual PRX");
        for(j=0;j<69;j=j+1)expected_ram[16'h0800+j]=odd61[j];
        cpu(1,0,7,16'h7f,0,0);
        upload(2,63,1);launch(2,63);terminal(2,7,0);ck(irq,"63-byte actual PRX");
        for(j=0;j<71;j=j+1)expected_ram[16'h0900+j]=odd63[j];
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,0,16'h21,0,0);cpu(1,0,1,16'h78,0,0);cpu(1,0,2,16'h80,0,0);
        cpu(1,0,3,16'h7e,0,0);cpu(1,0,0,16'h61,0,0);cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,0,16'h22,0,0);cpu(1,0,7,16'h7f,0,0);cpu(1,0,15,16'h1f,0,0);
        upload(3,1514,1);launch(3,1514);terminal(3,7,0);
        ck(irq,"maximum actual PRX");
        for(j=0;j<1522;j=j+1)expected_ram[j<256?16'h3f00+j:16'h3800+j-256]=maximum[j];
        verify_ram();
        ck(begins==8&&bytes_accepted==1824&&commits==6&&acks==6&&max_source_gap<=5,"all accepted boundaries and bounded local byte gap");
        $display("PASS actual bulk RX handoff: %0d checks, %0d complete SRAM scans, max terminal clocks %0d, max source gap %0d, begins %0d bytes %0d commits %0d ACKs %0d",checks,ram_scans,max_cycles,max_source_gap,begins,bytes_accepted,commits,acks);$finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule
