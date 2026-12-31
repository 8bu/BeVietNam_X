"""The inventory of valid Vietnamese syllables: (onset, rime), both without tone.

This is data shared by the reference function and the font builder. Conversion
logic is not shared: each of the two has its own.
"""

ONSETS = ("", *"b c ch d đ g gh gi h k kh l m n ng ngh nh p ph qu r s t th tr v x".split())

RIMES = """
a ac ach ai am an ang anh ao ap at au ay
ă ăc ăk ăm ăn ăng ăp ăt
â âc âm ân âng âp ât âu ây
e ec em en eng eo ep et
ê êch êm ên êng ênh êp êt êu
i ia ich im in inh ip it iu
iêc iêm iên iêng iêp iêt iêu
o oa oac oach oai oam oan oang oanh oao oap oat oay
oăc oăm oăn oăng oăt
oc oe oem oen oeo oet oi om on ong ooc oong op ot
ô ôc ôi ôm ôn ông ôp ôt
ơ ơi ơm ơn ơp ơt
u ua uân uâng uât uây uc uê uêch uênh ui um un ung uơ up ut
uôc uôi uôm uôn uông uôt
uy uya uych uyn uynh uyp uyt uyu uyên uyêt
ư ưa ưc ưi ưm ưn ưng ưt ưu
ươc ươi ươm ươn ương ươp ươt ươu
y ych ynh yt yêm yên yêng yêt yêu
""".split()

# "qu" takes the "u", so its rimes are a list of their own.
_QU = set("""
a ac ach ai am an ang anh ao ap at au ay ăc ăm ăn ăng ăp ăt âc ân âng ât ây
e em en eo ep et ê êch ên ênh êt êu i ich in it iu ôc ơ ơi ơm ơn ơp ơt
y ych ynh yt yên yêt
""".split())
_FRONT = ("e", "ê", "i", "y")
_ROUNDED = ("oa", "oă", "oe", "uâ", "uê", "uơ", "uy")  # written with "qu", never "c"


def _valid(onset: str, rime: str) -> bool:
    if onset == "qu":
        return rime in _QU
    if rime == "uơ":  # the only words: huơ, khuơ, thuơ, thuở
        return onset in ("h", "kh", "th")
    if rime == "ăk":  # place names: Đắk Lắk
        return onset in ("đ", "l")
    if rime in ("ă", "â"):  # letter names
        return onset == ""
    if rime.startswith("y"):
        if rime == "y":
            return onset in ("", "h", "k", "l", "m", "s", "t", "th", "v")
        return onset == "" and rime.startswith("yê")
    if rime == "êng":  # "giêng": the "i" of "iêng" is in the onset
        return onset == "gi"
    front = rime.startswith(_FRONT)
    if onset == "":
        return not rime.startswith("iê")
    if onset == "c":
        return not front and not rime.startswith(_ROUNDED)
    if onset == "k":
        return front or rime == "an"  # Bắc Kạn
    if onset == "g":
        # "giu" and "gia" are "gi" + rime
        return not front or (rime.startswith("i") and rime not in ("ia", "iu") and not rime.startswith("iê"))
    if onset in ("gh", "ngh"):
        return front
    if onset == "ng":
        return not front
    if onset == "gi":
        return not rime.startswith("i")
    return True


SYLLABLES = tuple((o, r) for o in ONSETS for r in RIMES if _valid(o, r))
