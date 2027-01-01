/* MIT: typed keyboard projection, separate from legacy raw mailbox daemon. */
#include "atlas_keyboard_input.h"
#include <stddef.h>
#include <string.h>
static bool bit(const uint8_t *b,unsigned n){return (b[n/8]>>(n%8))&1u;}
static void set(uint8_t *b,unsigned n,bool v){uint8_t mask=(uint8_t)(1u<<(n%8));if(v)b[n/8]|=mask;else b[n/8]&=(uint8_t)~mask;}
static uint16_t translate(const atlas_keyboard_input *k,unsigned n){
    static const char normal[KEY_MAX+1]={
     [KEY_A]='a',[KEY_B]='b',[KEY_C]='c',[KEY_D]='d',[KEY_E]='e',[KEY_F]='f',[KEY_G]='g',[KEY_H]='h',[KEY_I]='i',[KEY_J]='j',[KEY_K]='k',[KEY_L]='l',[KEY_M]='m',[KEY_N]='n',[KEY_O]='o',[KEY_P]='p',[KEY_Q]='q',[KEY_R]='r',[KEY_S]='s',[KEY_T]='t',[KEY_U]='u',[KEY_V]='v',[KEY_W]='w',[KEY_X]='x',[KEY_Y]='y',[KEY_Z]='z',
     [KEY_1]='1',[KEY_2]='2',[KEY_3]='3',[KEY_4]='4',[KEY_5]='5',[KEY_6]='6',[KEY_7]='7',[KEY_8]='8',[KEY_9]='9',[KEY_0]='0',[KEY_SPACE]=' ',[KEY_MINUS]='-',[KEY_EQUAL]='=',[KEY_LEFTBRACE]='[',[KEY_RIGHTBRACE]=']',[KEY_BACKSLASH]='\\',[KEY_SEMICOLON]=';',[KEY_APOSTROPHE]='\'',[KEY_GRAVE]='`',[KEY_COMMA]=',',[KEY_DOT]='.',[KEY_SLASH]='/' };
    static const char shifted[KEY_MAX+1]={
     [KEY_1]='!',[KEY_2]='@',[KEY_3]='#',[KEY_4]='$',[KEY_5]='%',[KEY_6]='^',[KEY_7]='&',[KEY_8]='*',[KEY_9]='(',[KEY_0]=')',[KEY_SPACE]=' ',[KEY_MINUS]='_',[KEY_EQUAL]='+',[KEY_LEFTBRACE]='{',[KEY_RIGHTBRACE]='}',[KEY_BACKSLASH]='|',[KEY_SEMICOLON]=':',[KEY_APOSTROPHE]='"',[KEY_GRAVE]='~',[KEY_COMMA]='<',[KEY_DOT]='>',[KEY_SLASH]='?' };
    switch(n){case KEY_ENTER:case KEY_KPENTER:return 128;case KEY_BACKSPACE:return 129;case KEY_LEFT:return 130;case KEY_UP:return 131;case KEY_RIGHT:return 132;case KEY_DOWN:return 133;case KEY_HOME:return 134;case KEY_END:return 135;case KEY_PAGEUP:return 136;case KEY_PAGEDOWN:return 137;case KEY_INSERT:return 138;case KEY_DELETE:return 139;case KEY_ESC:return 140;case KEY_F1:return 141;case KEY_F2:return 142;case KEY_F3:return 143;case KEY_F4:return 144;case KEY_F5:return 145;case KEY_F6:return 146;case KEY_F7:return 147;case KEY_F8:return 148;case KEY_F9:return 149;case KEY_F10:return 150;case KEY_F11:return 151;case KEY_F12:return 152;case KEY_TAB:return 9;default:break;}
    bool shift=bit(k->held,KEY_LEFTSHIFT)||bit(k->held,KEY_RIGHTSHIFT);unsigned char c=(unsigned char)normal[n];
    if(c>='a'&&c<='z')return (uint16_t)((shift!=k->caps)?c-'a'+'A':c);
    return (uint16_t)(shift&&shifted[n]?(unsigned char)shifted[n]:c);
}
static int publish(atlas_keyboard_input *k,uint16_t v,bool force){
    if(!force&&k->published==v)return 0;
    if(k->emit(k->context,v)){k->faulted=true;k->attached=false;return -1;}
    k->published=v;return 0;
}
static void snapshot(atlas_keyboard_input *k,const uint8_t keys[ATLAS_KBD_BITMAP_BYTES],bool caps){
    memset(k->order,0,sizeof k->order);k->sequence=0;memcpy(k->held,keys,sizeof k->held);memcpy(k->suppress,keys,sizeof k->suppress);k->caps=caps;
}
int atlas_keyboard_attach(atlas_keyboard_input *k,atlas_keyboard_emit emit,void *ctx,const uint8_t keys[ATLAS_KBD_BITMAP_BYTES],bool caps){
    if(!k||k->attached||k->faulted||!emit||!keys)return -1;
    k->emit=emit;k->context=ctx;k->dropped=false;k->resync_required=false;k->attached=true;snapshot(k,keys,caps);return publish(k,0,true);
}
static int refresh(atlas_keyboard_input *k){
    uint64_t latest=0;uint16_t c=0;
    for(unsigned n=0;n<=KEY_MAX;n++)if(k->order[n]>latest){latest=k->order[n];c=translate(k,n);}
    return publish(k,c,false);
}
int atlas_keyboard_event(atlas_keyboard_input *k,uint16_t type,uint16_t code,int32_t value){
    if(!k||!k->attached||k->faulted)return -1;
    if(type==EV_SYN&&code==SYN_DROPPED){memset(k->order,0,sizeof k->order);k->dropped=true;k->resync_required=false;return publish(k,0,false);}
    if(k->dropped){if(type==EV_SYN&&code==SYN_REPORT){k->dropped=false;k->resync_required=true;return 2;}return 0;}
    if(k->resync_required)return 2;
    if(type!=EV_KEY||code>KEY_MAX||(value!=0&&value!=1))return 0;
    bool pressed=value==1,was=bit(k->held,code);if(pressed==was)return 0;set(k->held,code,pressed);
    if(!pressed){set(k->suppress,code,false);k->order[code]=0;return refresh(k);}
    if(bit(k->suppress,code))return 0;
    if(code==KEY_CAPSLOCK){k->caps=!k->caps;return refresh(k);}
    if(code==KEY_LEFTSHIFT||code==KEY_RIGHTSHIFT)return refresh(k);
    if(!translate(k,code))return 0;
    if(k->sequence==UINT64_MAX){k->faulted=true;k->attached=false;return -1;}
    k->order[code]=++k->sequence;return refresh(k);
}
int atlas_keyboard_resync(atlas_keyboard_input *k,const uint8_t keys[ATLAS_KBD_BITMAP_BYTES],bool caps){
    if(!k||!k->attached||k->faulted||!keys||!k->resync_required||k->dropped)return -1;
    snapshot(k,keys,caps);k->resync_required=false;return publish(k,0,false);
}
int atlas_keyboard_disconnect(atlas_keyboard_input *k){
    if(!k||!k->attached||k->faulted)return -1;
    int r=publish(k,0,false);k->attached=false;memset(k->order,0,sizeof k->order);return r;
}
