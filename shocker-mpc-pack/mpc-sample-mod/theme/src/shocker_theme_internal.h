/* Internal seams of shocker_theme.c, so the host tests can stand in for
 * libdrm and the DRM ioctls. Not used by the stock app. */
#ifndef SHOCKER_THEME_INTERNAL_H
#define SHOCKER_THEME_INTERNAL_H

#include <stddef.h>
#include <stdint.h>

typedef int (*shocker_add_fb_fn)(int, uint32_t, uint32_t, uint8_t, uint8_t,
                                 uint32_t, uint32_t, uint32_t *);
typedef int (*shocker_add_fb2_fn)(int, uint32_t, uint32_t, uint32_t,
                                  const uint32_t[4], const uint32_t[4],
                                  const uint32_t[4], uint32_t *, uint32_t);
typedef int (*shocker_rm_fb_fn)(int, uint32_t);
typedef int (*shocker_page_flip_fn)(int, uint32_t, uint32_t, uint32_t, void *);
typedef int (*shocker_set_crtc_fn)(int, uint32_t, uint32_t, uint32_t, uint32_t,
                                   uint32_t *, int, void *);

typedef struct {
    shocker_add_fb_fn add_fb;
    shocker_add_fb2_fn add_fb2;
    shocker_rm_fb_fn rm_fb;
    shocker_page_flip_fn page_flip;
    shocker_set_crtc_fn set_crtc;
} shocker_real_fns;

typedef struct {
    uint8_t *(*map_dumb)(int fd, uint32_t handle, size_t size, int writable);
    int (*create_dumb)(int fd, uint32_t w, uint32_t h, uint32_t *handle,
                       uint32_t *pitch, size_t *size);
    void (*destroy_dumb)(int fd, uint32_t handle);
    void (*unmap)(void *p, size_t size);
} shocker_backend;

#ifdef SHOCKER_HOST_TEST
void shocker_test_reset(const shocker_real_fns *real, const shocker_backend *be);
int shocker_test_failed(void);
#endif

#endif
