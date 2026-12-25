#pragma once
#include "IPlug_include_in_plug_hdr.h"
#include "PianoHost.h"
#include <atomic>

enum EParams { kVolume = 0, kVibrato, kSpeaker, kCorrections, kKeys, kNumParams };

class FaustWurli final : public iplug::Plugin {
public:
    // What the audio thread shows to the interface, and the only thing that it asks for besides MIDI.
    struct Display {
        std::atomic<float> level[128]{};                 // of the reed of a key
        std::atomic<bool> down[128]{};
        std::atomic<float> peak{0}, pedal{0};
        std::atomic<int> notes{0};
        std::atomic<bool> panic{false};
    };

    explicit FaustWurli(const iplug::InstanceInfo &info);
#if IPLUG_DSP
    void ProcessBlock(iplug::sample **in, iplug::sample **out, int frames) override;
    void ProcessMidiMsg(const iplug::IMidiMsg &msg) override;
    void OnReset() override;
#endif
    Display display;

private:
    faustwurli::Piano piano;
    std::array<iplug::IMidiMsg, 2048> events{};
    int eventCount = 0;
};
