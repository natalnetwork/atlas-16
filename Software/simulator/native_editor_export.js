/* Offline host export of the exact committed guest AtlasEdit document.
 * Does not execute text, touch guest memory/MMIO, allocate pages, write
 * an AtlasFS image, or access the host filesystem. Export is a UI action.
 */
const AtlasNativeEditorExport=(()=>{
    "use strict";
    const ext=["txt","bas","py","c","jack","asm"];
    const bounded=(n,lo,hi)=>Number.isInteger(n)&&n>=lo&&n<=hi;
    function ready(cpu,kind="editor"){
        if(kind!=="editor"&&kind!=="writer")return false;
        const m=cpu?.mem;
        return !!(m&&m.length>=16384&&m[155]===14&&m[9905]===(kind==="writer"?2:1)&&m[2785]===1&&
            m[2804]===1&&bounded(m[2806],0,1)&&bounded(m[2805],1,2)&&
            cpu.keyboard===0&&m[23]===0&&!cpu.textPending&&!cpu.vgaDelay&&!cpu.modeDelay&&
            !cpu.blitBusy&&!m[13619]&&cpu.graphics===(m[2805]===2));
    }
    function snapshot(cpu,program,kind="editor"){
        if(!ready(cpu,kind))throw new Error("Editor busy or no committed editor document");
        const m=cpu.mem,sel=m[2806],mode=m[2805];
        // The native launcher uses filename identity for highlighting,
        // which alone does not authenticate executable contents. The
        // PC export adapter also compares the exact bundled editor words.
        if(!program||!bounded(program.length,12,2048)||program[0]!==0x5441||program[1]!==0x3358)
            throw new Error("Invalid expected editor code");
        for(let i=0;i<program.length;i++){
            const a=i<1632?14752+i:2368+i-1632;
            if(m[a]!==program[i])throw new Error("Loaded editor code does not match the bundled AtlasEdit");
        }
        // Only the published paired bank is read. page(index) without
        // allocate=true is a pure lookup in the functional model.
        const s=cpu.page(208+sel),f=cpu.page(210+sel);
        if(!s||!f||s.length!==4096||f.length!==4096)throw new Error("Missing committed editor frame");
        const n=s[0],caret=s[1],count=f[0],total=f[1];
        if(!bounded(n,0,1024)||!bounded(caret,0,n)||s[3]!==mode||
            !bounded(count,1,32)||!bounded(total,0,3504)||f[2]!==1||f[3]!==mode)
            throw new Error("Invalid committed editor document/frame");
        let offset=0,view=-1;
        for(let i=0;i<count;i++){
            const p=4+i*8,itemKind=f[p],start=f[p+6],length=f[p+7];
            if(![36,37,38].includes(itemKind)||start!==offset||!bounded(length,0,total-offset))
                throw new Error("Invalid editor frame payload extent");
            if(itemKind===37){
                if(view!==-1||length!==n||f[p+5]!==caret)throw new Error("Editor frame does not match document state");
                if(kind==="writer"){
                    const rect=mode===1?[25,3,56,29]:[31,62,792,382];
                    if(rect.some((v,j)=>f[p+1+j]!==v))throw new Error("Writer frame page width mismatch");
                }
                view=start;
            }
            offset+=length;
        }
        if(view<0||offset!==total)throw new Error("Missing committed editor document view");
        const chars=[];
        for(let i=0;i<n;i++){
            const c=s[64+i];
            if(!(c===10||bounded(c,32,126))||f[260+view+i]!==c)
                throw new Error("Invalid editor document character or inconsistent frame");
            chars.push(c);
        }
        // The setup currently active in the actual native editor decides
        // the suggested extension. The original NEW basename is not retained.
        const slot=m[9668],id=slot===1?m[9670]:slot===2?m[9673]:0;
        const filename=kind==="writer"?"atlas-writer.txt":"atlas-edit."+ext[bounded(id,0,5)?id:0];
        if(!ready(cpu,kind)||m[2806]!==sel||m[2805]!==mode)throw new Error("Editor document changed during export");
        return Object.freeze({text:String.fromCharCode(...chars),filename,caret});
    }
    return Object.freeze({ready,snapshot});
})();
if(typeof module!=="undefined"&&module.exports)module.exports=AtlasNativeEditorExport;
