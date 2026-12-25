#include "FaustWurli.h"
#include "IPlug_include_in_plug_src.h"
#if IPLUG_EDITOR
#include "PianoView.h"
#endif

FaustWurli::FaustWurli(const InstanceInfo &info) : iplug::Plugin(info, MakeConfig(kNumParams, 1)) {
    GetParam(kVolume)->InitDouble("Volume", 80., 0., 100., .1, "%");
    GetParam(kVibrato)->InitDouble("Vibrato", 50., 0., 100., .1, "%");
    GetParam(kSpeaker)->InitDouble("Speaker", 0., 0., 100., .1, "%");
    GetParam(kCorrections)->InitBool("Corrections", false);
    GetParam(kKeys)->InitEnum("Keys", 0, {"64", "88"});
#if IPLUG_EDITOR
    mMakeGraphicsFunc = [&] { return MakeGraphics(*this, PLUG_WIDTH, PLUG_HEIGHT, PLUG_FPS, GetScaleForScreen(PLUG_WIDTH, PLUG_HEIGHT)); };
    mLayoutFunc = [&](IGraphics *g) { layoutPiano(*g, *this); };
#endif
}

#if IPLUG_DSP
void FaustWurli::OnReset() {
    piano.prepare(GetSampleRate());
    eventCount = 0;
}

void FaustWurli::ProcessMidiMsg(const IMidiMsg &msg) {
    if (eventCount < int(events.size())) events[std::size_t(eventCount++)] = msg;
    else display.panic = true;
}

void FaustWurli::ProcessBlock(sample **, sample **out, int frames) {
    piano.set(GetParam(kVolume)->Value() / 100, GetParam(kVibrato)->Value() / 100, GetParam(kSpeaker)->Value() / 100);
    piano.setCorrections(GetParam(kCorrections)->Bool());
    piano.setRange(GetParam(kKeys)->Int() == 1);
    if (display.panic.exchange(false)) { piano.allOff(); eventCount = 0; }
    int cursor = 0;
    for (int i = 0; i < eventCount; ++i) {
        const auto &m = events[std::size_t(i)];
        const int at = std::clamp(m.mOffset, cursor, frames);
        piano.render(out[0] + cursor, at - cursor);
        cursor = at;
        switch (m.StatusMsg()) {
        case IMidiMsg::kNoteOn: piano.noteOn(m.NoteNumber(), m.Velocity()); break;
        case IMidiMsg::kNoteOff: piano.noteOff(m.NoteNumber()); break;
        case IMidiMsg::kControlChange:
            if (m.mData1 == 64) piano.pedal(m.mData2 / 127.);
            if (m.mData1 == 120 || m.mData1 == 123) piano.allOff();
            break;
        default: break;
        }
    }
    piano.render(out[0] + cursor, frames - cursor);
    eventCount = 0;
    std::copy_n(out[0], frames, out[1]);

    float level[128]{};
    bool down[128]{};
    int notes = 0;
    for (const auto &s : piano.playing()) if (s.state != faustwurli::Piano::Free) {
        level[s.note] = std::max(level[s.note], float(piano.level(s)));
        down[s.note] = down[s.note] || s.state == faustwurli::Piano::Held;
        ++notes;
    }
    for (int n = 0; n < 128; ++n) { display.level[n] = level[n]; display.down[n] = down[n]; }
    float peak = display.peak.load() * .9f;
    for (int i = 0; i < frames; ++i) peak = std::max(peak, float(std::abs(out[0][i])));
    display.peak = peak;
    display.pedal = float(piano.pedalPosition());
    display.notes = notes;
}
#endif
