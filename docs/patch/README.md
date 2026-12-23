# Metal Saga: Season of Steel - English translation v{VERSION}

An unofficial English fan translation of **Metal Saga: Hagane no Kisetsu** (Nintendo DS, Success, 2006), Japan only until now.
The whole game is in English: story, menus, items, battles, help, the staff roll, and the text drawn into pictures.

This archive holds a patch, not the game. You need your own dump of the Japanese cartridge.

## How to play

1. Your dump must be this one (No-Intro name `Metal Saga - Hagane no Kisetsu (Japan)`):
   {BASE}
2. Apply `MetalSaga_SeasonOfSteel_EN_v{VERSION}.xdelta` to it with any xdelta3 patcher:
   - in a browser: Rom Patcher JS (https://www.marcrobledo.com/RomPatcher.js/);
   - on Windows: Delta Patcher or xdelta UI;
   - on the command line: `xdelta3 -d -s "original.nds" MetalSaga_SeasonOfSteel_EN_v{VERSION}.xdelta "Metal Saga - Season of Steel (English).nds"`
3. The result must be:
   {PATCHED}
   If it isn't, the dump is another one, trimmed or already patched. Nothing else will work.
4. Start the patched game from a cold boot. Don't load a savestate made with the Japanese game or with an older version of the patch: it
   brings the old text and code with it. In-game saves are fine.

The game is played with the stylus only: tap to walk, talk and choose. The buttons do nothing, as in the original.

## Good to know

- Tested in DeSmuME. It has not been tried on a real DS or in other emulators: reports are welcome.
- The name keyboard has English pages. A person's name has up to 10 letters and a vehicle's up to 15, as long as they fit their boxes. The
  hiragana and katakana pages are still there; the kanji page made room for the small letters.
- A save made with the Japanese game works, but names stored in it (your companions', your vehicles') stay as they were saved.
- The names in the staff roll are romanized by their usual reading. If yours is wrong, please say so.

## Found a mistake?

Untranslated text, a typo, text that runs out of its box, a crash: https://github.com/mtlgames/metal-saga-hagane-no-kisetsu-en/issues
A screenshot and your in-game save help most.

## Credits and terms

Translation, tools and patch: minhnhattonthat, with extensive AI assistance (Claude by Anthropic) in translating, redrawing the pictures and
testing. Lettering in the redrawn pictures uses fonts under the SIL Open Font License.

Metal Saga is (c) Success and Crea-Tech. This project is not affiliated with them. Free of charge: don't sell it, and don't share patched ROMs.
