/* Host-only unit tests, intentionally include implementation, never open devices. */
#define main atlas_daemon_hardware_main
#include "../Software/tools/input_daemon.c"
#undef main
#include <assert.h>

static unsigned failures;
#define CHECK(condition) do { if (!(condition)) {     fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); failures++; } } while (0)

static void event(unsigned code, int value) {
    struct input_event e = {0};
    e.type=EV_KEY; e.code=code; e.value=value;
    handle_keyboard(&e);
}

int main(void) {
    event(KEY_CAPSLOCK,1);
    event(KEY_Q,1); CHECK(kbd_key=='Q');
    event(KEY_Q,0); CHECK(kbd_key==0);
    event(KEY_1,1); CHECK(kbd_key=='1');
    event(KEY_1,0);
    event(KEY_CAPSLOCK,1);
    event(KEY_LEFTSHIFT,1); event(KEY_RIGHTSHIFT,1); event(KEY_LEFTSHIFT,0);
    event(KEY_A,1); CHECK(kbd_key=='A');
    event(KEY_A,0); event(KEY_RIGHTSHIFT,0);
    event(KEY_A,1); event(KEY_B,1); CHECK(kbd_key=='b');
    event(KEY_A,0); CHECK(kbd_key=='b'); // unrelated release
    event(KEY_B,0); CHECK(kbd_key==0);
    event(KEY_A,1); event(KEY_B,1); event(KEY_B,0); CHECK(kbd_key=='a'); // fallback
    event(KEY_A,2); CHECK(kbd_key=='a'); // repeat
    event(KEY_LEFTCTRL,1); CHECK(kbd_key=='a'); // unmapped modifier
    event(KEY_LEFTCTRL,0); CHECK(kbd_key=='a');
    event(KEY_A,0); CHECK(kbd_key==0);
    event(KEY_LEFT,1); CHECK(kbd_key==HACK_LEFT);
    event(KEY_LEFT,0); CHECK(kbd_key==0);
    event(KEY_A,1);
    struct input_event lost={0};
    lost.type=EV_SYN; lost.code=SYN_DROPPED;
    handle_keyboard(&lost); CHECK(kbd_key==0);

    // Fake bridge: prove stage A writes exactly one register and leaves ROM
    // loader CTRL/ADDR/DATA as well as every extended register untouched.
    static volatile uint32_t fake[STAGE_A_BRIDGE_SPAN / 4];
    bridge=fake; kbd_key=0x41;
    for (size_t i=0;i<sizeof(fake)/sizeof(fake[0]);i++) fake[i]=0xdeadbeef;
    bridge_mode=BRIDGE_STAGE_A;
    flush_to_fpga();
    for (size_t i=0;i<sizeof(fake)/sizeof(fake[0]);i++)
        CHECK(fake[i] == (i==STAGE_A_KBD/4 ? 0x41 : 0xdeadbeef));
    bridge_mode=BRIDGE_EXTENDED;
    for (size_t i=0;i<sizeof(fake)/sizeof(fake[0]);i++) fake[i]=0xdeadbeef;
    flush_to_fpga();
    CHECK(fake[REG_KBD/4]==0x41);
    CHECK(fake[REG_MOUSE_X/4]==SCREEN_W/2);
    CHECK(fake[REG_MOUSE_Y/4]==SCREEN_H/2);
    CHECK(fake[REG_PAD_LEFT/4]==0x8080);
    for (size_t i=0;i<sizeof(fake)/sizeof(fake[0]);i++) {
        if (i >= REG_KBD/4 && i <= REG_PAD_TRG/4) CHECK(fake[i]!=0xdeadbeef);
        else CHECK(fake[i]==0xdeadbeef);
    }
    bridge_mode=BRIDGE_NONE;
    flush_to_fpga(); // no selected map, no writes

    /* Invalid arguments must exit before any hardware access. */
    char *no_mode[]={"input_daemon",NULL};
    char *bad_mode[]={"input_daemon","--wrong",NULL};
    char *help[]={"input_daemon","--help",NULL};
    CHECK(atlas_daemon_hardware_main(1,no_mode)==2);
    CHECK(atlas_daemon_hardware_main(2,bad_mode)==2);
    CHECK(atlas_daemon_hardware_main(2,help)==0);
    if (failures) return 1;
    printf("PASS: host keyboard/event/bridge-map/CLI fixtures (no hardware access)\n");
    return 0;
}
