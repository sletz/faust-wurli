# make parity: the port against the JSFX, run without a change by ysfx (Apache-2.0), then the page and the plugin against it.
# `make -j3 parity` runs the three parts together.
YSFX_COMMIT = 5c3452fee62583aa3d1b7e877d0c758c4024af89
JSFX = $(DSPPORTS)/Plugin Ports/WurlyBird.jsfx
SYSTEM_LIBS = $(if $(filter Darwin,$(shell uname)),-framework Cocoa -framework Carbon,-ldl -lpthread)
# A checkout is made in NAME.part and renamed when it is complete; one that was interrupted goes on where it stopped.
CHECKOUT = git -C $@.part -c advice.detachedHead=false checkout -q FETCH_HEAD
.PHONY: parity parity-programs parity-page parity-plugin

# Three files of a very large repository: the rest is not downloaded
build/wurlybird:
	git init -q $@.part
	git -C $@.part config remote.origin.url https://github.com/chmaha/DSP-Ports-JSFX.git
	git -C $@.part sparse-checkout set --no-cone /LICENSE "/Plugin Ports/WurlyBird.jsfx" "/Plugin Ports/Dependencies/WurlyBird/"
	git -C $@.part fetch -q --depth 1 --filter=blob:none origin "$$(cat reference/UPSTREAM_COMMIT)"
	$(CHECKOUT)
	mv $@.part $@

build/ysfx:
	git init -q $@.part
	git -C $@.part config remote.origin.url https://github.com/JoepVanlier/ysfx.git
	git -C $@.part fetch -q --depth 1 origin $(YSFX_COMMIT)
	$(CHECKOUT)
	git -C $@.part submodule -q update --init --depth 1 thirdparty/dr_libs
	mv $@.part $@

build/ysfx-build/libysfx.a: | build/ysfx
	$(CMAKE) -S build/ysfx -B build/ysfx-build -DCMAKE_BUILD_TYPE=Release -DYSFX_PLUGIN=OFF -DYSFX_TESTS=OFF -DYSFX_TOOLS=OFF -DYSFX_GFX=OFF
	$(CMAKE) --build build/ysfx-build --parallel $(JOBS)

build/parity/render_jsfx: tests/render_jsfx.cpp build/ysfx-build/libysfx.a
	@mkdir -p build/parity
	$(CXX) -std=c++17 -O2 -I build/ysfx/include $< $$(find build/ysfx-build -name '*.a') $(SYSTEM_LIBS) -o $@

build/parity/reeds.jsfx: scripts/tap_jsfx.py | $(DSPPORTS)
	@mkdir -p build/parity/Dependencies
	cp -R "$(DSPPORTS)/Plugin Ports/Dependencies/WurlyBird" build/parity/Dependencies/
	$(PYTHON) scripts/tap_jsfx.py reeds "$(JSFX)" $@

build/parity/compare_piano: tests/compare_piano.cpp plugin/PianoHost.h generated/reed_dsp.h generated/amplifier_dsp.h
	@mkdir -p build/parity
	$(CXX) -std=c++20 -O3 $< -o $@

# Six seconds of music, with a half pedal, notes struck again under it and more notes than there are voices
build/parity/music.f64: tests/web_parity.mjs build/parity/render_jsfx | $(DSPPORTS)
	$(NODE) tests/web_parity.mjs events > build/parity/events.txt
	build/parity/render_jsfx "$(JSFX)" $@ $$(cat build/parity/events.txt)

parity: parity-programs parity-page parity-plugin

parity-programs: build/parity/render_jsfx build/parity/reeds.jsfx
	FAUSTPROBE="$(FAUSTPROBE)" $(PYTHON) tests/parity.py build/parity/render_jsfx build/parity/reeds.jsfx "$(JSFX)"

parity-page: build/parity/music.f64
	$(NODE) tests/web_parity.mjs compare build/parity/music.f64 -110

parity-plugin: build/parity/music.f64 build/parity/compare_piano
	build/parity/compare_piano build/parity/music.f64 -110 $$(cat build/parity/events.txt)
