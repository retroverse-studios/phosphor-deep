# Phosphor Deep: a roguelike for the Atari 2600, on the lab kit's 96 by 80 picture.
# `make` builds build/phosphor-deep.bin (3E, 32K); `make run` opens it in Stella.

NAME     := phosphor-deep
KIT      := kit
ROM      := build/$(NAME).bin
GEN      := build/gen
DASM_INC := $(shell dirname $$(dirname $$(readlink -f $$(which dasm))))/machines/atari2600
PY       := python3
SRC      := $(wildcard src/*.asm src/*.inc src/rooms/*.inc $(KIT)/src/*.inc)
TABLES   := $(GEN)/font.inc $(GEN)/dither.inc $(GEN)/squares.inc $(GEN)/deep_data.inc
SLICES   := 16

all: $(ROM)

$(GEN)/font.inc: tools/mkdata.py $(KIT)/tools/make_font.py
	@mkdir -p $(GEN)
	$(PY) tools/mkdata.py font $@
$(GEN)/deep_data.inc: tools/mkdata.py
	@mkdir -p $(GEN)
	$(PY) tools/mkdata.py data $@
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

# Phosphor mode blends each frame with the last. The picture draws half of
# its 8-dot strips each frame, so without it Stella shows black bars and
# characters that blink in and out as they cross strips.
run: $(ROM)
	stella -bs 3E -pp YES -ppblend 60 $(ROM)

.PHONY: all run
