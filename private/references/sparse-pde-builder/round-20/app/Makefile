CC ?= cc
CFLAGS ?= -std=c99 -Wall -Wextra -Werror -O2 -Iinclude
LDLIBS ?= -lm

SOURCES := $(wildcard src/*.c)
LIB_SOURCES := $(filter-out src/numsim_main.c,$(SOURCES))
LIB_OBJECTS := $(LIB_SOURCES:src/%.c=build/%.o)
MAIN_OBJECT := build/numsim_main.o

.PHONY: all clean
all: numsim

libnumsim.a: $(LIB_OBJECTS)
	ar rcs $@ $^

numsim: $(MAIN_OBJECT) libnumsim.a
	$(CC) $(CFLAGS) $(MAIN_OBJECT) libnumsim.a $(LDLIBS) -o $@

build/%.o: src/%.c | build
	$(CC) $(CFLAGS) -c $< -o $@

build:
	mkdir -p build

clean:
	rm -rf build numsim libnumsim.a
