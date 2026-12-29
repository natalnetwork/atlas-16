    // DOS1d2 extends the actual parser fixture with bounded fixed-entry
    // consumer calls. Only the test supervisor supplies request words,
    // lease changes and fault injection; not a public application API.
    task query_call(input integer expected_reads,input bit expect_fault);
        integer w,r,commit_before,ret_before;
        begin
            for(integer k=0;k<3200;k=k+1)qlegacy[k]=localram[k];
            for(integer k=3840;k<9216;k=k+1)qlegacy[k]=localram[k];
            w=writes;r=reads;commit_before=qcommits;
            querying=1;qcalls+=1;start(qentry,16'h9abc);
            if(expect_fault)begin
                steps=0;
                while(!fault&&pc!=qreturn&&steps<500000)begin pulse;steps+=1;end
                ck(fault&&hold&&localram[QOUT]==0&&qcommits==commit_before,"read bus error fail-stop before status");
                ret_before=retired;
                repeat(8)pulse;
                ck(fault&&hold&&retired==ret_before&&writes==w&&localram[QOUT]==0,"held CPU no stale result");
                qfaults+=1;querying=0;inject_error=0;irq_goal=irq_count;
                cpu_rst=1;pulse;cpu_rst=0;
                start(0,0);run(cold_done);
                ck(localram[STATE]==0&&localram[COUNT]==0&&localram[QMOUNT]==0&&localram[QOUT]==0&&localram[LEASE+4]==0,"cold recovery invalidates reader");
            end else begin
                run(qreturn);querying=0;
                ck(selected==sel&&window.bank_index==14'h567&&window.write_protect&&localram[BUSY]==0&&cpu.reg_d==16'h9abc,"both selectors and D restored");
                ck(qcommits==commit_before+1&&reads-r==expected_reads&&writes==w,"one status-last and exact protected reads");
                for(integer k=0;k<17;k=k+1)ck(localram[QOUT+k]==qwant[k],"exact private result");
                for(integer k=0;k<3200;k=k+1)if(k!=21&&k!=22)ck(localram[k]==qlegacy[k],"unchanged legacy RAM");
                for(integer k=3840;k<9216;k=k+1)ck(localram[k]==qlegacy[k],"unchanged directory/sector buffer");
                if((qwant[0]==6||qwant[0]==10)&&localram[STATE]==0)begin
                    ck(localram[QMOUNT]==0&&localram[QCOUNT]==0,"revokes mount");
                    for(integer k=0;k<4;k=k+1)ck(localram[QSLOTS+32*k]==0,"revokes all tokens");
                end
            end
        end
    endtask
    task reader_test;
        reg [1023:0] readerfile;
        integer qf,actions,act,kind,patch,pa,pv,rd,qi; reg [15:0] qword;
        begin
            if(!$value$plusargs("reader=%s",readerfile)||!$value$plusargs("qentry=%d",qentry)||!$value$plusargs("qreturn=%d",qreturn))$fatal(1,"reader fixture args");
            qf=$fopen(readerfile,"r");if(!qf||$fscanf(qf,"%d",qcase_count)!=1)$fatal(1,"reader cases");
            for(qi=0;qi<qcase_count;qi+=1)begin
                mode=7;i=qi;
                if($fscanf(qf,"%d %d %d %d",sel,sectors,count,actions)!=4)$fatal(1,"reader case");
                for(j=0;j<5;j+=1)if($fscanf(qf,"%h",h[j])!=1)$fatal(1,"reader header");
                for(j=0;j<sectors*256;j+=1)if($fscanf(qf,"%h",media[j])!=1)$fatal(1,"reader directory");
                for(j=0;j<count*16;j+=1)if($fscanf(qf,"%h",expected_bank[j])!=1)$fatal(1,"reader expected records");
                for(j=0;j<9;j+=1)if($fscanf(qf,"%h",query[j])!=1)$fatal(1,"legacy lookup name");
                setup(sel);bad_write=-1;flip_read=-1;flip_commit=0;inject_error=0;
                irq_goal=irq_count+1;irq_phase=(sel==3)?1:0;irq_start=irq_count;
                drive_scan(dir_begin,8,2,0);
                ck(irq_count==irq_start+1&&irq_returns==irq_count,"reader mount real IRQ");
                ck(localram[QMOUNT]==1&&localram[QCOUNT]==count,"iterator count after actual stage commit");
                for(act=0;act<actions;act+=1)begin
                    if($fscanf(qf,"%d %d %d %d %d",kind,patch,pa,pv,rd)!=5)$fatal(1,"reader action");
                    for(j=0;j<25;j+=1)begin if($fscanf(qf,"%h",qword)!=1)$fatal(1,"reader input");localram[QREQ+j]=qword;end
                    for(j=0;j<17;j+=1)if($fscanf(qf,"%h",qwant[j])!=1)$fatal(1,"reader expected result");
                    if(patch==1)localram[pa]^=pv;
                    if(patch==2)external[pa]^=pv;
                    if(patch==3)flip_read=pa;
                    if(patch==4)flip_commit=1;
                    if(patch==5)localram[pa]=pv;
                    if(patch==6)for(j=0;j<21;j+=1)localram[pa+j]=pv;
                    if(kind==0||kind==4)begin
                        inject_error=(kind==4);
                        // Alternate actual IRQ injection at common or
                        // page3 boundaries, with context return preserved.
                        irq_phase=(selected==3||act%2)?1:0;irq_goal=irq_count+1;irq_start=irq_count;
                        query_call(rd,kind==4);
                        if(kind!=4)ck(irq_count==irq_start+1&&irq_returns==irq_count,"reader real IRQ complete");
                    end else begin
                        irq_goal=irq_count;
                        if(kind==1)begin
                            for(j=0;j<5;j+=1)localram[45+j]=h[j];
                            localram[44]=2;localram[27]=0;localram[31]=2;
                            localram[LEASE]=16'h1234;localram[LEASE+1]=16'h5678;localram[LEASE+2]=16'h9abc;localram[LEASE+3]=16'hdef0;localram[LEASE+4]=1;
                            drive_scan(dir_begin,8,2,0);ck(localram[QMOUNT]==1&&localram[QOUT]==0,"remount after prior invalidation");
                        end else if(kind==2)begin
                            for(j=0;j<9;j+=1)localram[93+j]=query[j];
                            drive_scan(lookup_begin,9,0,0);ck(localram[QMOUNT]==0&&localram[QOUT]==0,"legacy lookup revokes reader");
                        end else if(kind==3)begin
                            localram[43]=1;start(header_begin,1);run(console_pc);
                            ck(localram[STATE]==0&&localram[QMOUNT]==0&&localram[QOUT]==0,"header revokes reader");
                        end else $fatal(1,"unknown reader action");
                    end
                end
            end
            $fclose(qf);
        end
    endtask
