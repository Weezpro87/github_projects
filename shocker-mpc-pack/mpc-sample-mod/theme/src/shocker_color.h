/*
 * SHOCKER GOLD theme -- colour math.
 *
 * Pure functions, no I/O: this is the part that is fully tested on a
 * computer (see ../tests/). The device-side hook (shocker_theme.c) only
 * moves pixels through these functions.
 */
#ifndef SHOCKER_COLOR_H
#define SHOCKER_COLOR_H

#include <stdint.h>

/* Shocker's brand gold, the same value the plugin skins use (ffc9a25a). */
#define SHOCKER_GOLD_R 0xC9
#define SHOCKER_GOLD_G 0xA2
#define SHOCKER_GOLD_B 0x5A

typedef struct {
    uint32_t lut[256];      /* luminance -> themed XRGB8888 pixel */
    int keep_alert_red;     /* 1: strongly red pixels (record/clip) pass through */
} shocker_palette;

/* Build the gold/black ramp: black stays black, mid-grey becomes Shocker
 * gold, white becomes a pale warm gold. Brightness order is kept, so text
 * stays readable wherever it was readable before. */
void shocker_palette_init(shocker_palette *p, int keep_alert_red);

/* Luminance (0..255) of an XRGB8888 pixel, Rec. 709 weights. */
uint8_t shocker_luma(uint32_t px);

/* 1 if the pixel reads as an "alert red" (record light, clip, warning). */
int shocker_is_alert_red(uint32_t px);

/* Theme one pixel. */
uint32_t shocker_map_pixel(const shocker_palette *p, uint32_t px);

/* Theme a whole frame from src into dst (both XRGB8888). Pitches are in
 * bytes, as DRM reports them. src and dst must not overlap. */
void shocker_map_frame(const shocker_palette *p,
                       const uint8_t *src, uint32_t src_pitch,
                       uint8_t *dst, uint32_t dst_pitch,
                       uint32_t width, uint32_t height);

#endif
