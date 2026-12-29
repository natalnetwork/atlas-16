// Appended to the existing authorized-frontend fixture declarations/tasks.
// Pipe protocol is simulation-only. No host register map or physical I/O.
    integer command,lane,operation,length_in,index_in,be_in,ok_in,rc,outcome;
    reg [63:0] life_in,lease_in,session_in,key_in;
    reg [31:0] data_in;
    integer rop,rstatus,rlen,rindex,rbe,rcode,rtransport,rok,rlocal,rdesc,rfault,rrelease,rcomplete,rlast,rdlen;
    reg [63:0] rkey,rdticket;
    reg [31:0] rdata;
    reg [63:0] rlife,rlease,rsession;
    integer held_lane=-1,offers=0,peeks=0,takes=0,refused=0;
    reg [63:0] fixture_lifetime;
    bit wrong_reader_done=0;
    task clear_reply;
        begin
            outcome=0;rlife=0;rlease=0;rsession=0;rop=0;rstatus=0;rlen=0;rindex=0;rbe=0;rcode=0;rtransport=0;
            rok=0;rlocal=0;rdesc=0;rfault=0;rrelease=0;rcomplete=0;rlast=0;rdlen=0;rkey=0;rdticket=0;rdata=0;
        end
    endtask
    task request_tags;
        begin
            case(lane)
                0:begin h_req_lifetime=life_in;h_req_lease=lease_in;h_req_session=session_in;end
                1:begin c_req_lifetime=life_in;c_req_lease=lease_in;c_req_session=session_in;end
                2:begin t_req_lifetime=life_in;t_req_lease=lease_in;t_req_session=session_in;end
                default:$fatal(1,"unknown lane");
            endcase
        end
    endtask
    task reader_tags;
        begin
            case(lane)
                0:begin h_rsp_lifetime=life_in;h_rsp_lease=lease_in;h_rsp_session=session_in;end
                1:begin c_rsp_lifetime=life_in;c_rsp_lease=lease_in;c_rsp_session=session_in;end
                2:begin t_rsp_lifetime=life_in;t_rsp_lease=lease_in;t_rsp_session=session_in;end
                default:$fatal(1,"unknown lane");
            endcase
        end
    endtask
    function automatic bit ready_lane;
        case(lane)0:ready_lane=h_req_ready;1:ready_lane=c_req_ready;2:ready_lane=t_req_ready;default:ready_lane=0;endcase
    endfunction
    function automatic bit denied_lane;
        case(lane)0:denied_lane=h_req_denied;1:denied_lane=c_req_denied;2:denied_lane=t_req_denied;default:denied_lane=0;endcase
    endfunction
    function automatic bit visible_lane;
        case(lane)0:visible_lane=h_rsp_valid;1:visible_lane=c_rsp_valid;2:visible_lane=t_rsp_valid;default:visible_lane=0;endcase
    endfunction
    task set_ready(input bit val);
        case(lane)0:h_rsp_ready=val;1:c_rsp_ready=val;2:t_rsp_ready=val;default:$fatal(1,"lane");endcase
    endtask
    task collect_reply;
        begin
            rlife=life_in;rlease=lease_in;rsession=session_in;
            case(lane)
                0:begin rop=h_rsp_op;rkey=h_rsp_frame;rindex=h_rsp_index;rstatus=h_rsp_status;rdata=h_rsp_data;end
                1:begin rkey=c_rsp_frame;rlen=c_rsp_length;rstatus=c_rsp_status;rlocal=c_rsp_local_error;rcode=c_rsp_code;rtransport=c_rsp_transport;end
                2:begin rop=t_rsp_op;rkey=t_rsp_ticket;rindex=t_rsp_index;rok=t_rsp_ok;rstatus=t_rsp_status;
                    rdesc=t_descriptor_valid;rdticket=t_descriptor_ticket;rdlen=t_descriptor_length;rfault=t_word_fault;rrelease=t_release_ready;rcomplete=t_complete_ready;
                    rdata=t_word_data;rbe=t_word_be;rlast=t_word_last;end
                default:$fatal(1,"lane");
            endcase
        end
    endtask
    // Compare complete actual presented fields at the consuming edge,
    // not merely the nominal source tag. All fields are fixed width.
    function automatic [511:0] snapshot;
        snapshot={rop[2:0],rstatus[1:0],rkey,rlen[10:0],rindex[8:0],rdata,rbe[3:0],rcode[3:0],rtransport[1:0],
                rok[0],rlocal[0],rdesc[0],rfault[0],rrelease[0],rcomplete[0],rlast[0],rdticket,rdlen[10:0],rlife,rlease,rsession};
    endfunction
    reg [511:0] exact_held;
    task typed_offer;
        integer n;
        begin
            ck(held_lane==-1,"one serialized C request");
            @(negedge h_clk);request_tags();
            case(lane)
                0:begin h_req_valid=1;h_req_op=operation;h_req_frame=key_in;h_req_length=length_in;h_req_index=index_in;h_req_data=data_in;h_req_be=be_in;end
                1:begin c_req_valid=1;c_req_frame=key_in;c_req_length=length_in;end
                2:begin t_req_valid=1;t_req_op=operation;t_req_ticket=key_in;t_req_index=index_in;t_req_ok=ok_in;end
            endcase
            #1;n=0;
            while(!ready_lane()&&!denied_lane()&&n<2000)begin ht();n=n+1;end
            if(denied_lane())begin ck(!ready_lane(),"denied edge has no acceptance");outcome=1;refused=refused+1;end
            else if(!ready_lane())outcome=2;
            else begin ht();held_lane=lane;offers=offers+1;end
            @(negedge h_clk);h_req_valid=0;c_req_valid=0;t_req_valid=0;
            h_req_op=7;h_req_data=32'hdeadbeef;c_req_frame=64'hdeadbeef;t_req_ticket=64'hdeadbeef;
        end
    endtask
    task typed_peek;
        integer n;
        begin
            ck(held_lane==lane,"peek only accepted lane");
            @(negedge h_clk);reader_tags();set_ready(0);#1;
            n=0;while(!visible_lane()&&n<100000)begin ht();n=n+1;end
            if(!visible_lane())outcome=2;
            else begin
                if(!wrong_reader_done)begin
                    // A distinct wrong reader even asserting READY must
                    // not observe or consume the actual held response.
                    @(negedge h_clk);
                    case(lane)0:h_rsp_lease=lease_in^64'h100000000;1:c_rsp_lease=lease_in^64'h100000000;2:t_rsp_lease=lease_in^64'h100000000;endcase
                    set_ready(1);#1;ck(!visible_lane(),"wrong high reader denied");
                    ht();@(negedge h_clk);set_ready(0);reader_tags();#1;
                    ck(visible_lane(),"wrong reader did not consume");wrong_reader_done=1;
                end
                collect_reply();exact_held=snapshot();peeks=peeks+1;
            end
        end
    endtask
    task typed_consume;
        begin
            ck(held_lane==lane,"consume accepted lane");
            @(negedge h_clk);reader_tags();#1;
            if(!visible_lane())outcome=2;
            else begin
                collect_reply();ck(snapshot()===exact_held,"unchanged complete held result at consume");
                set_ready(1);ht();ck(!visible_lane(),"one consumed response");
                @(negedge h_clk);set_ready(0);held_lane=-1;takes=takes+1;
            end
        end
    endtask
    task guest_prepare_tx(input integer n);
        integer x,y;
        begin
            cpu(1,0,7,16'h7f,0,0);
            descriptor(16'h4000,(n+1)&~1,1);
            for(x=0;x<n;x=x+2)begin
                if(x+1<n)cpu(1,1,16,{pattern(x+1),pattern(x)},0,0);
                else cpu(1,1,16,{8'b0,pattern(x)},0,0);
            end
            cpu(1,0,7,16'h7f,0,0);send_tx(n);
            y=0;while(!dut.core.word_descriptor_valid&&y<10000)begin tick();y=y+1;end
            ck(dut.core.word_descriptor_valid&&host_pending,"actual immutable guest TX descriptor");
        end
    endtask
    task guest_config_max;
        begin
            cpu(1,0,0,16'h21,0,0);cpu(1,0,1,16'h78,0,0);cpu(1,0,2,16'h80,0,0);cpu(1,0,3,16'h7e,0,0);
            cpu(1,0,0,16'h61,0,0);cpu(1,0,7,16'h7f,0,0);cpu(1,0,0,16'h22,0,0);
            cpu(1,0,7,16'h7f,0,0);cpu(1,0,15,16'h1f,0,0);
        end
    endtask
    initial begin
        if(!$value$plusargs("lifetime=%h",fixture_lifetime)||fixture_lifetime==0)$fatal(1,"trusted fixture lifetime required");
        h_provisioned_lifetime=fixture_lifetime;d_provisioned_lifetime=fixture_lifetime;h_grant_lifetime=fixture_lifetime;
        repeat(5)tick();repeat(5)ht();@(negedge clk);rst=0;
        wait_drain();all_denied();allocate(64'h300000001,0);grant_open(64'h300000001,1);
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);
        control_run();tx_run();
        rc=$fscanf(32'h80000000,"%h %h %h %h %h %h %h %h %h %h %h %h",command,lane,life_in,lease_in,session_in,operation,key_in,length_in,index_in,data_in,be_in,ok_in);
        while(rc==12)begin
            clear_reply();
            case(command)
                0:begin ht();rlife=h_lifetime;rlease=h_lease;rsession=h_session;rok=h_request_authorized&&h_reader_authorized&&active;rlast=stopped;end
                1:typed_offer();
                2:typed_peek();
                3:typed_consume();
                4:begin
                    // Fixture-only trusted supervisor action, not an
                    // ordinary C lane command or a source of peer proof.
                    if(operation==0)start_upload();else new_stop();
                end
                5:begin // independently checked guest port access
                    cpu(operation[0],operation[1],index_in[4:0],data_in[15:0],0,key_in[15:0]);
                end
                6:guest_prepare_tx(length_in);
                7:guest_config_max();
                8:begin source_revoke();repeat(30)ht();ck(!h_request_authorized&&!h_reader_authorized,"real source lease withdrawn");end
                9:begin // explicit aggregate drain / old TX cancellation and new trusted grant
                    @(negedge clk);stop=1;control_stop=1;tx_stop=1;
                    if(host_pending)begin
                        cycles=0;while(!host_abort_ready&&cycles<10000)begin tick();cycles=cycles+1;end
                        ck(host_abort_ready,"old physical NIC owner requires explicit cancel");
                        @(negedge clk);host_abort_valid=1;host_abort_ticket=host_ticket;#1;ck(host_abort_accepted,"actual supervisor abort");tick();@(negedge clk);host_abort_valid=0;
                    end
                    wait_drain();held_lane=-1;
                    allocate(key_in,h_last_lease);grant_open(key_in,h_last_lease);control_run();tx_run();
                end
                10:begin rkey=offers;rdata=takes;rlen=peeks;rindex=refused;rdticket=commits;rdlen=acks;rcode=completions; rtransport=host_pending;end
                default:$fatal(1,"unknown protocol command");
            endcase
            $display("R %0h %016h %016h %016h %0h %0h %016h %0h %0h %08h %0h %0h %0h %0h %0h %0h %0h %0h %0h %0h %0h %016h %0h",
                outcome,rlife,rlease,rsession,lane,rop,rkey,rlen,rindex,rdata,rbe,rok,rstatus,rcode,rtransport,rlocal,rdesc,rfault,rrelease,rcomplete,rlast,rdticket,rdlen);$fflush();
            rc=$fscanf(32'h80000000,"%h %h %h %h %h %h %h %h %h %h %h %h",command,lane,life_in,lease_in,session_in,operation,key_in,length_in,index_in,data_in,be_in,ok_in);
        end
        ck(!h_authority_fault&&!h_fault&&!c_fault&&!t_fault,"actual authority/transport coherent");
        ck(commits==2&&acks==2&&source_bytes==1574&&launches==2,"exact actual RX launches, bytes, COMMIT and ACK");
        ck(actual_bytes==1760&&word_takes==442&&releases==5&&completions==5,"exact actual TX bytes, words, RELEASE and COMPLETE");
        ck(offers==takes+2&&peeks==takes+1&&refused==1&&!host_pending,"two accepted losses, one wrong tag, no retained physical owner");
        ck(h_last_lease==4&&h_last_attempt==4&&d_last_seen==4,"actual grant allocation and destination floors retained");

        $display("PASS actual authorized bulk C co-sim ratio %0d:%0d checks %0d offers %0d peeks %0d takes %0d actual commits %0d ACKs %0d actual TX bytes %0d releases %0d completes %0d lifetime %016h",H,D,checks,offers,peeks,takes,commits,acks,actual_bytes,releases,completions,fixture_lifetime);
        $finish;
    end
    initial begin #200000000;$fatal(1,"cosim timeout");end
endmodule
