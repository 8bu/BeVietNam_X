# BeVietNam IM BeTelex

Be Vietnam Pro that renders Telex typing as Vietnamese: `Xin chaof tamj bieetj` shows as
`Xin chào tạm biệt`. The keys are in [SPEC.md](SPEC.md). Build and tests are at the
[root](../README.md). Font: `dist/BeVietNam_IM_BeTelex-Regular.ttf` and `.woff2`.

| File | Content |
| :--- | :--- |
| `rules.py` | The Telex keys, on top of `shared/fontbuild.py` |
| `telex.py` | Reference `telex(text)`: what a text must render as |
| `tests/` | Reference, HarfBuzz and browser tests |

## Rules beyond the spec

- A second `a`, `e` or `o` anywhere later in a syllable makes `â ê ô`: `tama` is `tâm`, `hongo`
  is `hông`, `bietje` is `biệt`. Only when the result is a syllable (`banana` and `dataf` stay as
  typed). A third one takes it back: `tamaa` is `tama`. The second `o` of `oao` and `oeo` is a
  letter (`ngoeof` is `ngoèo`).
- `ooo` before `c` or `ng` is `oo`: `xooong` is `xoong`, `sooocs` is `soóc`. Tone keys and `z` may
  stand between the `o` keys (`soosoc` is `soóc`, `xoofong` is `xoòng`).
- A second `d` anywhere later in a word that starts with `d` makes đ: `ditdj` is `địt`, `dangd`
  is `đang`. A third `d` takes it back: `dadd` is `dad`.
- `aaa`, `ass`, `ddd`: the doubled key hides once and shows once. Keys right after it show too
  (`asss` is `ass`). A doubled tone key is a letter, so `catff` is `catf`.
- `ww` with no vowel to mark is a plain `w`; `www` stays as typed, as does `ww` in a word with a
  digit, a Vietnamese letter or a combining mark.
- A digit is part of its word, so `w3c`, `s3` and `es6` stay as typed.
- A second tone key leaves the word as typed (`asf`).

## English words that are also Telex

Set such text in an ordinary font, or double the key.

| Typed | Shows | Typed | Shows | Typed | Shows |
| :--- | :--- | :--- | :--- | :--- | :--- |
| is | í | as | á | of | ò |
| if | ì | or | ỏ | us | ú |
| has | há | was | ứa | his | hí |
| this | thí | see | sê | too | tô |
| now | nơ | how | hơ | own | ơn |
| down | dơn | moon | môn | soon | sôn |
| keep | kêp | been | bên | tree | trê |
| door | dổ | six | sĩ | mix | mĩ |
| box | bõ | tax | tã | test | tét |
| best | bét | rest | rét | there | thể |
| these | thế | did | đi | dad | đa |
| dud | đu | data | dât | nana | nân |
| mama | mâm | papa | pâp | tata | tât |
| meme | mêm | photo | phôt | moto | môt |
| mono | môn | dodo | đô | here | hể |
| sense | sến | | | | |

For the words that a second `a`, `e` or `o` changes, a third one gives the word back: `dataa`
shows `data`, `nanaa` `nana`.

A doubled letter also loses one: `pass` shows `pas`, `miss` `mis`, `less` `les`, `boss` `bos`,
`kiss` `kis`. So does a third `d`: `daddy` shows `dady`.

In a word with two keys, doubling one is not enough: `wass` shows `ưas`, and `wwass` shows `wass`,
not `was`. Set such words in an ordinary font.

## Limits

As for VNI: copy, search and forms give the typed keys; a key more than 10 glyphs after its
letter has no effect. `telex(text)` does not mirror that last limit.
