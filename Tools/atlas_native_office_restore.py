"""Isolated native typed-state restore + same-mode redraw experiment.
Candidate bytes originate from independently verified C typed decoder;
fixture controls staging and marker. Not a production guest/file API or
memory allocation. Actual publication reuses native inactive state/frame
transaction and existing selector/read/write failure semantics.
"""
import struct
from atlas_atx3_banked import source as banked_source
from atlas_native_office_identity import expected_image
from atlas_native_office_projection import put,zero,jump,check,move

def source(profile,mutation=None):
    raw=expected_image(profile);header=struct.unpack_from('<12H',raw);size=64+header[8]
    s=banked_source()
    tag='@2805\nD=M\n@2802\nD=D-M\n@A3E_OK\nD;JEQ\n'
    assert s.count(tag)==1
    if mutation!='drop-restore-branch':
        s=s.replace(tag,'@3786\nD=M\n@2\nD=D-A\n@IMPORT_COPY_SETUP\nD;JEQ\n'+tag,1)
    s+='(OFFICE_IMPORT)\n'+zero([3788])
    s+=check(3786,1,'IMPORT_DENIED')+check(2785,1,'IMPORT_DENIED')+check(20,2,'IMPORT_DENIED')
    if mutation!='drop-length':
        s+=check(3787,size,'IMPORT_DENIED')
    s+=check(14756,header[4],'IMPORT_DENIED')+check(14760,header[8],'IMPORT_DENIED')
    s+='@2805\nD=M-1\n@IMPORT_MODE\nD;JEQ\nD=D-1\n@IMPORT_DENIED\nD;JNE\n(IMPORT_MODE)\n'
    if mutation!='drop-scratch':
        s+=put(3790,5500)+'(IMPORT_CHECK)\n@3790\nA=M\nD=M\n@IMPORT_DENIED\nD;JNE\n@3790\nMD=M+1\n@5570\nD=D-A\n@IMPORT_CHECK\nD;JLT\n'
    s+=put(3786,2)+put(2800,'IMPORT_DONE')+put(2801,3)+move(2805,2802)+zero([2803])+jump('ATX3_EVENT')
    s+='(IMPORT_COPY_SETUP)\n@2806\nD=M\n@IMPORT_BANK1\nD;JEQ\nD=D-1\n@A3E_FORMAT\nD;JNE\n'+zero([2822])+jump('IMPORT_COPY_INIT')
    s+='(IMPORT_BANK1)\n'+put(2822,1)+'(IMPORT_COPY_INIT)\n'
    s+=put(2813,256)+put(2819,256)+put(2826,28672)+put(2818,5500)+put(2820,size)
    s+='(IMPORT_COPY)\n@2820\nD=M\n@A3E_READY\nD;JEQ\n@2818\nA=M\nD=M\n@2819\nA=M\nM=D\n@2818\nM=M+1\n@2819\nM=M+1\n@2820\nM=M-1\n'+jump('IMPORT_COPY')
    s+='(IMPORT_DONE)\n'+check(2804,1,'IMPORT_DENIED')+put(3788,1)+jump('IMPORT_SCRUB')
    s+='(IMPORT_DENIED)\n'+put(3788,2)+jump('IMPORT_SCRUB')
    s+='(IMPORT_SCRUB)\n'+put(3790,5500)+'(IMPORT_SCRUB_NEXT)\n@3790\nA=M\nM=0\n@3790\nMD=M+1\n@'+str(5500+size)+'\nD=D-A\n@IMPORT_SCRUB_NEXT\nD;JLT\n'+zero([3790,3787,3786])+jump('RETURN')
    return s
