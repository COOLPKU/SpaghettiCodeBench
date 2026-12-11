CC ?= cc
BUILD_DIR ?= build
CFLAGS ?= -Wall -Wextra -std=c11
all: $(BUILD_DIR)/libbase.a
$(BUILD_DIR)/libbase.a: $(BUILD_DIR)/base.o
	mkdir -p $(BUILD_DIR)
	ar rcs $@ $<
$(BUILD_DIR)/base.o: src/base.c
	mkdir -p $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@
clean:
	rm -rf build
