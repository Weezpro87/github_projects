/*
 * SHOCKER GOLD -- whole-screen gold/black theme for the Akai MPC Sample.
 *
 * An LD_PRELOAD library for the stock app ("MPC Sample", ac50.service).
 *
 * How it works (the "shadow copy" method from the community mod guide,
 * docs/techniques/03-colours.md in Daniel-Hillman/mpc-sample-agent-mod-guide):
 *
 *   The stock app draws each screen into a DRM "dumb" buffer and shows it
 *   with drmModePageFlip() (or drmModeSetCrtc() the first time). This
 *   library wraps those two calls. When the app asks to show one of its
 *   buffers, we copy that frame into a buffer WE own, recolour the copy
 *   gold/black, and show our copy instead. The app's own buffer is never
 *   written, so its partial redraws stay correct.
 *
 * Safety rules this file keeps:
 *   - Fail closed. Anything unexpected (not 32-bit XRGB, a buffer we can't
 *     map, a failed ioctl, a failed flip) turns the theme off for the rest
 *     of the run and every call goes straight to libdrm unchanged.
 *   - Never touches audio, files on the card, or system storage. The only
 *     file it writes is a small log in /run (RAM).
 *   - A file named /run/shocker-theme/disabled turns it off before it
 *     starts (autorun.sh creates it when it rolls back).
 *
 * Modes (environment SHOCKER_THEME_MODE, set by autorun.sh):
 *   on       recolour and show the gold frame
 *   measure  do the copy + recolour, but keep showing the stock frame;
 *            logs timing only (the guide's "passive shadow copy" step)
 *   off      (or unset) pure pass-through
 *
 * STATUS: host-tested (tests/), cross-compiled for AArch64. NOT yet run on
 * the emulator or a physical MPC Sample. See ../README.md.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#include <drm/drm.h>
#include <drm/drm_mode.h>

#include "shocker_color.h"
#include "shocker_theme_internal.h"

#ifndef SHOCKER_HOST_TEST
/* Bind to the oldest AArch64 glibc symbol versions, so this library loads
 * on the device's (older) glibc even when built on a newer system. */
__asm__(".symver dlsym,dlsym@GLIBC_2.17");
__asm__(".symver pthread_once,pthread_once@GLIBC_2.17");
#endif

#define FMT_XRGB8888 0x34325258u /* 'XR24' */
#define FMT_ARGB8888 0x34325241u /* 'AR24' */

#define MAX_APP_FB 16
#define N_SHADOW 3

typedef struct {
    uint32_t fb_id, handle, width, height, pitch;
    int fd;
    uint8_t *map;
    size_t map_size;
    int used;
} app_fb;

typedef struct {
    uint32_t fb_id, handle, pitch;
    uint8_t *map;
    size_t size;
} shadow_fb;

static pthread_mutex_t g_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_once_t g_once = PTHREAD_ONCE_INIT;

static int g_mode;            /* 0 off, 1 measure, 2 on */
static int g_failed;          /* latched: fail closed */
static shocker_palette g_pal;
static app_fb g_fbs[MAX_APP_FB];
static shadow_fb g_shadow[N_SHADOW];
static int g_shadow_fd = -1;
static uint32_t g_shadow_w, g_shadow_h;
static int g_next_shadow;
static uint32_t g_on_screen;  /* fb id last handed to the kernel */
static unsigned long g_frames;
static double g_ms_total, g_ms_max;

static shocker_real_fns g_real;
static const shocker_backend *g_be;

/* ---------------------------------------------------------------- log */

static const char *log_path(void)
{
    const char *p = getenv("SHOCKER_THEME_LOG");
    return p && *p ? p : "/run/shocker-theme/theme.log";
}

static void tlog(const char *fmt, ...)
{
    FILE *f = fopen(log_path(), "a");
    if (!f)
        return;
    va_list ap;
    va_start(ap, fmt);
    fprintf(f, "[shocker-theme %ld] ", (long)time(NULL));
    vfprintf(f, fmt, ap);
    fputc('\n', f);
    va_end(ap);
    fclose(f);
}

static void fail_closed(const char *why)
{
    if (!g_failed)
        tlog("turning theme OFF (pass-through) for this run: %s", why);
    g_failed = 1;
}

/* ------------------------------------------------- real device backend */

#ifndef SHOCKER_HOST_TEST
static int xioctl(int fd, unsigned long req, void *arg)
{
    int r;
    do {
        r = ioctl(fd, req, arg);
    } while (r == -1 && (errno == EINTR || errno == EAGAIN));
    return r;
}

static uint8_t *real_map_dumb(int fd, uint32_t handle, size_t size, int writable)
{
    struct drm_mode_map_dumb m;
    memset(&m, 0, sizeof m);
    m.handle = handle;
    if (xioctl(fd, DRM_IOCTL_MODE_MAP_DUMB, &m))
        return NULL;
    void *p = mmap(NULL, size, writable ? PROT_READ | PROT_WRITE : PROT_READ,
                   MAP_SHARED, fd, (off_t)m.offset);
    return p == MAP_FAILED ? NULL : (uint8_t *)p;
}

static int real_create_dumb(int fd, uint32_t w, uint32_t h,
                            uint32_t *handle, uint32_t *pitch, size_t *size)
{
    struct drm_mode_create_dumb c;
    memset(&c, 0, sizeof c);
    c.width = w;
    c.height = h;
    c.bpp = 32;
    if (xioctl(fd, DRM_IOCTL_MODE_CREATE_DUMB, &c))
        return -1;
    *handle = c.handle;
    *pitch = c.pitch;
    *size = (size_t)c.size;
    return 0;
}

static void real_destroy_dumb(int fd, uint32_t handle)
{
    struct drm_mode_destroy_dumb d;
    memset(&d, 0, sizeof d);
    d.handle = handle;
    xioctl(fd, DRM_IOCTL_MODE_DESTROY_DUMB, &d);
}

static void real_unmap(void *p, size_t size) { munmap(p, size); }

static const shocker_backend k_device_backend = {
    real_map_dumb, real_create_dumb, real_destroy_dumb, real_unmap,
};
#endif

/* ----------------------------------------------------------------- init */

static void read_mode(void)
{
    const char *m = getenv("SHOCKER_THEME_MODE");
    g_mode = 0;
    if (m && !strcmp(m, "on"))
        g_mode = 2;
    else if (m && !strcmp(m, "measure"))
        g_mode = 1;
    if (access("/run/shocker-theme/disabled", F_OK) == 0 && !getenv("SHOCKER_THEME_IGNORE_DISABLED"))
        g_mode = 0;
    const char *kr = getenv("SHOCKER_THEME_KEEP_RED");
    shocker_palette_init(&g_pal, !(kr && !strcmp(kr, "0")));
}

static void init_once(void)
{
    read_mode();
#ifndef SHOCKER_HOST_TEST
    g_be = &k_device_backend;
    g_real.add_fb = (shocker_add_fb_fn)dlsym(RTLD_NEXT, "drmModeAddFB");
    g_real.add_fb2 = (shocker_add_fb2_fn)dlsym(RTLD_NEXT, "drmModeAddFB2");
    g_real.rm_fb = (shocker_rm_fb_fn)dlsym(RTLD_NEXT, "drmModeRmFB");
    g_real.page_flip = (shocker_page_flip_fn)dlsym(RTLD_NEXT, "drmModePageFlip");
    g_real.set_crtc = (shocker_set_crtc_fn)dlsym(RTLD_NEXT, "drmModeSetCrtc");
#endif
    if (!g_real.add_fb || !g_real.rm_fb || !g_real.page_flip || !g_real.set_crtc) {
        g_mode = 0;
        g_failed = 1;
        tlog("libdrm functions not found: theme stays off");
        return;
    }
    tlog("loaded, mode=%s keep_red=%d",
         g_mode == 2 ? "on" : g_mode == 1 ? "measure" : "off", g_pal.keep_alert_red);
}

static void ensure_init(void) { pthread_once(&g_once, init_once); }

#ifndef SHOCKER_HOST_TEST
/* Log once at load time, so autorun.sh can tell the library got in. */
__attribute__((constructor)) static void on_load(void) { ensure_init(); }
#endif

static int active(void) { return g_mode > 0 && !g_failed; }

/* --------------------------------------------------------- bookkeeping */

static app_fb *find_fb(int fd, uint32_t id)
{
    for (int i = 0; i < MAX_APP_FB; i++)
        if (g_fbs[i].used && g_fbs[i].fb_id == id && g_fbs[i].fd == fd)
            return &g_fbs[i];
    return NULL;
}

static int is_shadow(uint32_t id)
{
    for (int i = 0; i < N_SHADOW; i++)
        if (g_shadow[i].fb_id && g_shadow[i].fb_id == id)
            return 1;
    return 0;
}

static void remember_fb(int fd, uint32_t id, uint32_t w, uint32_t h,
                        uint32_t pitch, uint32_t handle)
{
    for (int i = 0; i < MAX_APP_FB; i++) {
        if (!g_fbs[i].used) {
            app_fb *f = &g_fbs[i];
            memset(f, 0, sizeof *f);
            f->used = 1;
            f->fd = fd;
            f->fb_id = id;
            f->width = w;
            f->height = h;
            f->pitch = pitch;
            f->handle = handle;
            return;
        }
    }
    tlog("more than %d framebuffers: new ones are left stock", MAX_APP_FB);
}

static int make_shadows(int fd, uint32_t w, uint32_t h)
{
    if (g_shadow[0].fb_id && g_shadow_fd == fd && g_shadow_w == w && g_shadow_h == h)
        return 0;
    if (g_shadow[0].fb_id)
        return -1; /* geometry changed mid-run: not expected, stay safe */
    for (int i = 0; i < N_SHADOW; i++) {
        shadow_fb *s = &g_shadow[i];
        if (g_be->create_dumb(fd, w, h, &s->handle, &s->pitch, &s->size))
            return -1;
        if (g_real.add_fb(fd, w, h, 24, 32, s->pitch, s->handle, &s->fb_id)) {
            s->fb_id = 0;
            return -1;
        }
        s->map = g_be->map_dumb(fd, s->handle, s->size, 1);
        if (!s->map)
            return -1;
        memset(s->map, 0, s->size);
    }
    g_shadow_fd = fd;
    g_shadow_w = w;
    g_shadow_h = h;
    tlog("made %d shadow buffers %ux%u", N_SHADOW, w, h);
    return 0;
}

static double now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

/* Decide which framebuffer the kernel should show for the app's fb_id.
 * Returns fb_id itself (stock) or one of our gold shadow buffers. */
static uint32_t themed_fb(int fd, uint32_t fb_id)
{
    if (!active())
        return fb_id;
    app_fb *f = find_fb(fd, fb_id);
    if (!f)
        return fb_id; /* not a buffer we understood at AddFB time */
    if (!f->map) {
        f->map_size = (size_t)f->pitch * f->height;
        f->map = g_be->map_dumb(fd, f->handle, f->map_size, 0);
        if (!f->map) {
            fail_closed("could not map the app's frame buffer");
            return fb_id;
        }
    }
    if (make_shadows(fd, f->width, f->height)) {
        fail_closed("could not create shadow buffers");
        return fb_id;
    }
    /* Pick a shadow that is not the one on screen right now. */
    int idx = g_next_shadow;
    for (int tries = 0; tries < N_SHADOW && g_shadow[idx].fb_id == g_on_screen; tries++)
        idx = (idx + 1) % N_SHADOW;
    g_next_shadow = (idx + 1) % N_SHADOW;
    shadow_fb *s = &g_shadow[idx];

    double t0 = now_ms();
    shocker_map_frame(&g_pal, f->map, f->pitch, s->map, s->pitch, f->width, f->height);
    double dt = now_ms() - t0;

    g_frames++;
    g_ms_total += dt;
    if (dt > g_ms_max)
        g_ms_max = dt;
    if (g_frames == 1 || g_frames % 600 == 0)
        tlog("frames=%lu avg=%.3fms max=%.3fms mode=%s", g_frames,
             g_ms_total / g_frames, g_ms_max, g_mode == 2 ? "on" : "measure");

    return g_mode == 2 ? s->fb_id : fb_id;
}

/* -------------------------------------------------------------- hooks */

int drmModeAddFB(int fd, uint32_t width, uint32_t height, uint8_t depth,
                 uint8_t bpp, uint32_t pitch, uint32_t bo_handle, uint32_t *buf_id)
{
    ensure_init();
    if (!g_real.add_fb)
        return -ENOSYS;
    int r = g_real.add_fb(fd, width, height, depth, bpp, pitch, bo_handle, buf_id);
    if (r == 0 && buf_id && active()) {
        pthread_mutex_lock(&g_lock);
        if (bpp == 32 && depth == 24 && pitch >= width * 4 && width && height)
            remember_fb(fd, *buf_id, width, height, pitch, bo_handle);
        else
            tlog("buffer %u is %ux%u depth %u bpp %u: left stock", *buf_id, width,
                 height, depth, bpp);
        pthread_mutex_unlock(&g_lock);
    }
    return r;
}

int drmModeAddFB2(int fd, uint32_t width, uint32_t height, uint32_t pixel_format,
                  const uint32_t bo_handles[4], const uint32_t pitches[4],
                  const uint32_t offsets[4], uint32_t *buf_id, uint32_t flags)
{
    ensure_init();
    if (!g_real.add_fb2)
        return -ENOSYS;
    int r = g_real.add_fb2(fd, width, height, pixel_format, bo_handles, pitches,
                           offsets, buf_id, flags);
    if (r == 0 && buf_id && active()) {
        pthread_mutex_lock(&g_lock);
        if ((pixel_format == FMT_XRGB8888 || pixel_format == FMT_ARGB8888) &&
            offsets[0] == 0 && pitches[0] >= width * 4 && width && height)
            remember_fb(fd, *buf_id, width, height, pitches[0], bo_handles[0]);
        else
            tlog("buffer %u format %08x: left stock", *buf_id, pixel_format);
        pthread_mutex_unlock(&g_lock);
    }
    return r;
}

int drmModeRmFB(int fd, uint32_t buffer_id)
{
    ensure_init();
    if (!g_real.rm_fb)
        return -ENOSYS;
    pthread_mutex_lock(&g_lock);
    app_fb *f = find_fb(fd, buffer_id);
    if (f) {
        if (f->map)
            g_be->unmap(f->map, f->map_size);
        f->used = 0;
    }
    pthread_mutex_unlock(&g_lock);
    return g_real.rm_fb(fd, buffer_id);
}

int drmModePageFlip(int fd, uint32_t crtc_id, uint32_t fb_id, uint32_t flags,
                    void *user_data)
{
    ensure_init();
    if (!g_real.page_flip)
        return -ENOSYS;
    pthread_mutex_lock(&g_lock);
    uint32_t out = themed_fb(fd, fb_id);
    pthread_mutex_unlock(&g_lock);

    int r = g_real.page_flip(fd, crtc_id, out, flags, user_data);
    if (r && out != fb_id) {
        /* Our buffer was refused: show the stock frame and stop theming. */
        pthread_mutex_lock(&g_lock);
        fail_closed("page flip with the gold buffer was refused");
        pthread_mutex_unlock(&g_lock);
        out = fb_id;
        r = g_real.page_flip(fd, crtc_id, fb_id, flags, user_data);
    }
    if (r == 0)
        g_on_screen = out;
    return r;
}

int drmModeSetCrtc(int fd, uint32_t crtc_id, uint32_t buffer_id, uint32_t x,
                   uint32_t y, uint32_t *connectors, int count, void *mode)
{
    ensure_init();
    if (!g_real.set_crtc)
        return -ENOSYS;
    pthread_mutex_lock(&g_lock);
    uint32_t out = (buffer_id && !is_shadow(buffer_id)) ? themed_fb(fd, buffer_id) : buffer_id;
    pthread_mutex_unlock(&g_lock);

    int r = g_real.set_crtc(fd, crtc_id, out, x, y, connectors, count, mode);
    if (r && out != buffer_id) {
        pthread_mutex_lock(&g_lock);
        fail_closed("set crtc with the gold buffer was refused");
        pthread_mutex_unlock(&g_lock);
        out = buffer_id;
        r = g_real.set_crtc(fd, crtc_id, buffer_id, x, y, connectors, count, mode);
    }
    if (r == 0)
        g_on_screen = out;
    return r;
}

/* ------------------------------------------------------- test support */

#ifdef SHOCKER_HOST_TEST
void shocker_test_reset(const shocker_real_fns *real, const shocker_backend *be)
{
    memset(g_fbs, 0, sizeof g_fbs);
    memset(g_shadow, 0, sizeof g_shadow);
    g_shadow_fd = -1;
    g_shadow_w = g_shadow_h = 0;
    g_next_shadow = 0;
    g_on_screen = 0;
    g_frames = 0;
    g_ms_total = g_ms_max = 0;
    g_failed = 0;
    g_real = *real;
    g_be = be;
    read_mode();
    pthread_once_t fresh = PTHREAD_ONCE_INIT;
    g_once = fresh;
    pthread_once(&g_once, init_once);
}

int shocker_test_failed(void) { return g_failed; }
#endif
