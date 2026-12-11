CC ?= cc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra

.PHONY: all clean
all: minicc

minicc: minicc.c
	$(CC) $(CFLAGS) minicc.c -o $@

clean:
	rm -f minicc
