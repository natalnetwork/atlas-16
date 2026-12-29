/* A bounded second functional Atlas guest, not a host BASIC evaluator.
 * The editor snapshot is the only file on a fresh immutable AtlasFS image.
 * A native MOUNT and BASIC command are driven through the guest keyboard.
 * Actual characters at the common native console entry are captured before
 * the cursor/scrolling hardware consumes them. No primary guest mutation. */
(function(root){
"use strict";
async function run({Cpu,rom,source,basicEntry,postChar,cancel=()=>false,yieldNow=()=>new Promise(r=>setTimeout(r,0)),progress=()=>{},input=async()=>{throw Error("Interaktive Eingabe benötigt einen Anbieter")}}){
    if(typeof Cpu!=="function"||!Array.isArray(rom)||rom.length!==32768||
       !Array.isArray(basicEntry)||basicEntry.length!==2||basicEntry[0]!==1||
       !Number.isInteger(basicEntry[1])||basicEntry[1]<24576||basicEntry[1]>=32768||
       !Number.isInteger(postChar)||postChar<0||postChar>=24576)
        throw Error("Ungültiges BASIC-Testprofil");
    const image=root.AtlasFSCopy.singleText("RUN.BAS",source);
    const files=root.AtlasFSCopy.parse(image);
    if(files.size!==1||!files.has("RUN.BAS"))throw Error("Ungültiges Test-Abbild");
    const guest=new Cpu(true);guest.load(rom);guest.setDisk(image);
    let steps=0,capture=false,transcript="";
    let yielded=0;
    function idle(){return guest.textValid&&guest.mem[155]===1&&!guest.mem[146]&&!guest.textPending&&!guest.mem[13619]}
    function inputReady(){return guest.mem[155]===19&&guest.mem[5866]===6&&!guest.mem[146]&&!guest.textPending&&!guest.mem[13619]}
    function step(){
        if(++steps>200000000)throw Error("BASIC-Test: Emulator-Instruktionsbudget erreicht");
        if(guest.instructionPage===basicEntry[0]&&guest.pc===basicEntry[1])capture=true;
        if(capture&&guest.pc===postChar){
            const c=guest.d;
            if(c===8){if(transcript.length&&!transcript.endsWith("\n"))transcript=transcript.slice(0,-1);}
            else {if(!(c===10||c>=32&&c<=126))throw Error("Ungültiges Zeichen im nativen Test-Transcript");transcript+=String.fromCharCode(c);}
            if(transcript.length>9000)throw Error("BASIC-Test: Ausgabelimit erreicht");
        }
        guest.step();
    }
    function checkCancel(){if(cancel())throw Error("Abgebrochen");}
    async function until(pred){
        while(!pred()){
            checkCancel();
            const end=Math.min(steps+20000,200000001);
            while(steps<end&&!pred())step();
            if(steps-yielded>=20000){yielded=steps;progress(steps);await yieldNow();}
        }
        checkCancel();
    }
    async function key(k){
        const old=guest.mem[24];guest.keyboard=k;
        await until(()=>guest.mem[156]!==old);
        guest.keyboard=0;
        await until(()=>guest.mem[23]===0&&!guest.mem[146]&&!guest.textPending);
    }
    async function command(t,want,interactive=false){
        const prior=guest.mem[187];
        for(const k of [...Array.from(t,c=>c.charCodeAt(0)),128])await key(k);
        const done=()=>idle()&&guest.mem[187]===prior+1;
        while(!done()){
            await until(()=>done()||inputReady());
            if(done())break;
            if(!interactive||guest.mem[5847]!==1||guest.mem[5848]>25||guest.mem[9990]!==12||guest.mem[9664]!==4)
                throw Error("Ungültiger nativer INPUT-Zustand");
            // Await genuine user input; do not burn guest instruction budget.
            const reply=await input(Object.freeze({target:String.fromCharCode(65+guest.mem[5848]),transcript,steps}));
            checkCancel();
            if(reply===null){await key(140);continue;}
            if(typeof reply!=="string"||reply.length>64||!/^[ -~]*$/.test(reply))throw Error("Eingabe muss aus maximal 64 druckbaren ASCII-Zeichen bestehen");
            for(const k of [...Array.from(reply,c=>c.charCodeAt(0)),128])await key(k);
        }
        if(!want.includes(guest.mem[188]))throw Error("Nativer BASIC-Testbefehl fehlgeschlagen: "+guest.mem[188]);
    }
    await yieldNow();checkCancel();
    await until(idle);
    await command("MOUNT",[6]);
    await command("BASIC RUN.BAS",[73,74],true);
    if(!capture||guest.unmodeledReads||guest.unmodeledWrites||guest.textReject||
       guest.disk.length!==image.length||guest.disk.some((v,i)=>v!==image[i]))
        throw Error("BASIC-Test: nativer Gast/Abbild-Invariante verletzt");
    const result=Array.from(guest.mem.slice(9990,9994));
    if((guest.mem[188]===73)!==(result[0]===1))throw Error("BASIC-Test: Ergebnis-Status inkonsistent");
    return Object.freeze({transcript,result:Object.freeze(result),steps});
}
root.AtlasBasicEditorTest=Object.freeze({run});
})(globalThis);
