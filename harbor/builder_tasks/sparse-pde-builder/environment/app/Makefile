CC ?= cc
CFLAGS ?= -std=c99 -Wall -Wextra -Werror -O2 -Iinclude
LDLIBS ?= -lm
SOURCES := $(wildcard src/*.c)
OBJECTS := $(SOURCES:src/%.c=build/%.o)

.PHONY: all clean
all: numsim

# R0 is deliberately a buildable empty scaffold; later rounds add libnumsim.a and numsim.
numsim:
	@printf '%s\n' 'sparse-pde scaffold: implementation is introduced by round 1'

clean:
	rm -rf build numsim libnumsim.a

build/%.o: src/%.c
	@mkdir -p build
	$(CC) $(CFLAGS) -c $< -o $@

libnumsim.a: $(OBJECTS)
	ar rcs $@ $^
