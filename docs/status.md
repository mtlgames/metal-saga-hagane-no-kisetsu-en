# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0 done 2026-12-24).
- **Done:** repo set up, DeSmuME QA fork runs the dump headless, `tools/ndsimage.py` rebuilds it byte for byte (`tests/test_build.py`, which is also phase 3's check).
- **Next:** recon: text encoding and where strings live (`/system`, `/itemdata`, `/combat/text`, ARM9), pointer format, font, compression, earlier patches; then the graphics-text survey (`docs/re/`).
- **Known so far:** no overlays; ARM9 0x10AD98 bytes at 0x02000000; 6826 loose files, no archives except one sdat (`python -X utf8 tools/romtree.py` lists them); standard Nitro graphics (NCGR/NCBR/NCLR/NSCR/NCER/NANR). Title is up by frame 600, touch only.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
