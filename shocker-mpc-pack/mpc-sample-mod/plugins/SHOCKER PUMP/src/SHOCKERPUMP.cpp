// SHOCKER PUMP - a tempo-synced pump/duck effect for the Akai MPC Sample, by Weez Pop.
//
// Why this plugin exists: MPC Sample effect plugins are fixed to one stereo
// in / one stereo out (see mpc_plugin.h PluginInfo::numInputs/numOutputs) -
// there is no separate sidechain input bus, so a real keyed sidechain
// compressor is not possible here. The practical substitute every producer
// actually reaches for on closed effect-chain gear is a tempo-synced pump
// (the LFOTool / Kickstart approach): the gain ducks on a beat grid and
// recovers on a shaped curve. SHOCKER PUMP does that, plus a second mode
// that ducks off the plugin's own input transients (self-sidechain) for
// tightening low end without any external key signal at all.
//
// Built on Akai's official MPC Plugin SDK. See README.md for the DSP design.

#include "mpc_plugin.h"
#include "dsp/math.h"
#include "dsp/tempo.h"

#include <cmath>
#include <algorithm>

namespace {

using namespace mpc::dsp;

enum ParamIndex
{
    kDivision = 0,  // tempo division for Synced mode
    kDepth,         // % gain reduction at the bottom of the duck
    kCurve,         // recovery shape
    kAttack,        // ms, time to duck down
    kRelease,       // ms, time to recover to unity
    kMode,          // Synced (beat grid) vs Follow (self-sidechain on input transients)
    kNumParams
};

enum Mode { kModeSynced = 0, kModeFollow = 1 };
enum Curve { kCurveClassic = 0, kCurvePluck, kCurveSmooth, kCurveStab };

constexpr int kMaxChannels = 2;

// The duck/recovery envelope as a function of position within the current
// cycle. Continuous at both ends (starts at 1.0, dips to 1-depth, returns
// exactly to 1.0) so retriggering never clicks.
float attackShape(int curve, float t, float depth)
{
    t = clamp(t, 0.0f, 1.0f);
    float dip;
    if (curve == kCurveStab)
        dip = depth * std::pow(clamp(t * 4.0f, 0.0f, 1.0f), 0.3f);   // near-instant chop
    else
        dip = depth * std::sqrt(t);                                   // fast, punchy dip
    return 1.0f - dip;
}

float releaseShape(int curve, float t, float depth)
{
    t = clamp(t, 0.0f, 1.0f);
    const float oneMinusT = 1.0f - t;
    float g;
    switch (curve)
    {
    case kCurveSmooth:
        // Raised cosine: symmetric, no harshness.
        g = 1.0f - depth * 0.5f * (1.0f + std::cos(kPi * t));
        break;
    case kCurvePluck:
    {
        const float base = 1.0f - depth * oneMinusT * oneMinusT;       // classic ease-out
        const float overshoot = 0.10f * depth * std::sin(kPi * t) * t; // 0 at t=0 and t=1
        g = base + overshoot;
        break;
    }
    case kCurveStab:
    {
        const float base = 1.0f - depth * oneMinusT * oneMinusT;
        const float ring = 0.05f * depth * std::sin(kTwoPi * t) * std::exp(-4.0f * t);
        g = base + ring;
        break;
    }
    case kCurveClassic:
    default:
        g = 1.0f - depth * oneMinusT * oneMinusT;                      // fast rise, settles into top
        break;
    }
    return clamp(g, 0.0f, 1.3f);
}

float envelopeGain(float pos, float attackSamples, float releaseSamples, int curve, float depth)
{
    if (pos < attackSamples)
    {
        const float t = attackSamples > 0.0f ? pos / attackSamples : 1.0f;
        return attackShape(curve, t, depth);
    }
    const float relPos = pos - attackSamples;
    if (relPos < releaseSamples)
    {
        const float t = releaseSamples > 0.0f ? relPos / releaseSamples : 1.0f;
        return releaseShape(curve, t, depth);
    }
    return 1.0f;   // holding at unity until the next retrigger
}

} // namespace

class SHOCKERPUMP : public mpc::Plugin
{
public:
    SHOCKERPUMP() : mpc::Plugin(makeInfo())
    {
        addParam(mpc::choiceParam("division", "Division", divisionNames(), kDivisionEighth));
        addParam(mpc::floatParam ("depth",    "Depth",    0.0f,   100.0f, 60.0f,  "%",  0));
        addParam(mpc::choiceParam("curve",    "Curve",    {"Classic", "Pluck", "Smooth", "Stab"}, kCurveClassic));
        addParam(mpc::floatParam ("attack",   "Attack",   1.0f,   200.0f, 15.0f,  "ms", 1));
        addParam(mpc::floatParam ("release",  "Release",  20.0f,  1000.0f, 180.0f, "ms", 0));
        addParam(mpc::choiceParam("mode",     "Mode",     {"Synced", "Follow"}, kModeSynced));

        addProgram("Classic Pump",    {(float)kDivisionEighth,  70.0f, (float)kCurveClassic, 10.0f, 220.0f, (float)kModeSynced});
        addProgram("Tight Glue",     {(float)kDivisionQuarter, 30.0f, (float)kCurveSmooth,   25.0f, 180.0f, (float)kModeSynced});
        addProgram("Transient Duck", {(float)kDivisionEighth,  55.0f, (float)kCurveStab,       5.0f, 120.0f, (float)kModeFollow});
    }

    void prepare(double sampleRate, int maxBlockSize) override
    {
        (void)maxBlockSize;
        sampleRate_ = sampleRate;
        reset();
    }

    void reset() override
    {
        pos_ = 0.0;
        cycleLen_ = 0.0f;
        fastEnv_ = slowEnv_ = 0.0f;
        wasAboveThresh_ = false;
    }

    void process(mpc::ProcessContext& ctx) override
    {
        const int numFrames   = ctx.numFrames;
        const int numChannels = clamp(ctx.numOutputs, 0, kMaxChannels);
        const int numInputs   = ctx.numInputs;

        const int   mode  = getInt(kMode);
        const int   curve = getInt(kCurve);
        const float depth = clamp(get(kDepth) * 0.01f, 0.0f, 1.0f);

        const float attackSamplesReq  = msToSamples(get(kAttack),  sampleRate_);
        const float releaseSamplesReq = msToSamples(get(kRelease), sampleRate_);

        float attackSamples;
        float releaseSamples;

        if (mode == kModeSynced)
        {
            const float divBeats = divisionBeats(getInt(kDivision));
            cycleLen_ = beatsToSamples(divBeats, ctx.transport.bpm, ctx.sampleRate);
            if (cycleLen_ < 2.0f) cycleLen_ = 2.0f;

            if (ctx.transport.valid && ctx.transport.ppqValid)
            {
                const float phase01 = ppqPhase(ctx.transport.ppqPos, divBeats);
                pos_ = (double)phase01 * (double)cycleLen_;
            }

            attackSamples  = clamp(attackSamplesReq, 1.0f, cycleLen_ * 0.45f);
            releaseSamples = clamp(releaseSamplesReq, 1.0f, cycleLen_ - attackSamples);
        }
        else
        {
            attackSamples  = std::max(1.0f, attackSamplesReq);
            releaseSamples = std::max(1.0f, releaseSamplesReq);
            cycleLen_      = attackSamples + releaseSamples;
        }

        // Fixed-time follower constants: fast onset tracker vs. a slow baseline.
        // Not user params - this is transient *detection*, not the musical
        // Attack/Release the user dials in for the duck shape itself.
        const float fastCoeff = onePoleCoeff(3.0f,   sampleRate_);
        const float slowCoeff = onePoleCoeff(250.0f, sampleRate_);

        for (int i = 0; i < numFrames; ++i)
        {
            const float inL = (ctx.inputs != nullptr && numInputs > 0 && ctx.inputs[0] != nullptr) ? ctx.inputs[0][i] : 0.0f;
            const float inR = (ctx.inputs != nullptr && numInputs > 1 && ctx.inputs[1] != nullptr) ? ctx.inputs[1][i] : inL;

            if (mode == kModeFollow)
            {
                const float rectified = std::fabs(0.5f * (inL + inR));
                fastEnv_ += fastCoeff * (rectified - fastEnv_);
                slowEnv_ += slowCoeff * (rectified - slowEnv_);

                const bool above = fastEnv_ > slowEnv_ * 1.6f + 0.004f;
                if (above && !wasAboveThresh_) pos_ = 0.0;
                wasAboveThresh_ = above;

                pos_ += 1.0;
            }
            else
            {
                pos_ += 1.0;
                if (cycleLen_ > 0.0f && pos_ >= (double)cycleLen_) pos_ -= (double)cycleLen_;
            }

            const float env = envelopeGain((float)pos_, attackSamples, releaseSamples, curve, depth);

            const float srcL = inL;
            const float srcR = (numChannels > 1) ? inR : inL;

            if (numChannels > 0) ctx.outputs[0][i] = softClip(srcL * env);
            if (numChannels > 1) ctx.outputs[1][i] = softClip(srcR * env);
        }
    }

    void parameterChanged(int index, float plainValue) override
    {
        (void)index; (void)plainValue;
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo info;
        info.name         = "SHOCKER PUMP";
        info.vendor       = "Weez Pop";
        info.uniqueId     = MPC_FOURCC(kUid[0], kUid[1], kUid[2], kUid[3]);
        info.version      = 1000;
        info.isInstrument = false;
        info.numInputs    = 2;
        info.numOutputs   = 2;
        info.tailSamples  = 1;
        return info;
    }

    static constexpr char kUid[5] = "WPMP";

    double sampleRate_ = 44100.0;
    double pos_        = 0.0;
    float  cycleLen_   = 0.0f;

    float fastEnv_         = 0.0f;
    float slowEnv_         = 0.0f;
    bool  wasAboveThresh_  = false;
};

MPC_PLUGIN_ENTRY(SHOCKERPUMP)
