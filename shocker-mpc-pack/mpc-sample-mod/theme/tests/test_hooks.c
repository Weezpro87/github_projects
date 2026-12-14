#define _GNU_SOURCE
/* Host tests for the SHOCKER GOLD DRM hooks, with a fake libdrm and fake
 * dumb buffers in plain memory. Checks what the stock app would see. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "../src/shocker_color.h"
#include "../src/shocker_theme_internal.h"

int drmModeAddFB(int, uint32_t, uint32_t, uint8_t, uint8_t, uint32_t, uint32_t, uint32_t *);
int drmModeRmFB(int, uint32_t);
int drmModePageFlip(int, uint32_t, uint32_t, uint32_t, void *);
int drmModeSetCrtc(int, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t *, int, void *);

static int g_fail, g_pass;
#define CHECK(cond, ...) do { if (cond) g_pass++; else { g_fail++; \
    printf("FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

/* ------------------------------------------------------- fake device */
#define W 320
#define H 240
#define PITCH (W * 4)
#define MAXB 32

static uint8_t *g_mem[MAXB];          /* by handle */
static uint32_t g_fb_handle[MAXB];    /* fb id -> handle */
static uint32_t g_next_fb = 40, g_next_handle = 1;
static uint32_t g_shown;              /* fb id the "kernel" shows */
static int g_flip_refuse_foreign;     /* refuse flips of fbs not made by the app */
static int g_map_fail, g_create_fail;
static uint32_t g_app_fbs[2];

static int f_add_fb(int fd, uint32_t w, uint32_t h, uint8_t d, uint8_t b, uint32_t p,
                    uint32_t handle, uint32_t *id)
{
    (void)fd; (void)w; (void)h; (void)d; (void)b; (void)p;
    *id = g_next_fb++;
    g_fb_handle[*id % MAXB] = handle;
    return 0;
}
static int f_rm_fb(int fd, uint32_t id) { (void)fd; g_fb_handle[id % MAXB] = 0; return 0; }
static int is_app(uint32_t id) { return id == g_app_fbs[0] || id == g_app_fbs[1]; }
static int f_flip(int fd, uint32_t c, uint32_t id, uint32_t fl, void *ud)
{
    (void)fd; (void)c; (void)fl; (void)ud;
    if (g_flip_refuse_foreign && !is_app(id)) return -22;
    g_shown = id;
    return 0;
}
static int f_set_crtc(int fd, uint32_t c, uint32_t id, uint32_t x, uint32_t y, uint32_t *co,
                      int n, void *m)
{
    (void)fd; (void)c; (void)x; (void)y; (void)co; (void)n; (void)m;
    g_shown = id;
    return 0;
}
static uint8_t *f_map(int fd, uint32_t handle, size_t size, int wr)
{
    (void)fd; (void)size; (void)wr;
    if (g_map_fail) return NULL;
    return g_mem[handle];
}
static int f_create(int fd, uint32_t w, uint32_t h, uint32_t *handle, uint32_t *pitch, size_t *size)
{
    (void)fd;
    if (g_create_fail) return -1;
    *handle = g_next_handle++;
    *pitch = w * 4 + 64;  /* deliberately different pitch from the app's */
    *size = (size_t)*pitch * h;
    g_mem[*handle] = calloc(1, *size);
    return 0;
}
static void f_destroy(int fd, uint32_t h) { (void)fd; (void)h; }
static void f_unmap(void *p, size_t s) { (void)p; (void)s; }

static const shocker_real_fns REAL = { f_add_fb, NULL, f_rm_fb, f_flip, f_set_crtc };
static const shocker_backend BE = { f_map, f_create, f_destroy, f_unmap };

static uint32_t px_of(uint32_t fb, int x, int y)
{
    uint32_t h = g_fb_handle[fb % MAXB];
    uint32_t pitch = is_app(fb) ? PITCH : W * 4 + 64;
    uint32_t v;
    memcpy(&v, g_mem[h] + y * pitch + x * 4, 4);
    return v;
}

static void setup(const char *mode)
{
    for (int i = 0; i < MAXB; i++) { free(g_mem[i]); g_mem[i] = NULL; g_fb_handle[i] = 0; }
    g_next_fb = 40; g_next_handle = 1; g_shown = 0;
    g_flip_refuse_foreign = g_map_fail = g_create_fail = 0;
    if (mode) setenv("SHOCKER_THEME_MODE", mode, 1); else unsetenv("SHOCKER_THEME_MODE");
    shocker_test_reset(&REAL, &BE);
    /* The "app" makes two 320x240 XRGB buffers, as the stock app does. */
    for (int i = 0; i < 2; i++) {
        uint32_t h = g_next_handle++;
        g_mem[h] = calloc(1, PITCH * H);
        uint32_t *p = (uint32_t *)g_mem[h];
        for (int k = 0; k < W * H; k++) p[k] = 0x00FFFFFF;   /* white */
        p[0] = 0x00000000;                                   /* one black px */
        p[1] = 0x00E02020;                                   /* one record-red px */
        drmModeAddFB(3, W, H, 24, 32, PITCH, h, &g_app_fbs[i]);
    }
}

int main(void)
{
    char logpath[] = "/tmp/shocker-theme-test-XXXXXX";
    int lfd = mkstemp(logpath);
    if (lfd >= 0) close(lfd);
    setenv("SHOCKER_THEME_LOG", logpath, 1);
    setenv("SHOCKER_THEME_IGNORE_DISABLED", "1", 1);

    shocker_palette pal;
    shocker_palette_init(&pal, 1);

    /* 1. mode=on: the kernel shows a gold copy, the app's buffer is untouched. */
    setup("on");
    CHECK(drmModeSetCrtc(3, 1, g_app_fbs[0], 0, 0, NULL, 0, NULL) == 0, "setcrtc ok");
    CHECK(!is_app(g_shown), "setcrtc shows a shadow (shown %u)", g_shown);
    CHECK(px_of(g_shown, 5, 5) == 0xFFF0CD, "white became pale gold: %06x", px_of(g_shown, 5, 5));
    CHECK(px_of(g_shown, 0, 0) == 0x000000, "black stayed black");
    CHECK(px_of(g_shown, 1, 0) == 0xE02020, "record red kept");
    CHECK(px_of(g_app_fbs[0], 5, 5) == 0x00FFFFFF, "app buffer not modified");
    uint32_t prev = g_shown;
    for (int i = 0; i < 10; i++) {
        uint32_t want = g_app_fbs[i & 1];
        ((uint32_t *)g_mem[g_fb_handle[want % MAXB]])[2] = 0x00808080 + i; /* app redraws */
        CHECK(drmModePageFlip(3, 1, want, 1, NULL) == 0, "flip %d ok", i);
        CHECK(!is_app(g_shown), "flip %d shows a shadow", i);
        CHECK(g_shown != prev, "flip %d did not reuse the on-screen buffer", i);
        CHECK(px_of(g_shown, 2, 0) == shocker_map_pixel(&pal, 0x808080 + i), "flip %d content fresh", i);
        prev = g_shown;
    }
    CHECK(!shocker_test_failed(), "no failure latched in normal run");

    /* 2. mode=measure: work is done but the stock frame is shown. */
    setup("measure");
    drmModePageFlip(3, 1, g_app_fbs[1], 1, NULL);
    CHECK(g_shown == g_app_fbs[1], "measure shows stock");

    /* 3. mode unset/off: pure pass-through, no buffers created. */
    setup(NULL);
    uint32_t h_before = g_next_handle;
    drmModePageFlip(3, 1, g_app_fbs[0], 1, NULL);
    CHECK(g_shown == g_app_fbs[0], "off shows stock");
    CHECK(g_next_handle == h_before, "off creates nothing");

    /* 4. Unsupported format (16-bit) stays stock. */
    setup("on");
    uint32_t odd;
    uint32_t hh = g_next_handle++;
    g_mem[hh] = calloc(1, W * 2 * H);
    drmModeAddFB(3, W, H, 16, 16, W * 2, hh, &odd);
    drmModePageFlip(3, 1, odd, 1, NULL);
    CHECK(g_shown == odd, "16-bit buffer left stock");

    /* 5. Kernel refuses our buffer: stock frame shown, theme latches off. */
    setup("on");
    g_flip_refuse_foreign = 1;
    CHECK(drmModePageFlip(3, 1, g_app_fbs[0], 1, NULL) == 0, "refused flip still succeeds for app");
    CHECK(g_shown == g_app_fbs[0], "fell back to stock frame");
    CHECK(shocker_test_failed(), "failure latched");
    g_flip_refuse_foreign = 0;
    drmModePageFlip(3, 1, g_app_fbs[1], 1, NULL);
    CHECK(g_shown == g_app_fbs[1], "stays stock after failure");

    /* 6. Can't map the app buffer: fail closed. */
    setup("on");
    g_map_fail = 1;
    drmModePageFlip(3, 1, g_app_fbs[0], 1, NULL);
    CHECK(g_shown == g_app_fbs[0] && shocker_test_failed(), "map failure -> stock");

    /* 7. Can't create shadow buffers: fail closed. */
    setup("on");
    g_create_fail = 1;
    drmModePageFlip(3, 1, g_app_fbs[0], 1, NULL);
    CHECK(g_shown == g_app_fbs[0] && shocker_test_failed(), "create failure -> stock");

    /* 8. A removed buffer is forgotten. */
    setup("on");
    drmModeRmFB(3, g_app_fbs[0]);
    drmModePageFlip(3, 1, g_app_fbs[0], 1, NULL);
    CHECK(g_shown == g_app_fbs[0], "removed fb is not themed");

    printf("--- theme.log from the run ---\n");
    FILE *f = fopen(logpath, "r");
    if (f) { char line[256]; int n = 0; while (fgets(line, sizeof line, f) && n++ < 12) fputs(line, stdout); fclose(f); }
    unlink(logpath);

    printf("test_hooks: %d passed, %d failed\n", g_pass, g_fail);
    return g_fail ? 1 : 0;
}
