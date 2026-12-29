/* Immutable AtlasFS v1 copy constructor for browser-side editor export.
 * No disk/guest writes, no external resources, no implicit replacement.
 */
(function(root){
    "use strict";
    const SECTOR=512,MAX_SECTORS=32767,MAX_FILES=256,ENTRY=32;
    const ceilSectors=n=>Math.ceil(n/SECTOR);
    function fail(msg){throw new Error(msg);}
    function canonical(name){
        const m=typeof name==="string"&&/^[A-Z0-9][A-Z0-9._-]{0,15}$/.exec(name);
        if(!m||m[0]!==name)fail("Ungültiger AtlasFS-Dateiname");
        return name;
    }
    function zero(bytes,start,end){for(let i=start;i<end;i++)if(bytes[i]!==0)return false;return true;}
    function sum16(bytes,start,end){
        let s=0;for(let i=start;i<end;i+=2)s=(s+bytes[i]+256*bytes[i+1])&65535;return s;
    }
    function parse(bytes){
        if(!(bytes instanceof Uint8Array)||bytes.length<2*SECTOR||bytes.length>MAX_SECTORS*SECTOR||bytes.length%SECTOR)fail("Ungültige Abbildlänge");
        const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),get=(o)=>view.getUint16(o,true);
        if(get(0)!==0x5441||get(2)!==0x5346||get(4)!==1||get(6)!==1||sum16(bytes,0,SECTOR)||!zero(bytes,22,SECTOR))fail("Ungültiger AtlasFS-Superblock");
        const total=get(8),start=get(10),dsects=get(12),count=get(14),dataStart=get(16);
        if(total!==bytes.length/SECTOR||count>MAX_FILES||start!==1||dsects!==Math.max(1,Math.ceil(count/16))||dataStart!==1+dsects||dataStart>total)fail("Ungültiges AtlasFS-Verzeichnis");
        if(sum16(bytes,SECTOR,dataStart*SECTOR)!==get(18)||!zero(bytes,SECTOR+count*ENTRY,dataStart*SECTOR))fail("Ungültige Verzeichnis-Prüfsumme oder Auffüllung");
        const files=new Map();let previous="",next=dataStart;
        for(let i=0;i<count;i++){
            const o=SECTOR+i*ENTRY,n=get(o+2);
            if(get(o)!==1||get(o+30)!==0||n<1||n>16||!zero(bytes,o+4+n,o+20))fail("Ungültiger Dateieintrag");
            const name=canonical(String.fromCharCode(...bytes.slice(o+4,o+4+n)));
            if(name<=previous)fail("Dateinamen nicht eindeutig sortiert");
            previous=name;
            const base=get(o+20),sectors=get(o+22),size=get(o+24)+65536*get(o+26),sum=get(o+28);
            if(sectors!==ceilSectors(size))fail("Ungültige Dateigröße");
            if(!sectors){
                if(base||size||sum)fail("Ungültige leere Datei");
                files.set(name,new Uint8Array(0));continue;
            }
            if(base!==next||base+sectors>total)fail("Dateibereich überlappt oder ist außerhalb des Abbilds");
            const first=base*SECTOR,end=(base+sectors)*SECTOR;
            if(!zero(bytes,first+size,end)||sum16(bytes,first,end)!==sum)fail("Ungültige Datei-Prüfsumme oder Auffüllung");
            files.set(name,bytes.slice(first,first+size));next+=sectors;
        }
        if(next!==total)fail("Nicht zugeordneter Datenbereich");
        return files;
    }
    function build(files){
        if(files.size>MAX_FILES)fail("Zu viele Dateien im Abbild");
        const entries=[...files.entries()].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0);
        const dsects=Math.max(1,Math.ceil(entries.length/16)),dataStart=1+dsects;
        let total=dataStart;
        for(const [name,data] of entries){canonical(name);if(!(data instanceof Uint8Array))fail("Dateibytes erforderlich");total+=ceilSectors(data.length);}
        if(total>MAX_SECTORS)fail("Abbildkapazität überschritten");
        const bytes=new Uint8Array(total*SECTOR),view=new DataView(bytes.buffer),put=(o,v)=>view.setUint16(o,v,true);
        let next=dataStart;
        entries.forEach(([name,data],i)=>{
            const o=SECTOR+i*ENTRY,size=data.length,sectors=ceilSectors(size),base=sectors?next:0;
            if(sectors)bytes.set(data,base*SECTOR);
            put(o,1);put(o+2,name.length);for(let j=0;j<name.length;j++)bytes[o+4+j]=name.charCodeAt(j);
            put(o+20,base);put(o+22,sectors);put(o+24,size&65535);put(o+26,Math.floor(size/65536));
            put(o+28,sectors?sum16(bytes,base*SECTOR,(base+sectors)*SECTOR):0);next+=sectors;
        });
        const h=[0x5441,0x5346,1,1,total,1,dsects,entries.length,dataStart,sum16(bytes,SECTOR,dataStart*SECTOR)];
        h.push((-h.reduce((a,b)=>a+b,0))&65535);h.forEach((v,i)=>put(i*2,v));
        return bytes;
    }
    function copyWithText(image,name,text,replace=false){
        canonical(name);
        // Only source/document names; do not overwrite executable, font
        // or syntax profile files from the text editor.
        if(!/\.(?:BAS|BASIC|PY|C|H|CC|CPP|JACK|ASM|TXT|MD)$/.test(name))fail("Dateiname benötigt eine unterstützte Text-Erweiterung");
        if(typeof text!=="string"||text.length>1024||Array.from(text).some(c=>c!=="\n"&&(c.charCodeAt(0)<32||c.charCodeAt(0)>126)))fail("Ungültiger Editor-Quelltext (ASCII/LF, max. 1024 Zeichen)");
        const files=parse(image);
        if(files.has(name)&&replace!==true)fail("Datei bereits vorhanden; anderen Namen wählen oder Ersetzen in der Kopie bestätigen");
        files.set(name,Uint8Array.from(text,c=>c.charCodeAt(0)));
        const result=build(files);
        // Validate the newly constructed canonical image as well.
        const checked=parse(result);
        if(checked.size!==files.size)fail("Abbild-Kopie inkonsistent");
        for(const [key,value] of files){
            const copy=checked.get(key);
            if(!copy||copy.length!==value.length)fail("Abbild-Kopie inkonsistent");
            for(let i=0;i<copy.length;i++)if(copy[i]!==value[i])fail("Abbild-Kopie inkonsistent");
        }
        return result;
    }
    function singleText(name,text){return copyWithText(build(new Map()),name,text);}
    // BEGIN ATX3 app-copy extension (explicit binary export only).
    function validateApp(data){
        if(!(data instanceof Uint8Array)||data.length<28||data.length>4096||
           data[0]!==65||data[1]!==84||data[2]!==88||data[3]!==51)fail("Ungültiges ATX3-Programm");
        const v=new DataView(data.buffer,data.byteOffset,data.byteLength),get=o=>v.getUint16(o,true);
        const n=get(8),flags=get(10),te=get(12),ge=get(14),mem=get(16),budget=get(18);
        if(get(4)!==3||get(6)!==24||n<1||n>1018||data.length!==24+4*n||flags<1||flags>3||
           ((flags&1)?te>=n:te!==65535)||((flags&2)?ge>=n:ge!==65535)||mem<1||mem>2048||budget<1||budget>32767||get(20)||get(22))fail("Ungültiger ATX3-Header");
        for(let i=0;i<n;i++){
            const op=get(24+4*i),arg=get(26+4*i);
            const ok=op===1||op===18&&arg>=32&&arg<=39||
                (op===13||op===14)&&arg<n||(op===15||op===16)&&arg<64||
                ((op>=2&&op<=12)||[19,20,21].includes(op))&&arg===0;
            if(!ok)fail("Ungültige ATX3-Instruktion");
        }
        return flags;
    }
    function checkedBuild(files){
        const result=build(files),checked=parse(result);
        if(checked.size!==files.size)fail("Abbild-Kopie inkonsistent");
        for(const [name,value] of files){
            const got=checked.get(name);
            if(!got||got.length!==value.length||got.some((v,i)=>v!==value[i]))fail("Abbild-Kopie inkonsistent");
        }
        return result;
    }
    function copyWithApp(image,name,data,replace=false){
        canonical(name);if(!name.endsWith(".ATX"))fail("ATX3-Dateiname benötigt .ATX");
        validateApp(data);const files=parse(image);
        if(files.has(name)&&replace!==true)fail("Datei bereits vorhanden; anderen Namen wählen");
        files.set(name,data.slice());
        return checkedBuild(files);
    }
    function singleApp(image,name,data){
        canonical(name);if(!name.endsWith(".ATX"))fail("ATX3-Dateiname benötigt .ATX");
        validateApp(data);const font=parse(image).get("ATLAS.FNT");
        if(!font||!font.length)fail("ATLAS.FNT fehlt im Originalabbild");
        return checkedBuild(new Map([[name,data.slice()],["ATLAS.FNT",font]]));
    }
    // END ATX3 app-copy extension.
    const api=Object.freeze({parse,copyWithText,singleText,copyWithApp,singleApp,validateApp});
    if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasFSCopy=api;
})(globalThis);
