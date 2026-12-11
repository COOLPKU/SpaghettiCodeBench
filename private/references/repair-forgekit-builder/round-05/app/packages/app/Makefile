CC ?= cc
BUILD_DIR ?= build
CFLAGS ?= -Wall -Wextra -std=c11
all: $(BUILD_DIR)/app
$(BUILD_DIR)/app: $(BUILD_DIR)/main.o ../libbase/$(BUILD_DIR)/libbase.a
	mkdir -p $(BUILD_DIR)
	$(CC) $(CFLAGS) $< ../libbase/$(BUILD_DIR)/libbase.a -o $@
$(BUILD_DIR)/main.o: src/main.c
	mkdir -p $(BUILD_DIR)
	$(CC) $(CFLAGS) -I../libbase/src -c $< -o $@
clean:
	rm -rf build
