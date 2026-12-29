// Cooperative isolated native BASIC INPUT test caller; no board/peripheral access.
`timescale 1ns/1ps
module tb_native_basic_input #(parameter integer PROMPT_TEST=0, parameter integer MOD_TEST=0, parameter integer STRING_INPUT_TEST=0, parameter integer VAL_TEST=0, parameter integer STR_TEST=0, parameter integer CONCAT_TEST=0, parameter integer CHR_TEST=0);
  reg clk=0,rst=1;
  wire [14:0] pc;
  wire [15:0] addr,dout;
  wire we;
  reg [15:0] rom[0:32767],ram[0:16383],source[0:2047];
  wire [15:0] insn=rom[pc];
  wire [15:0] din=addr<16384?ram[addr]:16'hxxxx;
  hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),
    .mem_in(din),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc));
  integer n,ret,cycles,steps=0,reads=0,writes=0,j;
  reg[1023:0] romfile;
  task pulse; begin #1; clk=1; #1; clk=0; #1; end endtask
  function guard(input [15:0] a,input wr);
    guard=(a>=4096&&a<4276)||(a>=4280&&a<=4301)||(a>=4320&&a<4448)||
      (a>=4450&&a<=4475)||(a>=4480&&a<=4485&&(!wr||a>=4482))||
      (a>=4512&&a<4576)||(a>=4580&&a<=4595)||(a>=4600&&a<=4688&&(!wr||a>=4601))||
      (a>=4800&&a<=5865)||(PROMPT_TEST&&a>=5869&&a<=5875)||(MOD_TEST&&a==5876)||(CONCAT_TEST&&a>=5887&&a<=5899)||(VAL_TEST&&a>=5887&&a<=5895)||(STRING_INPUT_TEST&&((a>=5877&&a<=5886)||(a>=5900&&a<6144)))||(a>=2304&&a<2304+7*ram[4602]&&a<4096)||
      (!wr&&a>=256&&a<256+n);
  endfunction
  always @(posedge clk)if(!rst)begin
    if(insn[15]&&insn[12])begin
      if(!guard(addr,0))$fatal(1,"invalid read %h pc %h",addr,pc);
      reads=reads+1;
    end
    if(we)begin
      if(!guard(addr,1))$fatal(1,"invalid write %h pc %h",addr,pc);
      ram[addr]<=dout;writes=writes+1;
    end
  end
  task run;
    begin
      cycles=0;
      while(pc!==ret&&cycles<1500000)begin pulse;cycles=cycles+1;end
      if(pc!==ret)$fatal(1,"timeout");
      steps=steps+cycles;
      for(j=0;j<n;j=j+1)if(ram[256+j]!==source[j])$fatal(1,"source mutation");
    end
  endtask
  task start(input string s,input integer budget);
    begin
      n=s.len();
      for(j=0;j<n;j=j+1)begin source[j]=16'(s[j]);ram[256+j]=source[j];end
      ram[4480]=16'(ret);ram[4481]=16'(n);ram[4482]=0;
      ram[4483]=99;ram[4484]=99;ram[4485]=99;ram[4600]=16'(budget);ram[5850]=0;
      rst=1;pulse;rst=0;run;
    end
  endtask
  task checkresult(input integer st,value,count,line);
    if(ram[4482]!==16'(st)||ram[4483]!==16'(value)||ram[4484]!==16'(count)||ram[4485]!==16'(line))
      $fatal(1,"status/value/count/line %h %h %h %h",ram[4482],ram[4483],ram[4484],ram[4485]);
  endtask
  task suspended(input integer target,line);
    begin
      checkresult(12,0,0,0);
      if(ram[5847]!==1||ram[5848]!==16'(target)||ram[4619]!==16'(line))$fatal(1,"suspension context");
    end
  endtask
  task resume(input integer value);
    begin ram[5849]=16'(value);ram[5850]=1;pulse;steps=steps+1;run;end
  endtask
  task cancel;
    begin ram[5850]=2;pulse;steps=steps+1;run;end
  endtask
  task decimal(input string value,input integer valid,expected);
    integer k;
    begin
      for(k=0;k<6;k=k+1)ram[5851+k]=16'hdead;
      for(k=0;k<value.len()&&k<6;k=k+1)ram[5851+k]=16'(value[k]);
      ram[5857]=16'(value.len());ram[5859]=16'(ret);ram[5849]=16'hbeef;
      ram[5850]=3;pulse;steps=steps+1;run;
      if(ram[5858]!==16'(valid)||ram[5849]!==16'(expected))$fatal(1,"decimal %s status %h value %h",value,ram[5858],ram[5849]);
    end
  endtask
  task resume_string(input string value);
    integer k;
    begin
      for(k=0;k<32;k=k+1)ram[5900+k]=16'hdead;
      for(k=0;k<value.len()&&k<32;k=k+1)ram[5900+k]=16'(value[k]);
      ram[5857]=16'(value.len());ram[5850]=4;pulse;steps=steps+1;run;
    end
  endtask
  task label_raw(input string expected);
    integer q;
    begin
      if(ram[5870]!==16'(expected.len()))$fatal(1,"prompt raw length");
      if(expected.len()>0)begin
        if(ram[5869]<256||ram[5869]+ram[5870]>256+n)$fatal(1,"prompt descriptor source bounds");
        for(q=0;q<expected.len();q=q+1)if(ram[ram[5869]+q]!==16'(expected[q]))$fatal(1,"prompt raw source mismatch");
      end
    end
  endtask
  initial begin
    if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("return_pc=%d",ret))$fatal(1,"args");
    $readmemh(romfile,rom);
    for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
    start("PRINT 7\nINPUT A\nPRINT A\nEXIT A",40);suspended(0,2);
    if(ram[4250]!==0)$fatal(1,"premature assignment");
    resume(-32768);checkresult(1,32768,2,0);
    if(ram[4512]!==7||ram[4513]!==32768||ram[4250]!==1||ram[5847]!==0)$fatal(1,"output or assignment");
    start("A=17\n input \t a \t\nINPUT Z\nEXIT A+Z",40);suspended(0,2);
    if(ram[4224]!==17)$fatal(1,"value changed");
    resume(20);suspended(25,3);resume(22);checkresult(1,42,0,0);
    start("I=0\nWHILE I<2\nINPUT A\nPRINT A\nI=I+1\nWEND\nEXIT I",40);suspended(0,3);
    resume(1);suspended(0,3);resume(2);checkresult(1,2,2,0);
    if(ram[4512]!==1||ram[4513]!==2)$fatal(1,"loop output");
    start("PRINT 9\nINPUT B\nEXIT B",40);suspended(1,2);cancel;checkresult(11,0,0,2);
    if(ram[5847]!==0||ram[4251]!==0)$fatal(1,"cancel assignment");
    if(STRING_INPUT_TEST)start("PRINT 8\nINPUT A$$",40);else start("PRINT 8\nINPUT A$",40);checkresult(2,0,0,2);
    start("INPUT A\nPRINT 1",1);suspended(0,1);resume(0);checkresult(7,0,0,2);
    resume(4);checkresult(2,0,0,0);
    start("PRINT 42",40);checkresult(1,0,1,0);
    decimal("32767",1,32767);decimal("-32768",1,32768);decimal("+0",1,0);
    decimal("000001",1,1);decimal("-00001",1,65535);
    decimal("32768",2,48879);decimal("-32769",2,48879);
    decimal("1234567",2,48879);decimal("1x",2,48879);decimal("+",2,48879);decimal("",2,48879);
    if(PROMPT_TEST)begin
      start("PRINT 7\nINPUT \"First value\";A\nINPUT \"He said \"\"yes\"\"\";B\nEXIT A+B",40);
      suspended(0,2);label_raw("First value");resume(20);
      suspended(1,3);label_raw("He said \"\"yes\"\"");resume(22);checkresult(1,42,1,0);
      start("INPUT \"\";A\nINPUT \"lower Case\";Z\nINPUT B\nEXIT Z",40);
      suspended(0,1);label_raw("");resume(0);suspended(25,2);label_raw("lower Case");resume(42);
      suspended(1,3);label_raw("");resume(0);checkresult(1,42,0,0);
      start("PRINT 8\nINPUT \"bad\" A",40);checkresult(2,0,0,2);
      start("INPUT \"cancel\";A",40);suspended(0,1);label_raw("cancel");cancel;checkresult(11,0,0,1);
    end
    if(MOD_TEST)begin
      start("PRINT -7 MOD 3\nPRINT 7 MOD -3\nPRINT -32768 MOD -1\nPRINT 2+10 MOD 4\nPRINT 10 MOD 4*3",40);
      checkresult(1,0,5,0);
      if(ram[4512]!==16'hffff||ram[4513]!==1||ram[4514]!==0||ram[4515]!==4||ram[4516]!==6)$fatal(1,"signed MOD/precedence");
      start("PRINT 11\nPRINT 7 MOD 0",40);checkresult(8,0,0,2);
      start("PRINT 7 MODX",40);checkresult(2,0,0,1);
      start("PRINT 10 mod 3\nPRINT 8/3 MOD 2",40);checkresult(1,0,2,0);
      if(ram[4512]!==1||ram[4513]!==0)$fatal(1,"MOD case/division");
    end
    if(STRING_INPUT_TEST)begin
      start("INPUT \"Name\";A$\nB$=A$\nPRINT A$\nINPUT A$\nPRINT B$\nPRINT A$\nPRINT LEN(A$)\nPRINT ASC(B$)\nC$=MID$(B$,7,4)\nPRINT C$\nIF A$=\"World\" THEN\nPRINT \"OK\"\nENDIF\nEXIT LEN(A$)",60);
      suspended(0,1);if(ram[5877]!==1||ram[5878]!==5932)$fatal(1,"string type/reset");
      resume_string("Atlas \"16\"");suspended(0,4);
      if(ram[5728]!==5932||ram[5729]!==5932||ram[5754]!==13||ram[5780]!==10)$fatal(1,"immutable alias descriptor");
      resume_string("World");checkresult(1,5,7,0);
      if(ram[4512]!==5932||ram[4513]!==5932||ram[4514]!==5944||ram[4515]!==5||ram[4516]!==65||ram[5728]!==5944||ram[5729]!==5932||ram[5878]!==5949)$fatal(1,"string assignment/snapshots");
      start("INPUT A$\nPRINT LEN(A$)\nEXIT 7",40);suspended(0,1);resume_string("");checkresult(1,7,1,0);
      if(ram[4512]!==0||ram[5878]!==5932)$fatal(1,"empty string");
      start("INPUT A$\nPRINT A$\nINPUT A$\nINPUT A$\nINPUT A$\nEXIT 99",40);
      suspended(0,1);resume_string({32{8'h22}});suspended(0,3);
      resume_string({32{8'h22}});suspended(0,4);resume_string({32{8'h22}});suspended(0,5);
      if(ram[5878]!==6124)$fatal(1,"arena expected bound");
      resume_string({32{8'h22}});checkresult(6,0,0,5);
      if(ram[5878]!==6124||ram[5728]!==6060||ram[5754]!==65)$fatal(1,"capacity failure mutated descriptor");
    end
    if(VAL_TEST)begin
      start("INPUT A$\nB$=A$\nINPUT A$\nPRINT VAL(A$)+VAL(B$)\nEXIT VAL(B$)",60);
      suspended(0,1);resume_string("-100");suspended(0,3);resume_string("142");checkresult(1,65436,1,0);
      if(ram[4512]!==42||ram[4800]!==0||ram[5728]!==5936||ram[5729]!==5932)$fatal(1,"VAL typed alias");
      start("A$=\"32768\"\nPRINT 9\nEXIT VAL(A$)",40);checkresult(3,0,0,3);
      start("A$=\"-32768\"\nEXIT VAL(A$)",40);checkresult(1,32768,0,0);
    end
    if(STR_TEST)begin
      start("A$=STR$(-32768)\nB$=A$\nPRINT A$\nA$=STR$(32767)\nPRINT B$\nPRINT A$\nEXIT VAL(B$)",60);
      checkresult(1,32768,3,0);
      if(ram[4512]!==5932||ram[4513]!==5932||ram[4514]!==5938||ram[5728]!==5938||ram[5729]!==5932)$fatal(1,"STR immutable alias");
      start("FOR I=1 TO 35\nA$=STR$(-32768)\nNEXT I\nB$=STR$(42)\nPRINT B$\nA$=STR$(1)",200);
      checkresult(6,0,0,6);
      if(ram[5878]!==6144||ram[5728]!==6136||ram[5729]!==6142)$fatal(1,"STR full arena atomic");
    end
    if(CONCAT_TEST)begin
      start("INPUT A$\nB$=A$+\"!\"\nPRINT B$\nINPUT A$\nPRINT B$\nPRINT A$+\"?\"\nEXIT LEN(B$)",60);
      suspended(0,1);resume_string("a\"b");suspended(0,4);resume_string("new");checkresult(1,4,3,0);
      if(ram[4512]!==5936||ram[4513]!==5936||ram[4514]!==5944||ram[5878]!==5948)$fatal(1,"concat input alias");
      start({"A$=\"",{100{8'h78}},"\"\nB$=\"",{100{8'h79}},"\"\nC$=A$+B$+\"abcdefghijkl\"\nD$=C$\nC$=D$+\"x\""},80);
      checkresult(6,0,0,5);
      if(ram[5878]!==6144||ram[5730]!==5932||ram[5731]!==5932)$fatal(1,"concat exact capacity and atomic alias");
    end
    if(CHR_TEST)begin
      start("A$=CHR$(34)\nB$=CHR$(65)\nC$=A$+B$+A$\nPRINT C$\nPRINT LEN(C$)\nPRINT CHR$(66)\nEXIT ASC(B$)",60);
      checkresult(1,65,3,0);
      if(ram[4512]!==5935||ram[4513]!==3||ram[4514]!==5940||ram[5878]!==5941||ram[5754]!==3||ram[5780]!==1)$fatal(1,"CHR quote pair and decoded length");
      start("PRINT \"Withheld\"\nA$=CHR$(13)",40);checkresult(10,0,0,2);
      if(ram[5878]!==5932||ram[5754]!==0)$fatal(1,"CHR control no allocation");
    end
    $display("PASS isolated native INPUT actual CPU RTL %0d steps %0d reads %0d writes",steps,reads,writes);
    $finish;
  end
endmodule
