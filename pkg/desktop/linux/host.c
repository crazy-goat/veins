// Linux form of the calls that front.blood and icon.blood make to AppKit.
// There is no AppKit: each call answers 0, and the Blood code then does nothing.
// The desktop draws the title bar, places the window and has its own icon rules.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

uint64_t objc_getClass(const char *name) { (void)name; return 0; }
uint64_t sel_registerName(const char *name) { (void)name; return 0; }
uint64_t objc_msgSend(void) { return 0; }

// GNOME on Wayland gives no title bar to a window that does not draw one itself.
// Through XWayland it does, so the window goes that way there.
__attribute__((constructor)) static void veins_title_bar(void) {
    const char *desktop = getenv("XDG_CURRENT_DESKTOP");
    const char *x = getenv("DISPLAY");
    if (desktop && strstr(desktop, "GNOME") && x && x[0]) unsetenv("WAYLAND_DISPLAY");
}
