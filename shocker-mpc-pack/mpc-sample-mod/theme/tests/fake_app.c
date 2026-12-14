/* A stand-in "stock app" for the preload smoke test. It calls libdrm the
 * way the MPC Sample app does, on a file descriptor that is not a real DRM
 * device, so the theme library must fall back to stock (fail closed). */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>

int drmModeAddFB(int, uint32_t, uint32_t, uint8_t, uint8_t, uint32_t, uint32_t, uint32_t *);
int drmModePageFlip(int, uint32_t, uint32_t, uint32_t, void *);
int drmModeSetCrtc(int, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t *, int, void *);

int main(void)
{
    int fd = open("/dev/null", O_RDWR);
    uint32_t a, b;
    drmModeAddFB(fd, 320, 240, 24, 32, 1280, 1, &a);
    drmModeAddFB(fd, 320, 240, 24, 32, 1280, 2, &b);
    drmModeSetCrtc(fd, 1, a, 0, 0, 0, 0, 0);
    drmModePageFlip(fd, 1, b, 1, 0);
    drmModePageFlip(fd, 1, a, 1, 0);
    printf("app made fbs %u and %u\n", a, b);
    return 0;
}
