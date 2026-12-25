// The interface: the reeds under the lid, one for each key, the knobs, the keyboard. The same as the page (web/app.js).
#pragma once
#include "FaustWurli.h"
#include "IControls.h"

using namespace iplug;
using namespace igraphics;

namespace look {
const IColor night{255, 21, 23, 26}, lid{255, 36, 40, 45}, well{255, 27, 30, 34}, edge{255, 58, 64, 71}, steel{255, 109, 118, 128}, paper{255, 242, 239, 232},
    glow{255, 226, 101, 58}, quiet{255, 139, 148, 158}, ink{255, 28, 31, 35}, pressed{255, 240, 180, 155}, pressedBlack{255, 168, 71, 42};
constexpr float margin = 14, reedsTop = 50, reedsBottom = 170, knobsBottom = 262;
inline IText label(float size, const IColor &color, EAlign align = EAlign::Center) { return IText(size, color, "Roboto-Regular", align, EVAlign::Middle); }
}

class PianoView final : public IControl {
public:
    PianoView(const IRECT &r, FaustWurli &p) : IControl(r), plug(p) { mDblAsSingleClick = true; }
    bool IsDirty() override { return true; }             // the reeds move by themselves

    void Draw(IGraphics &g) override {
        using namespace look;
        hits.clear();
        keys.clear();
        g.FillRect(night, mRECT);
        g.DrawText(label(22, paper, EAlign::Near), "Faust Wurli", {margin, 8, 160, 42});
        g.DrawText(label(12, quiet, EAlign::Near), "version " PLUG_VERSION_STR, {138, 11, 260, 43});
        const int notes = plug.display.notes;
        g.DrawText(label(13, quiet, EAlign::Far), (std::to_string(notes) + (notes == 1 ? " note" : " notes")).c_str(), {mRECT.R - 260, 8, mRECT.R - margin - 90, 42});
        button(g, {mRECT.R - margin - 76, 9, mRECT.R - margin, 41}, "GitHub", false, [this] { GetUI()->OpenURL(PLUG_URL_STR); });
        const bool whole = plug.GetParam(kKeys)->Int() == 1;
        const int low = whole ? 21 : 33, high = whole ? 108 : 96;
        reeds(g, low, high);
        const float y = reedsBottom + 30;
        button(g, {mRECT.R - margin - 330, y, mRECT.R - margin - 230, y + 34}, "Corrections", plug.GetParam(kCorrections)->Bool(), [this] { flip(kCorrections); });
        button(g, {mRECT.R - margin - 222, y, mRECT.R - margin - 142, y + 34}, "88 keys", whole, [this] { plug.display.panic = true; flip(kKeys); });
        button(g, {mRECT.R - margin - 134, y, mRECT.R - margin - 72, y + 34}, "Pedal", plug.display.pedal > .15f, [this] { pedal(true); });
        button(g, {mRECT.R - margin - 64, y, mRECT.R - margin, y + 34}, "Panic", false, [this] { plug.display.panic = true; });
        keyboard(g, {margin, knobsBottom + 4, mRECT.R - margin, mRECT.B - margin}, low, high);
    }

    void OnMouseDown(float x, float y, const IMouseMod &) override {
        if (press(x, y)) return;
        for (const auto &h : hits) if (h.rect.Contains(x, y)) { const auto action = h.action; action(); return; }
    }
    void OnMouseDrag(float x, float y, float, float, const IMouseMod &) override { if (held >= 0) press(x, y); }
    void OnMouseUp(float, float, const IMouseMod &) override { lift(); if (pedalHeld) pedal(false); }

private:
    struct Hit { IRECT rect; std::function<void()> action; };
    struct Key { IRECT rect; int note; bool black; };
    FaustWurli &plug;
    std::vector<Hit> hits;
    std::vector<Key> keys;
    int held = -1;
    bool pedalHeld = false;

    static bool black(int note) { const int k = note % 12; return k == 1 || k == 3 || k == 6 || k == 8 || k == 10; }
    void send(void (*make)(IMidiMsg &, int, int), int a, int b) { IMidiMsg m; make(m, a, b); plug.SendMidiMsgFromUI(m); }
    void lift() {
        if (held >= 0) send([](IMidiMsg &m, int n, int) { m.MakeNoteOffMsg(n, 0); }, held, 0);
        held = -1;
    }
    bool press(float x, float y) {
        const Key *found = nullptr;
        for (const auto &k : keys) if (k.rect.Contains(x, y) && (!found || k.black)) found = &k;
        if (!found) { lift(); return false; }
        if (held != found->note) {
            lift();
            held = found->note;                          // the lower the pointer, the harder the strike
            send([](IMidiMsg &m, int n, int v) { m.MakeNoteOnMsg(n, v, 0); }, held, int(35 + 85 * std::clamp((y - found->rect.T) / found->rect.H(), 0.f, 1.f)));
        }
        return true;
    }
    void pedal(bool on) {
        pedalHeld = on;
        send([](IMidiMsg &m, int, int v) { m.MakeControlChangeMsg(IMidiMsg::kSustainOnOff, v, 0); }, 0, on ? 1 : 0);
    }
    void flip(int param) {
        plug.BeginInformHostOfParamChangeFromUI(param);
        plug.SendParameterValueFromUI(param, plug.GetParam(param)->GetNormalized() > .5 ? 0. : 1.);
        plug.EndInformHostOfParamChangeFromUI(param);
    }
    void button(IGraphics &g, IRECT r, const char *text, bool on, std::function<void()> action) {
        using namespace look;
        g.FillRoundRect(on ? glow : lid, r, 6);
        g.DrawRoundRect(on ? glow : edge, r, 6);
        g.DrawText(label(14, on ? night : paper), text, r);
        hits.push_back({r, std::move(action)});
    }

    // Steel tongues, longer in the bass, that swing as much as their strongest partial, on a scale of 60 dB.
    void reeds(IGraphics &g, int low, int high) {
        using namespace look;
        const IRECT r{margin, reedsTop, mRECT.R - margin, reedsBottom};
        g.FillRoundRect(well, r, 6);
        const float step = r.W() / float(high - low + 1), height = r.H();
        phase += 1.3f;
        for (int n = low; n <= high; ++n) {
            const float x = r.L + (n - low + .5f) * step, length = height * (.86f - .5f * (n - 21) / 87.f), level = plug.display.level[n];
            const float shown = level > 0 ? std::clamp(1.f + std::log10(level) / 3.f, 0.f, 1.f) : 0.f, sway = shown * step * .9f * std::sin(phase + n);
            g.PathMoveTo(x, r.T + 6);
            g.PathQuadraticBezierTo(x, r.T + 6 + .6f * length, x + sway, r.T + 6 + length);
            g.PathStroke(IPattern(shown > 0 ? IColor::LinearInterpolateBetween(steel, glow, .3f + .7f * shown) : steel), std::max(1.5f, step * .42f));
        }
        g.FillRect(edge, {r.L, r.T, r.R, r.T + 7});     // the bar they are screwed to
        const float peak = plug.display.peak, db = std::clamp(1.f + std::log10(peak + 1e-9f) / 3.f, 0.f, 1.f);
        g.FillRect(peak > .98f ? COLOR_RED : glow, {r.L, r.B - 3, r.L + db * r.W(), r.B});
    }
    float phase = 0;

    void keyboard(IGraphics &g, IRECT r, int low, int high) {
        using namespace look;
        int whites = 0;
        for (int n = low; n <= high; ++n) whites += !black(n);
        const float w = r.W() / float(whites);
        for (int pass = 0; pass < 2; ++pass) {
            int position = 0;
            for (int n = low; n <= high; ++n) {
                const bool b = black(n), down = plug.display.down[n];
                if (b == (pass == 1)) {
                    const IRECT k = b ? IRECT(r.L + position * w - .3f * w, r.T, r.L + position * w + .3f * w, r.T + .62f * r.H())
                                      : IRECT(r.L + position * w + .5f, r.T, r.L + (position + 1) * w - .5f, r.B);
                    g.FillRoundRect(down ? (b ? pressedBlack : pressed) : b ? ink : paper, k, 3);
                    keys.push_back({k, n, b});
                }
                position += !b;
            }
        }
        g.FillRect({255, 124, 47, 27}, {r.L, r.T - 4, r.R, r.T});
    }
};

inline void layoutPiano(IGraphics &g, FaustWurli &plug) {
    using namespace look;
    g.LoadFont("Roboto-Regular", ROBOTO_FN);
    g.AttachCornerResizer(EUIResizerMode::Scale, false);
    g.AttachPanelBackground(night);
    g.EnableMouseOver(true);
    g.AttachControl(new PianoView({0, 0, PLUG_WIDTH, PLUG_HEIGHT}, plug));
    const IVStyle style = DEFAULT_STYLE.WithColor(kBG, COLOR_TRANSPARENT).WithColor(kFG, lid).WithColor(kPR, glow).WithColor(kFR, steel).WithColor(kHL, IColor(60, 255, 255, 255))
        .WithColor(kSH, IColor(90, 0, 0, 0)).WithColor(kX1, glow).WithDrawShadows(false).WithLabelText(label(14, paper).WithVAlign(EVAlign::Top)).WithValueText(label(12.5f, quiet).WithVAlign(EVAlign::Bottom));
    const std::pair<int, const char *> knobs[] = {{kVolume, "Volume"}, {kVibrato, "Vibrato"}, {kSpeaker, "Speaker"}};
    for (int i = 0; i < 3; ++i)
        g.AttachControl(new IVKnobControl({margin + i * 100.f, reedsBottom + 4, margin + i * 100.f + 92, knobsBottom - 6}, knobs[i].first, knobs[i].second, style));
}
