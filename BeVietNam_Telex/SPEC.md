# BeVietNam Telex: spec

The second package. The decisions of the VNI spec apply (valid Vietnamese syllables only, traditional tone placement, shaping only, Regular weight, consumed keys ligate, coda rules, word boundaries, upper and lower case). This file gives only the Telex keys.

## Layout of the monorepo

- `BeVietNam_VNI/` (renamed from `BeVietNam_IM/`) and `BeVietNam_Telex/`: one package each, with its spec, its rules, its reference function and its tests.
- `shared/`: syllable table, vendored base font, and build or test code that both packages use. No copy of the same code in both packages.
- `demo/`: one demo page for both, with a small VNI / Telex switch. The design stays as it is now.
- Font: `BeVietNam_Telex-Regular.ttf` and `.woff2`, family name `BeVietNam Telex`.

## Keys

| Keys | Effect |
| :--- | :--- |
| `s f r x j` | sắc, huyền, hỏi, ngã, nặng |
| `z` | removes the tone |
| `a` … `a`, `e` … `e`, `o` … `o` | â ê ô |
| `aw` | ă |
| `ow uw` | ơ ư (`uow` gives ươ, as `uo7` does in VNI) |
| `w` alone | ư, when the syllable is then valid (`nhw` is `như`) |
| `d` … `d` | đ |

- A tone key may stand anywhere after the first vowel letter: `chaof` = `chafo`, `bieetj` = `bieejt`.
- `w` may stand after its vowel or at the end of the syllable (`trawng`, `trangw`).
- A second `a`, `e` or `o` anywhere later in the syllable makes â ê ô, as in Unikey, in any order with
  the tone key: `tama` = `taam` = `tâm`, `hongo` = `hông`, `bietje` = `bieetj` = `biệt`. The syllable
  and coda rules still apply (`dataf` stays `dataf`). The second `o` of `oao` and `oeo` is a letter
  (`ngoeof` = `ngoèo`).
- A third `a`, `e` or `o` is an escape wherever it stands: `tamaa` renders `tama`.
- In a syllable that starts with `d`, a second `d` anywhere later makes đ, in any order with the other
  keys: `ditdj` = `ditjd` = `ddijt` = `địt`, `dangd` = `đang` (as `d9` in VNI). The syllable and coda
  rules still apply. A `d` in any other word is a letter.
- A doubled key is an escape: the first hides, the second shows (`ass` renders `as`, `aaa` renders `aa`, `ddd` renders `dd`, `ww` renders `w`).
- A third `d` is an escape wherever it stands: `dadd` renders `dad`.
- The keys right after an escape are literal (`asss` renders `ass`). `ww` with no vowel to mark renders `w`; `www` stays `www`.
- `ooo` before `c` or `ng` is the `oo` of `xoong` and `soóc`; tone keys may stand between the `o` keys.
- A letter that is a tone key stays a normal letter when it is not after a vowel (`xa`, `ra`, `sau`).
- Accepted limit: some English words are also valid input (`is` renders `í`, `was` renders `ứa`). The
  delayed `â ê ô` adds more: `data` renders `dât`, `nana` `nân`, `mama` `mâm`, `papa` `pâp`, `photo`
  `phôt`, `dodo` `đô`, `here` `hể`, `sense` `sến`. List the common ones in the README.

## Test

As for VNI: an independent `telex(word)` reference, every valid syllable in every supported key order and case, plus expectations written by hand, including the brief examples (`Xin chaof tamj bieetj` and `Xin chafo tajm bieejt` render `Xin chào tạm biệt`), and a list of common English words with their expected rendering.
