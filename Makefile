# Kestrel — build and verification entry points.
#
# Targets:
# - core      : build the no_std core library with rustc
# - engine    : build the UCI host binary (std, links the core rlib)
# - test      : build and run the Rust test binaries
# - check     : full gate (core, structure, purity, no_std, clippy, tests)
# - clean     : remove build artifacts

RUSTC ?= rustc
CARGO ?= cargo
BUILD_DIR := build
SRC_DIR := src
TEST_DIR := tests

CORE_RLIB := $(BUILD_DIR)/libkestrel_core.rlib
CORE_SRC := $(shell find $(SRC_DIR) -name '*.rs' | sort)

# The core is freestanding: no_std, no heap, no external dependencies.
# The host feature drops the freestanding runtime items so the same core
# links into standard-library binaries (tests and host tools).
CORE_FLAGS := --edition 2024 \
              --crate-type=rlib \
              --crate-name=kestrel_core \
              -C opt-level=3 \
              -Zpanic_abort_tests \
              --cap-lints=deny \
              -D warnings \
              --cfg 'feature="host"'

HOST_FLAGS := --edition 2024 \
              -C opt-level=3 \
              -Zpanic_abort_tests \
              --cap-lints=deny \
              -D warnings \
              --extern kestrel_core=$(CORE_RLIB) \
              -L $(BUILD_DIR)

TEST_FLAGS := $(HOST_FLAGS) --test

HOST_BIN := $(BUILD_DIR)/engine
TEST_BINS := $(BUILD_DIR)/perft-test $(BUILD_DIR)/smoke-test $(BUILD_DIR)/nnue-test $(BUILD_DIR)/uci-protocol-test
HOST_SRC := $(shell find $(SRC_DIR)/uci -name '*.rs' | sort)

.PHONY: all core engine test check check-core check-structure check-nostd check-pure check-clippy check-tools clean help

all: core engine

core: $(CORE_RLIB)

$(CORE_RLIB): $(CORE_SRC) $(SRC_DIR)/lib.rs
	@mkdir -p $(BUILD_DIR)
	$(RUSTC) $(CORE_FLAGS) -o $@ $(SRC_DIR)/lib.rs

engine: $(HOST_BIN)

$(HOST_BIN): $(HOST_SRC) $(CORE_RLIB)
	@mkdir -p $(BUILD_DIR)
	$(RUSTC) $(HOST_FLAGS) --crate-name=kestrel_engine -o $@ $(SRC_DIR)/uci/main.rs

$(BUILD_DIR)/perft-test: $(TEST_DIR)/perft.rs $(CORE_RLIB)
	@mkdir -p $(BUILD_DIR)
	$(RUSTC) $(TEST_FLAGS) --crate-name=perft_test -o $@ $(TEST_DIR)/perft.rs

$(BUILD_DIR)/smoke-test: $(TEST_DIR)/smoke.rs $(CORE_RLIB)
	@mkdir -p $(BUILD_DIR)
	$(RUSTC) $(TEST_FLAGS) --crate-name=smoke_test -o $@ $(TEST_DIR)/smoke.rs

$(BUILD_DIR)/nnue-test: $(TEST_DIR)/nnue.rs $(CORE_RLIB)
	@mkdir -p $(BUILD_DIR)
	$(RUSTC) $(TEST_FLAGS) --crate-name=nnue_test -o $@ $(TEST_DIR)/nnue.rs

$(BUILD_DIR)/uci-protocol-test: $(TEST_DIR)/uci_protocol.rs $(HOST_SRC) $(CORE_RLIB)
	@mkdir -p $(BUILD_DIR)
	$(RUSTC) $(TEST_FLAGS) --crate-name=uci_protocol_test -o $@ $(TEST_DIR)/uci_protocol.rs

test: $(TEST_BINS)
	@for bin in $(TEST_BINS); do \
		echo "== $$bin"; \
		$$bin || exit 1; \
	done

check-core: $(CORE_RLIB)
	@echo "OK: core builds with rustc"

check-structure:
	@./tools/check-structure.sh .

check-nostd:
	@./tools/check-nostd.sh

check-pure:
	@./tools/check-pure.sh

check-clippy:
	@$(CARGO) clippy -p kestrel-core --all-targets -- -D warnings

check-tools:
	@$(CARGO) check --workspace --all-targets
	@$(CARGO) clippy --workspace --all-targets -- -D warnings

check: check-core check-structure check-nostd check-pure check-clippy check-tools engine test
	@echo "OK: all gates passed"

clean:
	rm -rf $(BUILD_DIR) target

help:
	@echo "Targets: core, engine, test, check, check-core, check-structure, check-nostd, check-pure, check-clippy, check-tools, clean"
