/* Offline export of already assembled guest words. No writes to guest RAM,
 * no host assembler, no code execution. Only the fixed staging ABI is read. */
const AtlasMonitorExport=(()=>{
    const canonicalComp=new Set([42,63,58,12,48,13,49,15,51,31,55,14,50,2,19,7,0,21,112,113,115,119,114,66,83,71,64,85]);
    function validWord(w){
        return Number.isInteger(w)&&w>=0&&w<=65535&&
            (w<0x8000||((w&0xe000)===0xe000&&canonicalComp.has((w>>>6)&127)));
    }
    function valid(mem){
        if(!mem||mem.length<14752)return false;
        const n=mem[14140],symbols=mem[14143];
        if(!Number.isInteger(n)||n<1||n>128||!Number.isInteger(symbols)||symbols<0||symbols>16)return false;
        for(let i=0;i<n;i++)if(mem[14624+i]!==0||!validWord(mem[14200+i]))return false;
        return true;
    }
    function makeHackFile(mem){
        if(!valid(mem))throw new RangeError("Leerer, ungültiger oder nicht vollständig aufgelöster Programmpuffer.");
        let text="";
        for(let i=0;i<mem[14140];i++)text+=mem[14200+i].toString(2).padStart(16,"0")+"\n";
        return text;
    }
    return Object.freeze({validWord,valid,makeHackFile});
})();
if(typeof module!=="undefined"&&module.exports)module.exports=AtlasMonitorExport;
