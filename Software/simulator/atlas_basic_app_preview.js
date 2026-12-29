/* Compile happens in a separate PC/browser tool. Preview runs the real
 * ATX3 guest on a second functional Atlas CPU and read-only image.
 * No host simulation of widgets, no primary guest mutation. */
(function(root){
"use strict";
async function open({Cpu,rom,image,mode,renderOk,paint=()=>{},cancel=()=>false,progress=()=>{},yieldNow=()=>new Promise(r=>setTimeout(r,0))}){
    if(typeof Cpu!=="function"||!Array.isArray(rom)||rom.length!==32768||
       !(image instanceof Uint8Array)||![1,2].includes(mode)||!Number.isInteger(renderOk)||renderOk<0||renderOk>=24576)throw Error("Ungültiges APP-Testprofil");
    const guest=new Cpu(true);guest.load(rom);guest.setDisk(image);
    let steps=0,yielded=0,closed=false,renderEpoch=0;
    const check=()=>{if(cancel())throw Error("APP-Vorschau abgebrochen");};
    const idle=()=>guest.textValid&&guest.mem[155]===1&&!guest.mem[146]&&!guest.textPending&&!guest.mem[13619];
    const settled=()=>guest.mem[155]===14&&!guest.mem[146]&&!guest.textPending&&!guest.mem[13619]&&!guest.blitBusy&&!guest.modeDelay&&!guest.vgaDelay;
    function invariant(){
        if(guest.unmodeledReads||guest.unmodeledWrites||guest.textReject||
           guest.disk.length!==image.length||guest.disk.some((v,i)=>v!==image[i]))
            throw Error("APP-Vorschau: Gast-/Abbild-Invariante verletzt");
    }
    function step(){if(++steps>1000000000)throw Error("APP-Vorschau: Sitzungslimit erreicht");if(guest.pc===renderOk)renderEpoch++;guest.step();}
    async function until(pred,budget=100000000){
        const limit=steps+budget;
        while(!pred()){
            check();const end=Math.min(limit,steps+20000);
            while(steps<end&&!pred())step();
            if(!pred()&&steps>=limit)throw Error("APP-Vorschau: Gast antwortet nicht");
            if(steps-yielded>=20000){yielded=steps;progress(steps);await yieldNow();}
        }
        check();
    }
    async function pump(n=30000){
        const limit=steps+n;
        while(steps<limit){
            check();const end=Math.min(limit,steps+20000);while(steps<end)step();
            if(steps-yielded>=20000){yielded=steps;await yieldNow();}
        }
    }
    async function rawKey(k){
        const old=guest.mem[24];guest.keyboard=k;
        await until(()=>guest.mem[156]!==old);
        guest.keyboard=0;
        await until(()=>guest.mem[23]===0&&!guest.mem[146]&&!guest.textPending);
    }
    // Native shell 68=APP ERROR, 69=APP CLOSED. Only interpret
    // the VM status when the shell actually reports APP ERROR.
    function appFault(){
        const response=guest.mem[188],code=guest.mem[2804];
        const names={3:"APP_STACK",4:"APP_PC",5:"APP_BUDGET",6:"APP_MEMORY",7:"APP_UI",8:"APP_MODE",9:"APP_EVENT"};
        const hints={3:"Ungültiger Stackzustand",4:"Ungültiger Programmsprung",5:"Instruktionslimit erreicht",6:"Speicher- oder Wertegrenze verletzt",7:"Ungültiges Bedienelement",8:"Nicht unterstützter Bildschirmmodus",9:"Ungültiges Ereignis"};
        const detail=response===68&&names[code]?names[code]+" ("+code+"): "+hints[code]:"Shell-Status "+response;
        return Error("Nativer APP-Fehler "+detail+" · Editor unverändert");
    }
    async function command(t,want,app=false){
        const prior=guest.mem[187];
        for(const k of [...Array.from(t,c=>c.charCodeAt(0)),128])await rawKey(k);
        const done=()=>idle()&&guest.mem[187]===prior+1;
        if(app){
            await until(()=>settled()||done());
            if(!settled())throw appFault();
        }else{
            await until(done);
            if(guest.mem[188]!==want)throw Error("Nativer Testbefehl fehlgeschlagen: "+guest.mem[188]);
        }
    }
    async function refresh(){
        await until(()=>settled()||idle());
        invariant();paint(guest);
        if(idle()){closed=true;if(guest.mem[188]!==69)throw appFault();}
    }
    await yieldNow();await until(idle);
    await command("MOUNT",6);await command("FONT ATLAS.FNT",70);
    await command((mode===2?"RUNGUI ":"RUN ")+"APP.ATX",0,true);
    if(!renderEpoch||guest.mem[2805]!==mode||guest.graphics!==(mode===2))throw Error("Nativer APP-Modus inkonsistent");
    invariant();paint(guest);
    return Object.freeze({
        guest,
        get closed(){return closed;},
        get steps(){return steps;},
        async key(k){
            if(closed)return;
            if(!Number.isInteger(k)||!(k>=32&&k<=126||[128,129,130,131,132,133,134,135,139,140,141].includes(k)))
                throw Error("Ungültiger Tastencode");
            const oldEvent=guest.mem[2806],oldRender=renderEpoch;
            await rawKey(k);await pump();
            // The event state may commit before its frame renderer begins;
            // the linked common render-complete label is the actual proof.
            if(!idle()&&(guest.mem[2806]!==oldEvent||!settled()))
                await until(()=>renderEpoch>oldRender||idle());
            await refresh();
        },
        async pointer(x,y,buttons,connected=true,press=false){
            if(closed||!guest.graphics)return;
            async function sample(buttons,connected){
                const old=guest.mem[2806],oldRender=renderEpoch;
                guest.setPointer(x,y,buttons,connected);
                const meta=guest.mouse[3];
                // Do not publish the following host sample until the native
                // coherent sampler has actually observed this one. Otherwise
                // the guest may safely cancel the click as a sequence gap.
                if(connected)await until(()=>guest.mem[14067]===meta||idle());
                else await until(()=>guest.mem[14072]===0||idle());
                await pump();
                // In GUI polling the event may be recognized while the
                // shell state is still 14, just before it dispatches the
                // native widget action. Do not mistake that for completion.
                if(guest.mem[14071]!==0&&guest.mem[2806]===old&&!idle())
                    await until(()=>guest.mem[2806]!==old||idle());
                if(!idle()&&(guest.mem[2806]!==old||!settled()))
                    await until(()=>renderEpoch>oldRender||idle());
                await refresh();
            }
            if(press&&connected&&(buttons&1)&&(!guest.mem[14072]||!guest.mem[14074])&&!guest.mem[14073])
                await sample(0,true);
            if(!closed)await sample(buttons,connected);
        },
        async close(){if(!closed){await rawKey(140);await until(idle);await refresh();}}
    });
}
root.AtlasBasicAppPreview=Object.freeze({open});
})(globalThis);
