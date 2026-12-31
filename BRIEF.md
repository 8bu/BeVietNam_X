# BeVietNam_IM.tff

**A Vietnamese input method disguised as a typeface.**

## Idea

What if typing Vietnamese were as simple as changing your font?

BeVietNam_IM extends Be Vietnam Pro so that familiar VNI and Telex typing sequences appear as correctly accented Vietnamese, without installing or activating a separate input method.

| Typing method | What you type | What you see |
|---|---|---|
| VNI | Xin chao2 tam5 biet65 | Xin chào tạm biệt |
| VNI | Xin cha2o ta5m bie65t | Xin chào tạm biệt |
| Telex | Xin chaof tamj bieetj | Xin chào tạm biệt |
| Telex | Xin chafo tajm bieejt | Xin chào tạm biệt |

## Vision

Make the font itself understand how Vietnamese people type. Different habits should lead to the same visible result: indicators at the end of a syllable, between letters, or in different supported orders.

This is not another Vietnamese keyboard application. It is an experiment in what a typeface can do beyond drawing letters.

## Experience

- Choose VNI or Telex mode, then type naturally.
- See Vietnamese diacritics appear as the input takes shape.
- Keep standard Vietnamese and unrelated text readable.
- Switch to an ordinary font to reveal the original input.

## Scope

- Both VNI and Telex as modes of one project.
- Common vowel and tone modifiers, different indicator placements, uppercase and lowercase.
- Sensible treatment of literal digits, English words, punctuation and invalid combinations.
- Start with the Regular weight of Be Vietnam Pro.
- Keep the actual conversion inside font shaping; the demo may control the font or mode but should not convert the text with JavaScript.

## Success

A live demo where users immediately understand the idea by typing their usual VNI or Telex input, plus downloadable font files that reproduce the same behavior in compatible rendering environments.

## Important distinction

The font changes how the text is rendered, not its underlying Unicode. Copying, searching or submitting the text still uses the original typed input. Some ambiguous sequences cannot be resolved uniquely by a font.

The project is a proposed experiment, not a fully implemented IME. The .tff ending is branding; actual font files use .ttf or .woff2.

Base typeface: Be Vietnam Pro (SIL Open Font License 1.1), with upstream attribution and license retained.
