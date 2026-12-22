#!/bin/bash
# run.sh rom.a78 seconds outprefix ; env: SYS=a7800|a7800p SCRIPT="frame:keys,..." SNAPS="f1,f2" WAV=file DUMP=frame
# keys: U D L R F(left button) G(right button) S(select) P(pause) -(none)
cd "$(dirname "$0")"; SYS=${SYS:-a7800}; mkdir -p out roms/a7800 roms/a7800p
python3 mkbios.py roms/a7800/7800.u7
python3 -c "b=open('roms/a7800/7800.u7','rb').read();open('roms/a7800p/c300558-001b.u7','wb').write(b*4)"
OUT=$3 mame $SYS -rompath roms -cart "$1" -video none -sound none -nothrottle -seconds_to_run $2 \
  -autoboot_script snap.lua -autoboot_delay 0 -snapshot_directory out -skip_gameinfo \
  -nvram_directory out/nv -cfg_directory out/cfg ${WAV:+-wavwrite $WAV}
