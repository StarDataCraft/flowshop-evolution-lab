CFLAGS=-O3 -march=native -ffp-contract=off -fPIC -shared -Wall -Wextra
all: kernel/libpfsp.so
kernel/libpfsp.so: kernel/pfsp.c
	gcc $(CFLAGS) -o $@ $< -lm
asan: kernel/pfsp.c
	gcc -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -ffp-contract=off -fPIC -shared -o kernel/libpfsp_asan.so $< -lm
test: all
	python3 -m pytest -q tests
