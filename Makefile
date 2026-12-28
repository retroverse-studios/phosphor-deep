# Phosphor Deep: a roguelike for the Atari 2600, on the lab kit's 96 by 80 picture.
# `make` builds build/phosphor-deep.bin (3E, 32K); `make run` opens it in Stella.

NAME     := phosphor-deep
KIT      := kit
ROM      := build/$(NAME).bin
GEN      := build/gen
DASM_INC := $(shell dirname $$(dirname $$(readlink -f $$(which dasm))))/machines/atari2600
PY       := python3
SRC      := $(wildcard src/*.asm src/*.inc src/rooms/*.inc $(KIT)/src/*.inc)
TABLES   := $(GEN)/font.inc $(GEN)/dither.inc $(GEN)/squares.inc $(GEN)/deep_data.inc $(GEN)/text_data.inc $(GEN)/turn_data.inc $(GEN)/gen_data.inc $(GEN)/map_data.inc $(GEN)/screen_data.inc $(GEN)/rows.inc
SLICES   := 16

all: $(ROM)

$(GEN)/font.inc: tools/mkdata.py $(KIT)/tools/make_font.py
	@mkdir -p $(GEN)
	$(PY) tools/mkdata.py font $@
$(GEN)/deep_data.inc: tools/mkdata.py
	@mkdir -p $(GEN)
	$(PY) tools/mkdata.py data $@
$(GEN)/text_data.inc: tools/mkdata.py
	@mkdir -p $(GEN)
	$(PY) tools/mkdata.py text $@
$(GEN)/turn_data.inc: tools/mkdata.py
	@mkdir -p $(GEN)
	$(PY) tools/mkdata.py turn $@
$(GEN)/screen_data.inc: tools/mkdata.py tools/password.py
	@mkdir -p $(GEN)
	$(PY) tools/mkdata.py screens $@
$(GEN)/map_data.inc: tools/mkmap.py
	@mkdir -p $(GEN)
	$(PY) tools/mkmap.py data $@
$(GEN)/gen_data.inc: tools/mkdata.py
	@mkdir -p $(GEN)
	$(PY) tools/mkdata.py gen $@
$(GEN)/rows.inc: tools/mkrows.py tools/mkdata.py $(KIT)/tools/rows.py
	@mkdir -p $(GEN)
	$(PY) tools/mkrows.py $@
$(GEN)/dither.inc: $(KIT)/tools/make_dither.py
	@mkdir -p $(GEN)
	$(PY) $(KIT)/tools/make_dither.py $@
$(GEN)/squares.inc: $(KIT)/tools/make_squares.py
	@mkdir -p $(GEN)
	$(PY) $(KIT)/tools/make_squares.py $@

# The ROM must be exactly SLICES x 2K.
$(ROM): $(SRC) $(TABLES)
	dasm src/main.asm -Isrc -I$(KIT)/src -I$(GEN) -I$(DASM_INC) -f3 -v0 -o$@ -lbuild/$(NAME).lst -sbuild/$(NAME).sym
	@size=$$(wc -c < $@); want=$$(( $(SLICES) * 2048 )); if [ $$size -ne $$want ]; then echo "FAIL: ROM is $$size bytes, not $$want"; exit 1; fi

# The picture is drawn whole on every frame (the kit's scanlines), so it
# needs no phosphor blending.
run: $(ROM)
	stella -bs 3E -pp NO $(ROM)

# M1: the flicker test that chose the scanlines. Fire switches between the
# 30 Hz flicker the game used to have and the scanline picture it has now.
# Run it with phosphor off.
M1 := build/m1/m1.bin
$(M1): m1/m1.asm m1/mkpic.py tools/mkdata.py
	@mkdir -p build/m1
	$(PY) m1/mkpic.py build/m1/pic.inc
	dasm m1/m1.asm -Ibuild/m1 -I$(DASM_INC) -f3 -v0 -o$@ -lbuild/m1/m1.lst -sbuild/m1/m1.sym
m1: $(M1)
run-m1: $(M1)
	stella -pp NO $(M1)

test: $(ROM)
	$(PY) tools/report.py check
	$(PY) tests/levels.py
	$(PY) tests/monsters.py
	$(PY) tests/options.py
	$(PY) tests/colours.py
	$(PY) tests/walk.py R R U R R R R R R

.PHONY: all run test m1 run-m1
