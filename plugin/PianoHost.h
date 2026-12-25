// The piano around the two Faust programs: it gives each note a voice (dsp/reed.dsp) and sends their sum through
// dsp/amplifier.dsp. The rules are those of the JSFX: 64 notes, a voice taken from an older note that fades out in 5 ms, and
// a pedal that can be half way down. web/piano-engine.js is the same in JavaScript. No allocation after the constructor.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#define FAUSTFLOAT double
#include "../generated/reed_dsp.h"
#include "../generated/amplifier_dsp.h"

namespace faustwurli {

// The controls of a Faust class, by the last part of their address.
struct Controls : UI {
    std::vector<std::pair<std::string, FAUSTFLOAT *>> all;
    void openTabBox(const char *) override {}
    void openHorizontalBox(const char *) override {}
    void openVerticalBox(const char *) override {}
    void closeBox() override {}
    void addButton(const char *n, FAUSTFLOAT *z) override { all.push_back({n, z}); }
    void addCheckButton(const char *n, FAUSTFLOAT *z) override { all.push_back({n, z}); }
    void addVerticalSlider(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addHorizontalSlider(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addNumEntry(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addHorizontalBargraph(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addVerticalBargraph(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addSoundfile(const char *, const char *, Soundfile **) override {}
    FAUSTFLOAT *find(const std::string &name) const {
        for (const auto &[n, z] : all) if (n == name) return z;
        throw std::runtime_error("no control " + name);
    }
};

class Piano {
public:
    static constexpr int notes = 64, tile = 64;
    enum State { Free, Held, Pedalled, Released };       // what a slot is doing
    struct Slot { State state = Free; int note = 0; long long age = 0; int voice = -1, cut = -1, fade = 0; bool forced = false; };

    Piano() {
        for (auto &v : voices) {
            v.program = std::make_unique<reed_dsp>();
            Controls c;
            v.program->buildUserInterface(&c);
            v.key = c.find("key"); v.gain = c.find("gain"); v.gate = c.find("gate"); v.pedal = c.find("pedal");
            v.strike = c.find("strike"); v.corrected = c.find("MLP corrections"); v.level = c.find("level");
        }
        Controls c;
        amplifier.buildUserInterface(&c);
        volume = c.find("Volume"); vibrato = c.find("Vibrato"); speaker = c.find("Speaker character");
    }
    // Not from the audio thread.
    void prepare(double rate) {
        sampleRate = rate;
        for (auto &v : voices) { v.program->init(int(rate)); *v.pedal = 0; }
        amplifier.init(int(rate));
        slots = {};
        age = 0;
        pedalValue = 0;
        idle = 0;
        fadeLength = int(rate * .005);
    }
    void set(double volumeAt, double vibratoAt, double speakerAt) { *volume = volumeAt; *vibrato = vibratoAt; *speaker = speakerAt; }
    void setCorrections(bool on) { for (auto &v : voices) *v.corrected = on; }
    void setRange(bool whole) { lowest = whole ? 21 : 33; highest = whole ? 108 : 96; }

    void noteOn(int note, int velocity) {
        if (velocity <= 0) { noteOff(note); return; }
        if (note < lowest || note > highest) return;
        // The hammer finds a reed that the pedal lets ring: it is stopped, whatever the pedal does next.
        for (auto &s : slots) if (s.state == Pedalled && s.note == note) {
            s.state = Released;
            s.forced = true;
            *of(s.voice).pedal = 0;
        }
        auto slot = std::find_if(slots.begin(), slots.end(), [](const Slot &s) { return s.state == Free; });
        if (slot == slots.end()) {
            // Released notes go first, then the ones that the pedal holds, then the ones under a finger; the oldest of them.
            const auto rank = [](const Slot &s) { return s.age + (s.state == Pedalled ? 100000000LL : s.state == Held ? 200000000LL : 0LL); };
            slot = std::min_element(slots.begin(), slots.end(), [&](const Slot &a, const Slot &b) { return rank(a) < rank(b); });
            slot->cut = slot->voice;
            slot->fade = fadeLength;
        }
        const int first = 2 * int(slot - slots.begin());
        slot->state = Held;
        slot->note = note;
        slot->age = ++age;
        slot->voice = slot->cut == first ? first + 1 : first;
        slot->forced = false;
        auto &v = of(slot->voice);
        *v.key = note; *v.gain = std::min(1., velocity / 127.); *v.pedal = pedalValue; *v.gate = 1; *v.strike = double(age);
        idle = 0;
    }
    void noteOff(int note) {
        Slot *oldest = nullptr;
        for (auto &s : slots) if (s.state == Held && s.note == note && (!oldest || s.age < oldest->age)) oldest = &s;
        if (!oldest) return;
        oldest->state = released();
        *of(oldest->voice).gate = 0;
    }
    void pedal(double value) {                           // the dampers lift between 0.15 and 0.7
        if (value == pedalValue) return;
        pedalValue = value;
        for (auto &s : slots) if (s.state != Free && !s.forced) {
            *of(s.voice).pedal = value;
            if (s.state != Held) s.state = released();
        }
    }
    void allOff() {
        pedal(0);
        for (auto &s : slots) if (s.state == Held) { s.state = Released; *of(s.voice).gate = 0; }
    }

    template <class Sample> void render(Sample *out, int frames) {
        for (int done = 0; done < frames; done += tile) {
            const int n = std::min(tile, frames - done);
            renderTile(n);
            for (int i = 0; i < n; ++i) out[done + i] = Sample(made[std::size_t(i)]);
        }
    }

    const std::array<Slot, notes> &playing() const { return slots; }
    double level(const Slot &s) const { return s.state == Free ? 0 : *voices[std::size_t(s.voice)].level; }
    double pedalPosition() const { return pedalValue; }

private:
    struct Voice { std::unique_ptr<reed_dsp> program; FAUSTFLOAT *key, *gain, *gate, *pedal, *strike, *corrected, *level; };
    std::array<Voice, 2 * notes> voices;                 // two for a slot: the note that plays and the one that it cut
    std::array<Slot, notes> slots{};
    amplifier_dsp amplifier;
    FAUSTFLOAT *volume, *vibrato, *speaker;
    std::array<double, tile> sum{}, sound{}, made{};
    double sampleRate = 48000, pedalValue = 0, idle = 0;
    long long age = 0;
    int fadeLength = 240, lowest = 33, highest = 96;

    Voice &of(int voice) { return voices[std::size_t(voice)]; }
    State released() const { return pedalValue > .15 ? Pedalled : Released; } // under it, the dampers are all the way down
    void compute(int voice, int n) { double *to[] = {sound.data()}; of(voice).program->compute(n, nullptr, to); }
    void renderTile(int n) {
        if (idle > 2 * sampleRate) { made.fill(0); return; }
        sum.fill(0);
        bool sounding = false;
        for (auto &s : slots) {
            if (s.state != Free) {
                sounding = true;
                compute(s.voice, n);
                for (int i = 0; i < n; ++i) sum[std::size_t(i)] += sound[std::size_t(i)];
                if (*of(s.voice).level <= 1e-4) { s.state = Free; s.voice = -1; } // -80 dB: nobody hears it
            }
            if (s.cut >= 0) {
                sounding = true;
                compute(s.cut, n);
                for (int i = 0; i < n; ++i) sum[std::size_t(i)] += sound[std::size_t(i)] * std::max(0, s.fade - i) / fadeLength;
                s.fade = std::max(0, s.fade - n);
                if (s.fade == 0) s.cut = -1;
            }
        }
        double *from[] = {sum.data()}, *to[] = {made.data()};
        amplifier.compute(n, from, to);
        double peak = 0;
        for (int i = 0; i < n; ++i) peak = std::max(peak, std::abs(made[std::size_t(i)]));
        idle = sounding || peak >= 5e-6 ? 0 : idle + n;
    }
};

} // namespace faustwurli
