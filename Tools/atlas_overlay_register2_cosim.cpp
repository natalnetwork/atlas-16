// Offline relative-register test adapter. No physical MMIO or network.
#include "Vatlas_overlay_reg2_cosim_top.h"
#include "verilated.h"
#include <iostream>
#include <sstream>
#include <string>
#include <stdexcept>
using Model=Vatlas_overlay_reg2_cosim_top;
static uint64_t ticks=0;
static void tick(Model& t){++ticks;t.clk=0;t.eval();t.clk=1;t.eval();t.clk=0;t.eval();}
int main(int argc,char** argv){
    Verilated::commandArgs(argc,argv);Model t;
    t.clk=0;t.reset=1;t.lease_valid=0;t.avs_read=0;t.avs_write=0;t.avs_byteenable=15;
    for(int i=0;i<5;i++)tick(t);t.reset=0;t.lease_valid=1;for(int i=0;i<12;i++)tick(t);
    try{
        std::string line;
        while(std::getline(std::cin,line)){
            std::istringstream in(line);char kind;in>>kind;
            if(kind=='R'||kind=='W'){
                unsigned n;if(!(in>>n)||n<1||n>32)throw std::runtime_error("batch size");
                if(kind=='R')std::cout<<"R";
                for(unsigned i=0;i<n;i++){
                    unsigned addr;uint32_t value=0;
                    if(!(in>>addr)||addr>63)throw std::runtime_error("relative address");
                    if(kind=='W'&&!(in>>value))throw std::runtime_error("write data");
                    t.avs_address=addr;t.avs_writedata=value;t.avs_read=kind=='R';t.avs_write=kind=='W';t.eval();
                    if(t.avs_waitrequest)throw std::runtime_error("unexpected wait");
                    if(kind=='R')std::cout<<" "<<t.avs_readdata;
                    tick(t);t.avs_read=0;t.avs_write=0;t.eval();
                }
                if(kind=='W')std::cout<<"W";
                std::cout<<std::endl;continue;
            }
            if(kind=='L'){unsigned n;if(!(in>>n)||n>1)throw std::runtime_error("lease");
                t.lease_valid=n;for(int i=0;i<4;i++)tick(t);std::cout<<"L"<<std::endl;continue;}
            if(kind=='T'){unsigned n;if(!(in>>n)||n>1000000)throw std::runtime_error("ticks");
                for(unsigned i=0;i<n;i++)tick(t);std::cout<<"T"<<std::endl;continue;}
            if(kind=='D'){std::cout<<"D "<<t.retires<<" "<<t.bank_switches<<" "<<t.irq_entries<<" "<<t.irq_returns<<" "
                <<t.signature0<<" "<<t.signature1<<" "<<t.signature2<<" "<<t.signature_done<<" "<<unsigned(t.overlay_trap)<<" "<<ticks<<std::endl;continue;}
            if(kind=='Q'){t.lease_valid=0;tick(t);break;}
            throw std::runtime_error("unknown offline command");
        }
        t.final();return 0;
    } catch(const std::exception& e){t.lease_valid=0;tick(t);std::cerr<<e.what()<<std::endl;return 1;}
}
