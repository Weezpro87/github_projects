/* A stand-in libdrm.so.2 for the preload smoke test: records which
 * framebuffer each call asked the "kernel" to show. */
#include <stdint.h>
#include <stdio.h>

static uint32_t next_id = 100;

int drmModeAddFB(int fd, uint32_t w, uint32_t h, uint8_t d, uint8_t b, uint32_t p,
                 uint32_t bo, uint32_t *id)
{
    (void)fd; (void)w; (void)h; (void)d; (void)b; (void)p; (void)bo;
    *id = next_id++;
    return 0;
}

int drmModeRmFB(int fd, uint32_t id) { (void)fd; (void)id; return 0; }

int drmModePageFlip(int fd, uint32_t c, uint32_t id, uint32_t f, void *u)
{
    (void)fd; (void)c; (void)f; (void)u;
    printf("kernel shows fb %u\n", id);
    return 0;
}

int drmModeSetCrtc(int fd, uint32_t c, uint32_t id, uint32_t x, uint32_t y,
                   uint32_t *k, int n, void *m)
{
    (void)fd; (void)c; (void)x; (void)y; (void)k; (void)n; (void)m;
    printf("kernel shows fb %u\n", id);
    return 0;
}
