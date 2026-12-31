"""BOOTMODE1: native checked ATLAS.CONF file and explicit boot preference.

Only an authenticated boot marker can initiate the existing bounded mount.
The optional browser adapter selects a disk and conveys a requested coldboot
mode, never writes the display mode. Native verified file overrides it.
"""
from atlas_dos_metadata import check_ne,clear,label,jump,replace_once
from atlas_modal_alert_link import put

# Desktop alert phase-local words are idle at boot. Clear before presentation.
PREF=14109;NOTICE=14105


def transform(h,c):
    start=h.index(label('DESKTOP_AUTO_BOOT'));end=h.index(label('DESKTOP_LAUNCH_EVENT'),start)
    old=h[start:end];assert '@23130\nD=D-A\n' in old and '@STORAGE_STATUS\n' in old
    new=label('DESKTOP_AUTO_BOOT')+'@14463\nD=M\nM=0\n@23130\nD=D-A\n@BOOT_AUTO_TEXT\nD;JEQ\nD=D-1\n@BOOT_AUTO_DESKTOP\nD;JEQ\nD=D-1\n@BOOT_MANUAL_DESKTOP\nD;JEQ\n'+jump('KEY_POLL')
    new+=label('BOOT_AUTO_TEXT')+clear(PREF,NOTICE)+jump('BOOT_AUTO_MOUNT')+label('BOOT_AUTO_DESKTOP')+clear(NOTICE)+put(PREF,1)+label('BOOT_AUTO_MOUNT')+'@STORAGE_STATUS\nD=M\n@1\nD=D&A\n@BOOT_NO_STORAGE\nD;JEQ\n'+put(14461,5)+jump('SHELL_MOUNT')
    new+=label('BOOT_NO_STORAGE')+f'@{PREF}\nD=M\n@BOOT_MANUAL_DESKTOP\nD;JNE\n'+clear(PREF,NOTICE)+jump('KEY_POLL')+label('BOOT_MANUAL_DESKTOP')+clear(PREF,NOTICE,14461,14462)+jump('SHELL_DESKTOP')
    h=h[:start]+new+h[end:]
    a=label('DESKTOP_LAUNCH_CONTINUE');h=replace_once(h,a,a+'@14461\nD=M\n@5\nD=D-A\n@BOOT_CONF_BEGIN\nD;JEQ\n')
    a='@14461\nD=M\n@5\nD=D-A\n@DESKTOP_AUTO_READY\nD;JEQ\n';h=replace_once(h,a,a.replace('@5\n','@8\n').replace('@DESKTOP_AUTO_READY','@BOOT_CONF_FINISH'))
    # New file selector is accepted only in the cold configuration phase.
    a=label('SHELL_RUN_START');h=replace_once(h,a,a+'@9664\nD=M\n@9\nD=D-A\n@BOOT_CONF_PARSE\nD;JEQ\n')
    a=label('SHELL_START_OUTPUT');h=replace_once(h,a,a+'@14461\nD=M\n@5\nD=D-A\n@BOOT_MOUNT_OUTPUT\nD;JEQ\n@2\nD=D-A\n@BOOT_CONF_OUTPUT\nD;JEQ\nD=D-1\n@BOOT_FONT_OUTPUT\nD;JEQ\n')
    s=label('BOOT_CONF_BEGIN')+check_ne(189,1,'BOOT_CONF_FATAL')+check_ne(14461,5,'BOOT_CONF_FATAL')+check_ne(14462,0,'BOOT_CONF_FATAL')+check_ne(14104,0,'BOOT_CONF_FATAL')+check_ne(43,0,'BOOT_CONF_FATAL')+put(14461,7)+put(9664,9)+put(9665,5)
    for i,ch in enumerate('ATLAS.CONF'):s+=put(165+i,ord(ch))
    s+=put(157,15)+clear(158)+jump('SHELL_FILE_COMMAND')
    s+=label('BOOT_CONF_PARSE')+check_ne(14461,7,'BOOT_CONF_FATAL')+check_ne(44,12,'BOOT_CONF_FATAL')+'@131\nD=M\n@14\nD=D-A\n@BOOT_CONF_INVALID\nD;JLT\n@5\nD=D-A\n@BOOT_CONF_INVALID\nD;JGT\n'
    prefix=b'BOOT_MODE='
    for i in range(5):s+=check_ne(4096+i,int.from_bytes(prefix[2*i:2*i+2],'little'),'BOOT_CONF_INVALID')
    s+='@131\nD=M\n@16\nD=D-A\n@BOOT_CONF_TEXT\nD;JLE\n'+jump('BOOT_CONF_DESKTOP')
    # Exact one-line ASCII native boot setting: no newline, LF, or CRLF.
    # All checks are only against in-bounds verified file words; unused odd
    # byte is canonical zero by existing file read validation.
    for name,value,variants in [('TEXT',b'TEXT',(b'',b'\n',b'\r\n')),('DESKTOP',b'DESKTOP',(b'',b'\n',b'\r\n'))]:
        s+=label('BOOT_CONF_'+name)
        for variant in variants:
            n=len(prefix+value+variant);s+=f'@131\nD=M\n@{n}\nD=D-A\n@BOOT_CONF_LENGTH_{n}\nD;JEQ\n'
        s+=jump('BOOT_CONF_INVALID')
        for variant in variants:
            v=value+variant;n=len(prefix+v);s+=label('BOOT_CONF_LENGTH_'+str(n));raw=v+(b'\0' if len(v)%2 else b'')
            for i in range(len(raw)//2):s+=check_ne(4101+i,int.from_bytes(raw[2*i:2*i+2],'little'),'BOOT_CONF_INVALID')
            s+=jump('BOOT_CONF_'+name+'_OK')
    s+=label('BOOT_CONF_TEXT_OK')+clear(PREF,NOTICE)+jump('BOOT_CONF_NEXT')+label('BOOT_CONF_DESKTOP_OK')+put(PREF,1)+clear(NOTICE)+jump('BOOT_CONF_NEXT')
    s+=label('BOOT_MOUNT_OUTPUT')+clear(PREF,NOTICE,14461,14462)+jump('BOOT_OUTPUT_NORMAL')
    s+=label('BOOT_CONF_OUTPUT')+'@188\nD=M\n@9\nD=D-A\n@BOOT_CONF_NEXT\nD;JEQ\n@188\nD=M\n@12\nD=D-A\n@BOOT_CONF_INVALID\nD;JEQ\n'+clear(PREF)+put(NOTICE,2)+jump('BOOT_CONF_NEXT')
    s+=label('BOOT_CONF_INVALID')+clear(PREF)+put(NOTICE,1)+label('BOOT_CONF_NEXT')+clear(9664,157,158)+put(14461,8)+jump('DESKTOP_LAUNCH_CONTINUE')
    # Font error keeps the original response in text mode; the desktop
    # itself has built-in glyphs and can still honor a proved desktop boot.
    s+=label('BOOT_FONT_OUTPUT')+f'@{PREF}\nD=M\n@BOOT_CONF_FINISH\nD;JNE\n@{NOTICE}\nD=M\n@BOOT_CONF_FINISH\nD;JNE\n'+clear(PREF,NOTICE,14461,14462)+jump('BOOT_OUTPUT_NORMAL')
    # Only after mount/config and font phase. No visible transient CLI
    # command or host-injected display request; reset signal is still TEXT.
    s+=label('BOOT_CONF_FINISH')+f'@{PREF}\nD=M\n@BOOT_CONF_DESKTOP_START\nD;JNE\n@{NOTICE}\nD=M\n@BOOT_CONF_NOTICE\nD;JNE\n'+clear(PREF,NOTICE,14461,14462)+jump('SHELL_FONT_OK')
    s+=label('BOOT_CONF_DESKTOP_START')+clear(PREF,NOTICE,14461,14462)+jump('SHELL_DESKTOP')
    s+=label('BOOT_CONF_NOTICE')+f'@{NOTICE}\nD=M\n@1\nD=D-A\n@BOOT_CONF_NOTICE_INVALID\nD;JEQ\n'+jump('BOOT_CONF_NOTICE_READ')
    for kind,status,string in [('INVALID',78,'\nATLAS.CONF INVALID\nATLAS> '),('READ',79,'\nATLAS.CONF READ ERROR\nATLAS> ')]:
        s+=label('BOOT_CONF_NOTICE_'+kind)+clear(PREF,NOTICE,14461,14462)+put(188,status)
        for i,ch in enumerate(string):s+=put(192+i,ord(ch))
        s+=clear(192+len(string))+jump('SHELL_START_OUTPUT')
    s+=label('BOOT_CONF_FATAL')+jump('BOOT_CONF_FATAL')
    # Entry after new boot branch permits original normal output path even
    # on font failure (without recursive dispatch).
    a='@BOOT_FONT_OUTPUT\nD;JEQ\n';h=replace_once(h,a,a+label('BOOT_OUTPUT_NORMAL'))
    return h,c+s
