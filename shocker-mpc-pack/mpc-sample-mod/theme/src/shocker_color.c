/*
 * SHOCKER GOLD theme -- colour math. See shocker_color.h.
 */
#include "shocker_color.h"

#include <string.h>

/* Ramp control points: (luma, R, G, B). Linear between points. */
static const int RAMP[][4] = {
    {   0, 0x00, 0x00, 0x00 },   /* black stays black            */
    {  40, 0x1C, 0x16, 0x0C },   /* dark panels: near-black warm */
    { 140, SHOCKER_GOLD_R, SHOCKER_GOLD_G, SHOCKER_GOLD_B }, /* Shocker gold */
    { 255, 0xFF, 0xF0, 0xCD },   /* white -> pale gold           */
};
#define RAMP_N ((int)(sizeof(RAMP) / sizeof(RAMP[0])))

static uint32_t pack(int r, int g, int b)
{
    return ((uint32_t)r << 16) | ((uint32_t)g << 8) | (uint32_t)b;
}

void shocker_palette_init(shocker_palette *p, int keep_alert_red)
{
    memset(p, 0, sizeof(*p));
    p->keep_alert_red = keep_alert_red ? 1 : 0;
    for (int l = 0; l < 256; l++) {
        int i = 0;
        while (i < RAMP_N - 2 && l > RAMP[i + 1][0])
            i++;
        int l0 = RAMP[i][0], l1 = RAMP[i + 1][0];
        int span = l1 - l0;
        int t = l - l0;                 /* 0..span */
        int c[3];
        for (int k = 0; k < 3; k++) {
            int a = RAMP[i][k + 1], b = RAMP[i + 1][k + 1];
            c[k] = a + ((b - a) * t + span / 2) / span;
        }
        p->lut[l] = pack(c[0], c[1], c[2]);
    }
}

uint8_t shocker_luma(uint32_t px)
{
    uint32_t r = (px >> 16) & 0xFF, g = (px >> 8) & 0xFF, b = px & 0xFF;
    /* 0.2126 / 0.7152 / 0.0722 in 1/1024ths: 218 + 732 + 74 = 1024 */
    return (uint8_t)((r * 218 + g * 732 + b * 74 + 512) >> 10);
}

int shocker_is_alert_red(uint32_t px)
{
    int r = (px >> 16) & 0xFF, g = (px >> 8) & 0xFF, b = px & 0xFF;
    return r >= 150 && r - g >= 70 && r - b >= 70;
}

uint32_t shocker_map_pixel(const shocker_palette *p, uint32_t px)
{
    if (p->keep_alert_red && shocker_is_alert_red(px))
        return px & 0x00FFFFFFu;
    return p->lut[shocker_luma(px)];
}

void shocker_map_frame(const shocker_palette *p,
                       const uint8_t *src, uint32_t src_pitch,
                       uint8_t *dst, uint32_t dst_pitch,
                       uint32_t width, uint32_t height)
{
    for (uint32_t y = 0; y < height; y++) {
        const uint32_t *s = (const uint32_t *)(src + (size_t)y * src_pitch);
        uint32_t *d = (uint32_t *)(dst + (size_t)y * dst_pitch);
        uint32_t last_in = 0, last_out = p->lut[0];
        /* UI frames are mostly flat runs of one colour: cache the last one. */
        for (uint32_t x = 0; x < width; x++) {
            uint32_t v = s[x] & 0x00FFFFFFu;
            if (v != last_in) {
                last_in = v;
                last_out = shocker_map_pixel(p, v);
            }
            d[x] = last_out;
        }
    }
}
