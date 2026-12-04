# Firmware (WS1): ZMK module in firmware/zmk, matrix in build.yaml, west workspace in build/fw-ws.
#   just fw                         every build.yaml row -> build/fw/artifacts/<artifact>.uf2
#   just fw worxboard_left_central  only the named rows

# zmkfirmware/zmk-build-arm:stable by its locked digest (tools/images.lock): the tag moves
fw_image   := `awk '$1 == "zmkfirmware/zmk-build-arm:stable" { print $2 }' tools/images.lock`
fw_ws      := "build/fw-ws"
fw_scripts := "firmware/zmk/scripts"

_fw_docker := "docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -e CCACHE_DIR=/work/build/fw-ccache -v $PWD:/work -w /work/" + fw_ws + " " + fw_image

# Build ZMK firmware for every build.yaml row (or the named artifacts)
fw *artifacts: fw-layouts-check fw-keymap-check fw-rotate-check fw-check-tests fw-west
    {{_fw_docker}} sh -c 'west zephyr-export >/dev/null && python3 /work/{{fw_scripts}}/fw_build.py {{artifacts}}'
    @[ -n "{{artifacts}}" ] || just fw-check

# Create/refresh the west workspace; west update runs only when west.yml changed
fw-west:
    mkdir -p {{fw_ws}}/config build/fw-ccache
    cp firmware/zmk/config/west.yml {{fw_ws}}/config/west.yml
    {{_fw_docker}} sh -c 'set -e; [ -d .west ] || west init -l config; \
        if ! cmp -s config/west.yml .west/west.yml.updated; then \
            west update --fetch-opt=--filter=tree:0 && cp config/west.yml .west/west.yml.updated; fi'

# Regenerate worxboard-layouts.dtsi (physical layout + transform) from layout/build/layout.json
fw-layouts:
    python3 {{fw_scripts}}/gen_layouts.py

# Fail if the committed worxboard-layouts.dtsi is stale
fw-layouts-check:
    python3 {{fw_scripts}}/gen_layouts.py --check

# Keymap: 3 layers x 74 bindings, base layer equals the layout.json legends and alone binds the knobs
fw-keymap-check:
    python3 {{fw_scripts}}/check_keymap.py

# Host test of the portrait-to-panel pixel map of the displays (firmware/zmk/src/worx_rotate.h)
fw-rotate-check:
    mkdir -p build
    cc -std=c11 -Wall -Wextra -Werror -I firmware/zmk/src -o build/fw-rotate-test firmware/zmk/tests/rotate_test.c
    build/fw-rotate-test

# Post-build checks: both core rows rotate the display; right peripheral: no BLE/battery symbols, flash budget
fw-check:
    python3 {{fw_scripts}}/fw_check.py build/fw

# Regression tests for post-build checks (no firmware build needed)
fw-check-tests:
    python3 -m unittest discover -s firmware/zmk/tests -p 'test_*.py'

# Remove firmware build outputs (keeps the west workspace)
fw-clean:
    rm -rf build/fw
