# Makefile Kestrel MK1 — pintuan pembangunan krat inti `no_std`.
#
# Aturan keras yang diperiksa `make`:
# - `cek-nostd`: krat inti bebas `std::` (pustaka eksternal juga nol).
# - `cek-pure`: proyek ini melarang Python sebagai jalur implementasi.
# - `clippy`: `-D warnings` pada seluruh workspace.

EXE ?= kestrel
CARGO ?= cargo

# Krat yang WAJIB no_std (dijaga `cek-nostd`).
KRAT_NOSTD := kestrel-core kestrel-nnue kestrel-search kestrel-eval

# Build portabel (default) agar biner bisa dikirim ke worker latih mana pun.
# `make build-native` memakai kode spesifik mesin ini: lebih cepat, TIDAK
# portabel (SIGILL di mesin tanpa fitur RUSTFLAGS native).
DIR_NATIVE ?= target/native

.PHONY: all build build-release build-native test fmt clippy cek-nostd cek-pure clean help

all: build-release

# Build biner rilis portabel.
build build-release:
	$(CARGO) build --release -p kestrel-cli
	cp target/release/kestrel-cli ./$(EXE)

# Build agresif: kode spesifik CPU mesin ini (SIMD/ISA penuh).
build-native:
	CARGO_TARGET_DIR=$(DIR_NATIVE) \
	RUSTFLAGS="-C target-cpu=native -C target-feature=+aes,+sse4.2" \
	$(CARGO) build --release -p kestrel-cli
	cp $(DIR_NATIVE)/release/kestrel-cli ./$(EXE)

# Gate utama arsitektur: krat inti hanya boleh `core`/`alloc`, bukan `std`.
# `extern crate std;` di blok cfg(test) tetap sah (harness uji butuh std).
cek-nostd:
	@echo "== cek-nostd: $(KRAT_NOSTD) =="
	@if grep -rEn 'std::' $(KRAT_NOSTD)/src; then \
		echo "GAGAL: ditemukan std:: pada krat no_std"; exit 1; \
	fi
	@echo "OK: tidak ada std:: pada krat inti"

test:
	$(CARGO) test --workspace

fmt:
	$(CARGO) fmt --all

clippy:
	$(CARGO) clippy --workspace --all-targets -- -D warnings

clean:
	rm -f ./$(EXE)
	$(CARGO) clean

# Gate murni-Rust: proyek Kestrel MK1 dilarang memakai Python sebagai jalur
# implementasi (pembinaan, build, maupun kode inti). Bahasa yang diizinkan
# hanya Rust plus asm hasil kompilatornya.
cek-pure:
	@echo "== cek-pure: tanpa Python (Rust + asm) =="
	@if find . -name '*.py' -not -path './target/*' | grep -q .; then \
		echo "GAGAL: ditemukan file *.py di luar target/"; exit 1; \
	fi
	@if grep -rniE 'python' Cargo.toml $(KRAT_NOSTD)/src kestrel-cli/src; then \
		echo "GAGAL: rujukan python ditemukan"; exit 1; \
	fi
	@echo "OK: murni Rust (+asm)"

help:
	@echo "Target: build build-release build-native test fmt clippy cek-nostd cek-pure clean"
	@echo "Variabel: EXE=nama-biner, DIR_NATIVE=target/native"