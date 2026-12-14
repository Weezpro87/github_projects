/* Host tests for the SHOCKER GOLD colour math. No device needed. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "../src/shocker_color.h"

static int g_fail, g_pass;
#define CHECK(cond, ...) do { if (cond) g_pass++; else { g_fail++; \
    printf("FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static double lin(int c8)
{
    double c = c8 / 255.0;
    return c <= 0.03928 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4);
}
static double rel_lum(unsigned px)
{
    return 0.2126 * lin((px >> 16) & 0xFF) + 0.7152 * lin((px >> 8) & 0xFF) + 0.0722 * lin(px & 0xFF);
}
static double contrast(unsigned a, unsigned b)
{
    double la = rel_lum(a), lb = rel_lum(b);
    if (la < lb) { double t = la; la = lb; lb = t; }
    return (la + 0.05) / (lb + 0.05);
}

int main(void)
{
    shocker_palette p;
    shocker_palette_init(&p, 1);

    /* Black stays black, white becomes pale gold, mid grey is Shocker gold. */
    CHECK(shocker_map_pixel(&p, 0x000000) == 0x000000, "black -> %06x", shocker_map_pixel(&p, 0));
    CHECK(shocker_map_pixel(&p, 0xFFFFFF) == 0xFFF0CD, "white -> %06x", shocker_map_pixel(&p, 0xFFFFFF));
    CHECK(p.lut[140] == 0xC9A25A, "luma 140 -> %06x, want c9a25a", p.lut[140]);
    CHECK(shocker_map_pixel(&p, 0xFF000000) == 0, "alpha byte ignored");

    /* Every output is warm: R >= G >= B (a gold tint, never blue/green). */
    for (int l = 0; l < 256; l++) {
        unsigned v = p.lut[l];
        int r = (v >> 16) & 0xFF, g = (v >> 8) & 0xFF, b = v & 0xFF;
        CHECK(r >= g && g >= b, "luma %d -> %06x not gold-toned", l, v);
    }

    /* Brightness order is kept: brighter in, brighter (or equal) out. */
    for (int l = 1; l < 256; l++)
        CHECK(rel_lum(p.lut[l]) >= rel_lum(p.lut[l - 1]) - 1e-12, "ramp not monotonic at %d", l);

    /* Contrast: stock white text on black stays well above 4.5:1. */
    double c_text = contrast(shocker_map_pixel(&p, 0xFFFFFF), shocker_map_pixel(&p, 0x000000));
    CHECK(c_text >= 4.5, "white-on-black contrast %.2f", c_text);
    printf("contrast  themed white text on black: %.1f:1\n", c_text);

    /* Light grey (0xB0) labels on black stay readable as body text. */
    double c_grey = contrast(shocker_map_pixel(&p, 0xB0B0B0), 0);
    CHECK(c_grey >= 4.5, "light grey on black contrast %.2f", c_grey);
    printf("contrast  themed light grey on black: %.1f:1\n", c_grey);

    /* Shocker gold on black passes 4.5:1. */
    double c_gold = contrast(0xC9A25A, 0);
    CHECK(c_gold >= 4.5, "gold on black %.2f", c_gold);
    printf("contrast  Shocker gold on black:      %.1f:1\n", c_gold);

    /* Alert reds pass through unchanged when keep_alert_red is on... */
    CHECK(shocker_map_pixel(&p, 0xE02020) == 0xE02020, "record red kept");
    CHECK(shocker_is_alert_red(0xFF0000), "pure red is alert");
    CHECK(!shocker_is_alert_red(0xC9A25A), "gold is not alert");
    CHECK(!shocker_is_alert_red(0x808080), "grey is not alert");
    /* ...and are themed like everything else when it is off. */
    shocker_palette q;
    shocker_palette_init(&q, 0);
    CHECK(shocker_map_pixel(&q, 0xE02020) != 0xE02020, "record red themed when keep_red=0");

    /* Frame mapping honours pitch padding and leaves padding alone. */
    enum { W = 5, H = 3, SP = 32, DP = 40 };
    unsigned char src[SP * H], dst[DP * H];
    memset(src, 0xAB, sizeof src);
    memset(dst, 0xEE, sizeof dst);
    unsigned colours[W] = { 0x000000, 0xFFFFFF, 0x808080, 0xE02020, 0x123456 };
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++)
            memcpy(src + y * SP + x * 4, &colours[x], 4);
    shocker_map_frame(&p, src, SP, dst, DP, W, H);
    for (int y = 0; y < H; y++) {
        for (int x = 0; x < W; x++) {
            unsigned got;
            memcpy(&got, dst + y * DP + x * 4, 4);
            CHECK(got == shocker_map_pixel(&p, colours[x]), "frame px %d,%d %06x", x, y, got);
        }
        for (int k = W * 4; k < DP; k++)
            CHECK(dst[y * DP + k] == 0xEE, "padding byte %d touched", k);
    }

    printf("test_color: %d passed, %d failed\n", g_pass, g_fail);
    return g_fail ? 1 : 0;
}
