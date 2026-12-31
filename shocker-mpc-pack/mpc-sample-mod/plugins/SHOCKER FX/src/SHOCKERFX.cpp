// SHOCKERFX.cpp - SHOCKER FX: a 3-mode character effect (Dirty / Warm / Clean) for Weez Pop.
//
// SPDX-License-Identifier: MIT
//
// Built for the MPC Sample's Knob FX: exactly 6 touchable parameters (3 normal knobs,
// 3 more while SHIFT is held, see plugin.json / docs/knob-fx.md). Also runs as an
// ordinary VST2 insert effect on the bigger MPC line and in a VST2 host on a computer.
//
// Signal path per channel:
//   in -> tone tilt (one-pole based brightness tilt) -> mode-dependent character stage
//       -> DC blocker -> output trim -> dry/wet mix
//
// Modes:
//   Dirty : driven, asymmetric saturation (odd+even harmonics) with a bitcrush-style
//           Texture control -- aggressive, for the Trap/Drill side of the kit.
//   Warm  : tape-style soft saturation, a gentle lowpass, a slow out-of-phase amplitude
//           wobble and a breath of noise, all scaled by Texture -- Boom Bap/Lo-Fi side.
//   Clean : light saturation plus a high-frequency "exciter" sheen set by Texture --
//           stays close to transparent even at high Drive, for the luxury/polish side.

#include "mpc_plugin.h"
#include "dsp/math.h"
#include "dsp/onepole.h"
#include "dsp/lfo.h"
#include "dsp/noise.h"
#include <cmath>

using namespace mpc::dsp;

class SHOCKERFX : public mpc::Plugin
{
public:
    enum Params { kDrive, kTone, kMix, kMode, kTexture, kOutput, kNumParams };
    enum Mode { kDirty = 0, kWarm, kClean };

    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "SHOCKER FX";
        i.vendor = "Weez Pop";
        i.uniqueId = MPC_FOURCC('W', '4', 'e', 'z');
        i.version = 1000;
        i.isInstrument = false;       // effect: MPC Sample only loads effects as Knob FX
        i.numInputs = 2;
        i.numOutputs = 2;
        i.tailSamples = 0;            // no feedback loop, nothing rings on after input stops
        return i;
    }

    SHOCKERFX() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        addParam(floatParam ("drive",   "Drive",     0.0f,   100.0f,  35.0f,  "%", 0));
        addParam(floatParam ("tone",    "Tone",   -100.0f,   100.0f,   0.0f,  "",  0));
        addParam(floatParam ("mix",     "Mix",       0.0f,   100.0f, 100.0f,  "%", 0));
        addParam(choiceParam("mode",    "Mode",     {"Dirty", "Warm", "Clean"}, kWarm));
        addParam(floatParam ("texture", "Texture",   0.0f,   100.0f,  30.0f,  "%", 0));
        addParam(floatParam ("output",  "Output",  -12.0f,    12.0f,   0.0f,  "dB", 1));
        if (numParams() != kNumParams) mpc::log("SHOCKERFX: parameter count mismatch");

        // Few, rock-solid presets -- one per character, dialed to taste rather than a
        // wide, thin spread of variations.
        addProgram("Dirty", { 55.0f,  10.0f, 100.0f, (float)kDirty, 45.0f, -2.0f });
        addProgram("Warm",  { 30.0f, -15.0f, 100.0f, (float)kWarm,  35.0f,  0.0f });
        addProgram("Clean", { 15.0f,  20.0f, 100.0f, (float)kClean, 25.0f,  1.0f });
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override
    {
        for (Channel* ch : { &l_, &r_ })
        {
            ch->tilt.setCutoff(900.0f, sampleRate);
            ch->warmLp.setCutoff(6000.0f, sampleRate);
            ch->cleanHp.setCutoff(3200.0f, sampleRate);
            ch->dc.prepare(sampleRate);
            ch->wobble.setSampleRate(sampleRate);
            ch->wobble.setShape(LFO::Shape::Sine);
            ch->wobble.setFrequency(0.6f);
        }
        r_.wobble.reset(0.37f);     // out of phase with L: wobble adds motion without collapsing the image
        r_.hiss.reseed(0xC0FFEEu);  // different noise sequence per channel
    }

    void reset() override
    {
        for (Channel* ch : { &l_, &r_ })
        {
            ch->tilt.reset();
            ch->warmLp.reset();
            ch->cleanHp.reset();
            ch->dc.reset();
        }
    }

    void process(mpc::ProcessContext& ctx) override
    {
        const float drive   = get(kDrive) * 0.01f;
        const float tone    = get(kTone) * 0.01f;      // -1..1
        const float mix     = get(kMix) * 0.01f;
        const int   mode    = getInt(kMode);
        const float texture = get(kTexture) * 0.01f;
        const float outGain = dbToGain(get(kOutput));

        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];

        for (int i = 0; i < ctx.numFrames; ++i)
        {
            outL[i] = processSample(l_, inL[i], drive, tone, mode, texture, outGain, mix);
            outR[i] = processSample(r_, inR[i], drive, tone, mode, texture, outGain, mix);
        }
    }

private:
    struct Channel
    {
        OnePoleLP tilt, warmLp;
        OnePoleHP cleanHp;
        DCBlocker dc;
        LFO wobble;
        PinkNoise hiss;
    };

    // Tone > 0 brightens (adds highs back on top), Tone < 0 darkens (leans on the
    // lowpassed signal). One one-pole filter, reused as the split point.
    static float tiltEq(Channel& ch, float x, float tone)
    {
        const float low = ch.tilt.process(x);
        const float high = x - low;
        const float brightAmount = clamp(tone * 0.5f + 0.5f, 0.0f, 1.0f);
        return lerp(low, x + high * 1.5f, brightAmount);
    }

    static float processSample(Channel& ch, float x, float drive, float tone, int mode,
                                float texture, float outGain, float mix)
    {
        const float dry = x;
        float y = tiltEq(ch, x, tone);

        switch (mode)
        {
            case kDirty:
            {
                const float driveGain = 1.0f + drive * 11.0f;
                const float bias = 0.06f;
                float shaped = fastTanh((y + bias) * driveGain * 1.3f) - fastTanh(bias * driveGain * 1.3f);
                // Texture: amplitude step-quantizing (bitcrush) for grit; low texture stays near
                // transparent, high texture crushes hard.
                const float levels = lerp(4096.0f, 10.0f, texture);
                shaped = std::round(shaped * levels) / levels;
                y = shaped;
                break;
            }
            case kWarm:
            {
                const float driveGain = 1.0f + drive * 3.0f;
                const float norm = fastTanh(driveGain);
                float shaped = fastTanh(y * driveGain) / (norm > 0.001f ? norm : 0.001f);
                shaped = ch.warmLp.process(shaped);
                const float wob = ch.wobble.process();              // -1..1, slow (tape-style flutter)
                shaped *= 1.0f + wob * texture * 0.12f;
                shaped += ch.hiss.process() * texture * 0.015f;      // a breath of tape hiss
                y = shaped;
                break;
            }
            case kClean:
            default:
            {
                const float driveGain = 1.0f + drive * 1.0f;
                const float norm = fastTanh(driveGain);
                float shaped = fastTanh(y * driveGain) / (norm > 0.001f ? norm : 0.001f);
                const float sheen = ch.cleanHp.process(shaped);
                shaped += sheen * texture * 0.35f;                   // high-frequency exciter sheen
                y = shaped;
                break;
            }
        }

        y = ch.dc.process(y) * outGain;
        y = softClip(y);   // a safety ceiling: driven modes can poke over 0 dBFS without this
        return dry + (y - dry) * mix;
    }

    Channel l_, r_;
};

MPC_PLUGIN_ENTRY(SHOCKERFX)
