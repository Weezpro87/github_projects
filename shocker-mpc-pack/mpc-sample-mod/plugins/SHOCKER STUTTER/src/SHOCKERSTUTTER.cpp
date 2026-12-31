// SHOCKERSTUTTER.cpp - SHOCKER STUTTER: tempo-synced buffer-repeat / glitch, by Weez Pop.
//
// SPDX-License-Identifier: MIT
//
// Why this exists: a stutter/buffer-repeat effect is a staple of modern Trap/Drill
// production and isn't in the MPC Sample's stock effect set (nor in community OS
// mods' feature lists). Built as an official Knob FX plugin so it's a real insert
// effect, not a workaround.
//
// How it works: each cycle (Division x Repeats, locked to the host tempo) is split
// into `Repeats` equal slots. The first slot passes audio through untouched while
// also recording it into a small per-channel buffer. Every slot after that replays
// the recorded slot instead of fresh input -- the classic "stutter" sound -- with
// an optional per-repeat fade (Decay) and reverse. A short crossfade at each slot
// boundary (Smooth) avoids clicks.
//
// Normal knobs: Division, Repeats, Mix.
// SHIFT knobs:  Smooth, Decay, Reverse.

#include "mpc_plugin.h"
#include "dsp/math.h"
#include "dsp/tempo.h"
#include <vector>
#include <cmath>
#include <algorithm>

using namespace mpc::dsp;

class SHOCKERSTUTTER : public mpc::Plugin
{
public:
    enum Params { kDivision, kRepeats, kMix, kSmooth, kDecay, kReverse, kNumParams };

    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "SHOCKER STUTTER";
        i.vendor = "Weez Pop";
        i.uniqueId = MPC_FOURCC('W', '0', 't', 'Q');
        i.version = 1000;
        i.isInstrument = false;
        i.numInputs = 2;
        i.numOutputs = 2;
        i.tailSamples = 0;
        return i;
    }

    SHOCKERSTUTTER() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        addParam(choiceParam("division", "Division", divisionNames(), kDivisionSixteenth));
        addParam(intParam   ("repeats",  "Repeats",  1, 8, 4));
        addParam(floatParam ("mix",      "Mix",      0.0f, 100.0f, 100.0f, "%", 0));
        addParam(floatParam ("smooth",   "Smooth",   0.0f, 100.0f, 25.0f,  "%", 0));
        addParam(floatParam ("decay",    "Decay",    0.0f, 100.0f, 30.0f,  "%", 0));
        addParam(boolParam  ("reverse",  "Reverse",  false));
        if (numParams() != kNumParams) mpc::log("SHOCKERSTUTTER: parameter count mismatch");

        addProgram("Trap Chop",   { (float)kDivisionSixteenth, 4.0f, 100.0f, 20.0f, 25.0f, 0.0f });
        addProgram("Drill Glitch",{ (float)kDivisionEighth,    6.0f, 100.0f, 15.0f, 40.0f, 1.0f });
        addProgram("Subtle Roll", { (float)kDivisionSixteenth, 2.0f, 70.0f,  35.0f, 10.0f, 0.0f });
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override
    {
        sampleRate_ = sampleRate;
        // Longest practical slot: a whole bar (division "1/1" = 4 beats) at a slow 40 BPM.
        const int maxSlotSamples = (int)(beatsToSamples(4.0f, 40.0, sampleRate)) + 1;
        for (Channel& ch : chan_)
        {
            ch.buffer.assign((size_t)maxSlotSamples, 0.0f);
        }
        maxSlotSamples_ = maxSlotSamples;
    }

    void reset() override
    {
        for (Channel& ch : chan_) { std::fill(ch.buffer.begin(), ch.buffer.end(), 0.0f); }
        pos_ = 0.0;
    }

    void process(mpc::ProcessContext& ctx) override
    {
        const int   divIndex = getInt(kDivision);
        const int   repeats  = clamp(getInt(kRepeats), 1, 8);
        const float mix      = get(kMix) * 0.01f;
        const float smooth   = get(kSmooth) * 0.01f;
        const float decay    = get(kDecay) * 0.01f;
        const bool  reverse  = getBool(kReverse);

        const float slotBeats = divisionBeats(divIndex);
        int slotLenSamples = (int)beatsToSamples(slotBeats, ctx.transport.bpm, ctx.sampleRate);
        slotLenSamples = clamp(slotLenSamples, 8, maxSlotSamples_);
        const double cycleLenSamples = (double)slotLenSamples * (double)repeats;
        const int smoothSamples = clamp((int)(smooth * 0.5f * slotLenSamples), 0, slotLenSamples / 2);

        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];

        for (int i = 0; i < ctx.numFrames; ++i)
        {
            if (pos_ >= cycleLenSamples) pos_ = std::fmod(pos_, cycleLenSamples);
            const int posInCycle = (int)pos_;
            const int slotIndex = clamp(posInCycle / slotLenSamples, 0, repeats - 1);
            const int posInSlot = posInCycle - slotIndex * slotLenSamples;

            float edgeFade = 1.0f;
            if (smoothSamples > 0)
            {
                const float fadeIn = clamp((float)posInSlot / (float)smoothSamples, 0.0f, 1.0f);
                const float fadeOut = clamp((float)(slotLenSamples - 1 - posInSlot) / (float)smoothSamples, 0.0f, 1.0f);
                edgeFade = fadeIn < fadeOut ? fadeIn : fadeOut;
            }

            outL[i] = processSample(chan_[0], inL[i], slotIndex, posInSlot, slotLenSamples, reverse, decay, edgeFade, mix);
            outR[i] = processSample(chan_[1], inR[i], slotIndex, posInSlot, slotLenSamples, reverse, decay, edgeFade, mix);

            pos_ += 1.0;
        }
    }

private:
    struct Channel { std::vector<float> buffer; };

    static float processSample(Channel& ch, float dry, int slotIndex, int posInSlot, int slotLen,
                                bool reverse, float decay, float edgeFade, float mix)
    {
        float wet;
        if (slotIndex == 0)
        {
            // Capture slot: pass through, and record for the repeats that follow.
            ch.buffer[(size_t)posInSlot] = dry;
            wet = dry;
        }
        else
        {
            const int readPos = reverse ? (slotLen - 1 - posInSlot) : posInSlot;
            const int clamped = clamp(readPos, 0, slotLen - 1);
            const float repeatGain = std::pow(1.0f - decay, (float)slotIndex);
            wet = ch.buffer[(size_t)clamped] * repeatGain * edgeFade;
        }
        return dry + (wet - dry) * mix;
    }

    Channel chan_[2];
    double sampleRate_ = 44100.0;
    double pos_ = 0.0;
    int maxSlotSamples_ = 44100;
};

MPC_PLUGIN_ENTRY(SHOCKERSTUTTER)
