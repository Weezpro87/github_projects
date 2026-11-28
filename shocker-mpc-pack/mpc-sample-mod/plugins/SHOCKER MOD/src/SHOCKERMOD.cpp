// SHOCKERMOD.cpp - SHOCKER MOD: an LFO-driven filter / tremolo / auto-pan effect, by Weez Pop.
//
// SPDX-License-Identifier: MIT
//
// Why this exists: real MPC Sample owners (forums, reviews) have asked for basic
// modulation (LFOs) on the device -- there is none in the stock effect set. This
// fills that gap as an official Knob FX plugin: one LFO, three destinations.
//
// Normal knobs: Rate, Depth, Target (Filter / Tremolo / Pan).
// SHIFT knobs:  Shape (Sine/Triangle/Saw/Square/S&H), Mix, Width (stereo phase offset).

#include "mpc_plugin.h"
#include "dsp/math.h"
#include "dsp/lfo.h"
#include "dsp/svf.h"
#include <cmath>

using namespace mpc::dsp;

class SHOCKERMOD : public mpc::Plugin
{
public:
    enum Params { kRate, kDepth, kTarget, kShape, kMix, kWidth, kNumParams };
    enum Target { kFilter = 0, kTremolo, kPan };

    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "SHOCKER MOD";
        i.vendor = "Weez Pop";
        i.uniqueId = MPC_FOURCC('W', 'X', 'T', '8');
        i.version = 1000;
        i.isInstrument = false;
        i.numInputs = 2;
        i.numOutputs = 2;
        i.tailSamples = 0;
        return i;
    }

    SHOCKERMOD() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        addParam(logParam   ("rate",  "Rate",   0.05f, 15.0f, 3.0f, "Hz", 2));
        addParam(floatParam ("depth", "Depth",   0.0f, 100.0f, 60.0f, "%", 0));
        addParam(choiceParam("target","Target", {"Filter", "Tremolo", "Pan"}, kFilter));
        addParam(choiceParam("shape", "Shape",  LFO::shapeNames(), (int)LFO::Shape::Sine));
        addParam(floatParam ("mix",   "Mix",     0.0f, 100.0f, 100.0f, "%", 0));
        addParam(floatParam ("width", "Width",   0.0f, 180.0f, 90.0f, "deg", 0));
        if (numParams() != kNumParams) mpc::log("SHOCKERMOD: parameter count mismatch");

        addProgram("Auto-Filter", { 2.5f, 70.0f, (float)kFilter,  (float)LFO::Shape::Sine,     100.0f, 60.0f });
        addProgram("Tremolo",     { 5.0f, 65.0f, (float)kTremolo, (float)LFO::Shape::Triangle, 100.0f, 0.0f  });
        addProgram("Auto-Pan",    { 0.6f, 100.0f,(float)kPan,     (float)LFO::Shape::Sine,     100.0f, 90.0f });
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override
    {
        for (int ch = 0; ch < 2; ++ch)
        {
            lfo_[ch].setSampleRate(sampleRate);
            svf_[ch].setSampleRate(sampleRate);
        }
    }

    void reset() override
    {
        for (int ch = 0; ch < 2; ++ch) { lfo_[ch].reset(0.0f); svf_[ch].reset(); }
    }

    void process(mpc::ProcessContext& ctx) override
    {
        const float rate   = get(kRate);
        const float depth  = get(kDepth) * 0.01f;
        const int   target = getInt(kTarget);
        const int   shape  = getInt(kShape);
        const float mix    = get(kMix) * 0.01f;
        const float widthPhase = get(kWidth) / 360.0f;   // 0..0.5 of a cycle

        for (int ch = 0; ch < 2; ++ch)
        {
            lfo_[ch].setShape(shape);
            lfo_[ch].setFrequency(rate);
        }
        // Lock the right channel's phase to the left's plus Width, once per block (both run at
        // the same rate afterward, so the offset holds for the whole block without re-syncing
        // per sample). Skipped for Sample & Hold: reset() would re-roll its held value every
        // block, which is audibly worse than a fixed width offset for that one shape.
        if (shape != (int)LFO::Shape::SampleHold)
            lfo_[1].reset(wrapPhase(lfo_[0].phase() + widthPhase));

        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];

        for (int i = 0; i < ctx.numFrames; ++i)
        {
            if (target == kPan)
            {
                // Pan is a single L/R relationship: one shared LFO, no per-channel phase offset.
                const float m = lfo_[0].process();
                lfo_[1].process();   // keep phases identical for pan
                const float panVal = clamp(m * depth, -1.0f, 1.0f);
                float gL, gR;
                equalPowerPan(panVal, gL, gR);
                const float dryL = inL[i], dryR = inR[i];
                const float wetL = dryL * gL * 1.4142f;   // equal-power center is -3dB; restore unity at pan=0
                const float wetR = dryR * gR * 1.4142f;
                outL[i] = dryL + (wetL - dryL) * mix;
                outR[i] = dryR + (wetR - dryR) * mix;
                continue;
            }

            for (int ch = 0; ch < 2; ++ch)
            {
                float m = lfo_[ch].process();
                const float dry = (ch == 0) ? inL[i] : inR[i];
                float wet = dry;

                if (target == kFilter)
                {
                    const float octaves = 3.0f * depth;
                    const float cutoff = clamp(900.0f * std::pow(2.0f, m * octaves), 40.0f, 14000.0f);
                    svf_[ch].set(cutoff, 0.25f);
                    wet = svf_[ch].process(dry, SVF::Mode::Lowpass);
                }
                else   // kTremolo
                {
                    const float unipolar = 0.5f * (m + 1.0f);
                    const float gain = 1.0f - depth * (1.0f - unipolar);
                    wet = dry * gain;
                }

                float* out = (ch == 0) ? outL : outR;
                out[i] = dry + (wet - dry) * mix;
            }
        }
    }

private:
    LFO lfo_[2];
    SVF svf_[2];
};

MPC_PLUGIN_ENTRY(SHOCKERMOD)
