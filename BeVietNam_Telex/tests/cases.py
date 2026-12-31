"""Hand-written (typed, rendered) pairs, used by the reference, shaping and browser tests."""

BRIEF = [
    ("Xin chaof tamj bieetj", "Xin chào tạm biệt"),
    ("Xin chafo tajm bieejt", "Xin chào tạm biệt"),
    ("XIN CHAOF TAMJ BIEETJ", "XIN CHÀO TẠM BIỆT"),
]

CONVERTED = BRIEF + [
    ("VIEETJ Vieetj", "VIỆT Việt"),
    ("ddang DDANG Ddax dd DD", "đang ĐANG Đã đ Đ"),
    # a second "d" anywhere later makes "đ", in any order with the tone key
    ("ditdj ditjd ddijt DITDJ Ditjd", "địt địt địt ĐỊT Địt"),
    ("dangd dand did dad dud dood DaD", "đang đan đi đa đu đô Đa"),
    ("dungsd dwdngf dooongd dooodng dooocdj", "đúng đừng đoong đoong đoọc"),
    # traditional tone placement
    ("hoaf thuys khoer hoanf thuowr", "hòa thúy khỏe hoàn thuở"),
    ("muaf muawf chias ngoaif khuyar khuyur ngoeof quyf quar huyts", "mùa mừa chía ngoài khuỷa khuỷu ngoèo quỳ quả huýt"),
    ("gif ginf giaf gifa gieets gieengs giuwx giuwowngf", "gì gìn già già giết giếng giữ giường"),
    ("quas quoocs quowr quyeenf", "quá quốc quở quyền"),
    # tone keys anywhere after the first vowel, also between the doubled letters
    ("chafo bieejt asa", "chào biệt ấ"),
    # a second "a", "e" or "o" anywhere later in the syllable makes "â ê ô"
    ("tama hongo bietje TAMA Hongo", "tâm hông biệt TÂM Hông"),
    ("tamas tamsa tasma bietej bieetj", "tấm tấm tấm biệt biệt"),
    ("quana toio nguyene dangad dataj", "quân tôi nguyên đâng dật"),
    # but not the second "o" of "oao" and "oeo"
    ("ngoaof ngoeof khoeo ngoafo", "ngoào ngoèo khoeo ngoào"),
    # "w": after its vowel or at the end; one "w" or two for "ươ"
    ("trawng trangw truowng truwowng truowfng ruowuj ruouwj", "trăng trăng trương trương trường rượu rượu"),
    ("muaw muwa uw ow aw hoawcj quawn cuuw uwu", "mưa mưa ư ơ ă hoặc quăn cưu ưu"),
    # "w" alone is "ư"
    ("nhw nhwng tws wf giwx wowcs wa", "như nhưng tứ ừ giữ ước ưa"),
    ("nghieeng aw DDawks Lawks Kanj", "nghiêng ă Đắk Lắk Kạn"),
    # "uow" with no coda, in real words only
    ("huow khuow thuow quow", "huơ khuơ thuơ quơ"),
    # "ooo" is the "oo" of an "oo" rime
    ("xooong sooocs soooc booong", "xoong soóc sooc boong"),
    # tone keys and "z" may also stand between the "o"s of "ooo" and before its coda
    ("soosoc SOOSOC xoofong Xoofong", "soóc SOÓC xoòng Xoòng"),
    ("sooofzsc xooofzfzng xooonfzfzg soofozjc", "soóc xoong xoong soọc"),
    ("xoofzfzofzfzng sooofzsc/chaof", "xoong soóc/chào"),
    # "z" removes the tone
    ("asz toansz casz", "a toan ca"),
    ("chaof,tamj-bieetj!(ans)_anf", "chào,tạm-biệt!(án)_àn"),
    ("banfsr", "banfsr"),
]

# A doubled key: the first one hides, the second one shows.
ESCAPED = [
    ("ass aff arr axx ajj azz", "as af ar ax aj az"),
    ("aaa eee ooo ddd", "aa ee oo dd"),
    ("ww aww uww tww bww", "w aw uw tw bw"),
    ("ASS DDD WW Ass", "AS DD W As"),
    # the keys right after an escape are literal
    ("asss assf wwas", "ass asf was"),
    ("chafff ddang dddang", "chaff đang ddang"),
    # a third "d" escapes, wherever it stands
    ("dadd ddad dangdd DADD ditdjd ditdd dadddang", "dad dad dangd DAD dịtd ditd dâddng"),
    # a third "a", "e" or "o" escapes, wherever it stands
    ("tamaa hongoo bietjee TAMAA", "tama hongo biẹte TAMA"),
    ("dataa tamaaf tamasa oofo", "data tamaf táma òo"),
    # a doubled tone key is a letter, so a stop coda does not limit it
    ("catff CATFF bieetff catrr catxx", "catf CATF biêtf catr catx"),
    ("wass wwass", "ưas wass"),
]

LITERAL = [
    "0 1 9 10 99 100 1990 2024 2026 3.14 12/05/2025 +84 912 345 678",
    "mp3 mp4 abc1 x86 s3 es6 css3 w3c ass1 user123 iso8601",
    "www www.example.com/user https://example.com/v2?id=123&t=9#s4",
    "xa ra sa sau trang ngang rau xanh so no la ta me",
    "add odd baba dada banana gaga logo code area dead died daddad",
    "dataf matax tatar ngoao khoeo",
    # a stop coda takes no huyền; no "đ" unless the word starts with "d"
    "ditfd dacrd adad bidd 2dad",
    "bieets1 biets sachf matr muow truo z zz jz asfs",
    "muow wow hwow",
    "Viêt đôcs chơf",
    "Tiếng Việt đã có dấu sẵn, không đổi: năm 2025, phòng 302.",
]

# Common English words. Some are also valid input: see the README.
ENGLISH = {
    "is": "í", "as": "á", "of": "ò", "if": "ì", "or": "ỏ", "us": "ú", "has": "há", "was": "ứa",
    "his": "hí", "this": "thí", "see": "sê", "too": "tô", "new": "new", "now": "nơ", "how": "hơ",
    "law": "law", "saw": "saw", "own": "ơn", "down": "dơn", "for": "for", "off": "of",
    "book": "book", "look": "look", "good": "good", "food": "food", "moon": "môn", "soon": "sôn",
    "need": "need", "keep": "kêp", "been": "bên", "free": "free", "tree": "trê", "three": "three",
    "door": "dổ", "six": "sĩ", "mix": "mĩ", "box": "bõ", "tax": "tã", "fix": "fix", "test": "tét",
    "best": "bét", "rest": "rét", "just": "just", "user": "user", "there": "thể", "these": "thế",
    "with": "with", "what": "what", "when": "when", "who": "who", "will": "will", "want": "want",
    "work": "work", "word": "word", "world": "world", "window": "window", "show": "show",
    "pass": "pas", "miss": "mis", "less": "les", "boss": "bos", "class": "class", "kiss": "kis",
    "error": "error", "arrow": "arrow", "the": "the", "that": "that", "text": "text", "next": "next",
    "did": "đi", "dad": "đa", "dud": "đu", "dead": "dead", "died": "died", "dodge": "dodge",
    "daddy": "dady", "added": "added", "David": "David", "dread": "dread",
    "data": "dât", "nana": "nân", "mama": "mâm", "papa": "pâp", "tata": "tât", "meme": "mêm",
    "photo": "phôt", "moto": "môt", "mono": "môn", "dodo": "đô", "here": "hể", "sense": "sến",
    "banana": "banana", "logo": "logo", "home": "home", "note": "note",
    "hello": "hello", "about": "about", "from": "from", "your": "your", "can": "can", "are": "are",
}

LIVE = BRIEF[:2] + [("ddang ass AAA", "đang as AA")]

BOUNDARIES = [
    ("as中", "á中"),
    ("as²b", "á²b"),
    ("中as_b", "中á_b"),
    ("cafe\u0301as", "cafe\u0301as"),
    ("as\u0301", "as\u0301"),
    ("b\u0301as", "b\u0301as"),
    ("as2", "as2"),
    # "ww" keeps the same runs as every other rule
    ("éww", "éww"),
    ("wwé", "wwé"),
    ("www\u0301", "www\u0301"),
    ("A2WW/CHAOF", "A2WW/CHÀO"),
    ("ww3c", "ww3c"),
    ("ww中", "w中"),
]

UNCONVERTED = [
    "AVATAR Toyota WAVE To. Yo, fi fl ff ffi 1/2 2024 11:00 (A) -> <=",
    "Tiếng Việt đã có dấu sẵn: phở, bún chả, Đà Nẵng.",
    "AV9 Toy Tay mp3 T0 V8 P2P trong Wong1 www.Wave.To",
    "b\u0301as x\u0302 To\u0323s",  # combining marks
]
