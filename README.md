# Victory Conditions Overhaul — Traduzione in Italiano by Franz

Italian translation of [Victory Conditions Overhaul](https://steamcommunity.com/sharedfiles/filedetails/?id=3140200173)
(VCO) for Total War: WARHAMMER III, kept in step with the current version of the mod.

*Traduzione italiana di Victory Conditions Overhaul, aggiornata all'ultima versione della mod.*

## Credits / Riconoscimenti

- **bonzo**: the original Italian translation
  ([workshop 3586561916](https://steamcommunity.com/sharedfiles/filedetails/?id=3586561916), up to VCO 6.7.1).
  This project starts from that work: almost all of the existing text is theirs.
  The Workshop preview image (`workshop/!vco_ita.png`) is also bonzo's.
- **franz**: update to the current VCO (December 2026): new texts, the Trophy Vault,
  revision of the strings VCO changed after 6.7.1, and alignment of names and terms
  with the game's official Italian localisation.
- **OhMan** and **Wolfy**: Victory Conditions Overhaul itself.
- Terminology: character names, places, units and game mechanics follow Creative
  Assembly's official Italian localisation (Catai, Ogri, Malus Lamanera...), so the
  mod's text matches what players see in the rest of the game.

Released under the Apache License 2.0, like VCO itself (see `LICENSE`).

## Install / Installazione

Subscribe on the [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3858772742), and enable it in the launcher together with
VCO. The pack is named `!vco_ita.pack`, so it loads before the parent mod and
before the old translation pack (`!victory_conditions_overhaul_ita.pack`).
You can disable the old one.

*Iscriviti alla mod sul Workshop e attivala nel launcher insieme a VCO. La vecchia
traduzione può essere disattivata.*

Strings that are not translated yet fall back to VCO's English text.

## Layout

| Path | What |
|------|------|
| `loc/<table>.tsv` | The translation: one file per VCO `.loc` table (`key`, `text`, `tooltip`). Becomes `text/db/!<table>.loc` in the pack. |
| `source/<table>.tsv` | The English text each Italian string was translated from. When VCO changes a string, this is how the change is noticed. `?` means "unknown, needs review". |
| `todo/<table>.tsv` | Strings waiting for translation: `new` ones, and `changed` ones with the old English and old Italian alongside. Fill the `italian` column. |
| `parent.json` | The VCO pack the translation was last synced against, including its Steam update time (`steam_time_updated`). |
| `tools/` | Python 3 scripts (no dependencies; `zstd` is needed only for `glossary.py build`). |

Text in the TSV files is on one line per string: a newline is written `\n`, a tab `\t`,
a backslash `\\`. Keep VCO's markup untouched: `[[col:yellow]]…[[/col]]`, `[[img:…]][[/img]]`,
`[[url:…]]…[[/url]]`, `{{tr:…}}`, `%n`, `%s`, `%d`.

## Updating to a new VCO version

A GitHub Actions workflow (`.github/workflows/vco-update.yml`) asks Steam once a day
when VCO was last updated. If that is later than the version in `parent.json`, it
opens an issue labelled `vco-update`, and GitHub emails it to the repository owner.
To check by hand: `python3 tools/parent_update.py`.

```sh
# the subscribed workshop copy is used by default; WH3_WORKSHOP / WH3_DATA override the paths
python3 tools/sync.py                 # new/changed strings -> todo/, removed ones dropped
python3 tools/glossary.py build       # once: official EN/IT game texts -> cache/ (local only)
python3 tools/glossary.py context vco_mission_text   # todo rows with official terms + similar translated strings
python3 tools/glossary.py term "Ultimate Victory"    # how a term is rendered officially and in this mod
# ... fill the "italian" column in todo/*.tsv ...
python3 tools/sync.py                 # merges filled rows into loc/ and source/
python3 tools/check.py                # markup must match the English; --warnings for numbers
python3 tools/build.py                # -> dist/!vco_ita.pack
```

`tools/sync.py --parent PATH` and `tools/build.py --copy-to "<WH3>/data"` are useful for
testing in game.

## Publishing on the Workshop

1. `python3 tools/build.py --copy-to "<WH3 install>/data"`
2. Put `workshop/preview.png` next to it as `!vco_ita.png` (the launcher wants an image with
   the same name as the pack).
3. In the WH3 launcher: Mods → Upload / Update, select `!vco_ita.pack`. Use
   `workshop/descrizione.bbcode` as the description.
