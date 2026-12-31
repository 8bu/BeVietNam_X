"""Pinned (typed, rendered) pairs, used by the reference, shaping and browser tests."""

BRIEF = [
    ("Xin chao2 tam5 biet65", "Xin chào tạm biệt"),
    ("Xin cha2o ta5m bie65t", "Xin chào tạm biệt"),
    ("Xin cha2o ta5m bie56t", "Xin chào tạm biệt"),
    ("XIN CHAO2 TAM5 BIE65T", "XIN CHÀO TẠM BIỆT"),
]

CONVERTED = BRIEF + [
    ("VIE65T Vie65t", "VIỆT Việt"),
    ("d9ang dang9 D9ANG d9 D9", "đang đang ĐANG đ Đ"),
    # traditional tone placement
    ("hoa2 thuy1 khoe3 hoan2 thuo73", "hòa thúy khỏe hoàn thuở"),
    ("mua2 mua72 chia1 ngoai2 khuya1 khuyu3 ngoeo2 quy2 qua3 huyt1", "mùa mừa chía ngoài khuýa khuỷu ngoèo quỳ quả huýt"),
    ("gi2 gin2 gia2 gi2a giet61 gieng61 giu74 giuong72", "gì gìn già già giết giếng giữ giường"),
    ("qu1a quo61c quo73 quyen62", "quá quốc quở quyền"),
    ("truong72 tru7o7ng2 tru7ong2 ruou75 ru7ou5 uoi7 cuu71 ua7", "trường trường trường rượu rượu ươi cứu ưa"),
    ("nghie6ng a8n D9a81k La81k Ka5n", "nghiêng ăn Đắk Lắk Kạn"),
    ("a6 a8 a61 o6i", "â ă ấ ôi"),
    # 0 removes the tone
    ("a10 toa1n0 a610 ca2p0 ca1p0", "a toan â cap cap"),
    # a boundary is anything but a letter or a key digit
    ("cha2o,ta5m-bie65t!(an1)_an2 a1.a2", "chào,tạm-biệt!(án)_àn á.à"),
    # "uo7" with no coda, in real words only; the key of "ư" may come early
    ("huo7 khuo7 thuo7 quo7", "huơ khuơ thuơ quơ"),
    ("Thu7o3 nho3, thu7o73 THU7O3 nu7oc1 nuo7c1", "Thuở nhỏ, thuở THUỞ nước nước"),
    # a tone key after "0" applies
    ("ban102 ban10203 ban1020 bat201 toa1n02", "bàn bản ban bát toàn"),
    ("a1010102 D9a10ng2 a10101010101010101010102 a1010101010101010101010", "à Đàng à a"),
    # accepted: some codes are also valid input
    ("A4 A10", "Ã A"),
]

# A doubled key: the first one hides, the second one shows.
ESCAPED = [
    ("cat22 CAT33 biet644", "cat2 CAT3 biêt4"),  # the digit is a letter: no stop-coda limit
    ("a11 d99 a66 A44", "a1 d9 a6 A4"),
    ("A110 A111 an11 ban88", "A10 A11 an1 ban8"),
    ("thuo77 truong77 truong722", "thuo7 truong7 trương2"),
    ("a611 a166 d9e66 dang99 tu7ong77", "â1 á6 đe6 dang9 tưong7"),
    ("bat11 viet655", "bat1 viêt5"),
    # in the middle of a word
    ("cha22o d99ang D99ANG vie66t", "cha2o d9ang D9ANG vie6t"),
    ("ban11g a11y thu77o nu77oc1 qu11a", "ban1g a1y thu7o nu7óc qu1a"),
    ("d99a22 cha222o a22n6 ban1022", "d9a2 cha22o â2n ban2"),
    ("vu1771oc05", "vu71ọc"),
]

LITERAL = [
    "0 1 9 10 99 100 1990 2000 2024 2026 3.14 1,000,000 12/05/2025 +84 912 345 678",
    "mp3 mp4 abc1 H2O B52 R2D2 4K 5G 3D V8 win11 x11 sha256 utf8 i18n k8s log4j S3 M16",
    "1a2 9d 6a 2nd 3rd 100m 5km 20kg",
    "Hello world, the quick brown fox. Python3 es2015 iPhone12 ipv6 base64 covid19",
    "https://example.com/v2/page?id=123&t=9#s4 user123@mail.com ~/.local/x86_64 #ff0099",
    "!@#$%^&*()_+-={}[]|;':\",./<>? 1! a! 6?",
    # invalid combinations
    "biet2 bat3 sach4 a12 a68 a86 bin6 ban8a a0 a100 a00 a1a2 an1b c1ha c6a a7 e8 o8 d8 x9 9x",
    "mua7a7 a6n6 u7a7 ou7 qua7 quo7ng d9a9 da9d9 aa6 b1 ng2 kc1 q1 qa1 ce1 ge1 ngi2 gha1",
    "a1122b mp33 X11 A100 A1000",
    "A11000000000B A11" + "0" * 40 + "B a11" + "2" * 30 + "x",
    "muo7 muo73 tru7o uo7 nuo7 thu7o7ng1x mu7o",
    "ban12 ban100 ban120 bat102 a11n0 a11n2 cha22o1",
    "Viê5t đo5c chơ2",
    "café1 naïve2 über3 à1 đa6 ê1 ß1a a1é",
    "Tiếng Việt đã có dấu sẵn, không đổi: năm 2025, phòng 302.",
]

LIVE = BRIEF[:2] + [("d9ang a11 A110", "đang a1 A10")]

BOUNDARIES = [
    ("a1中", "á中"),
    ("a1²b", "á²b"),
    ("中a1_b", "中á_b"),
    ("cafe\u0301a1", "cafe\u0301a1"),
    ("a1\u0301", "a1\u0301"),
    ("b\u0301a1", "b\u0301a1"),
]

UNCONVERTED = [
    "AVATAR Toyota WAVE To. Yo, fi fl ff ffi 1/2 2024 11:00 (A) -> <=",
    "Tiếng Việt đã có dấu sẵn: phở, bún chả, Đà Nẵng.",
    "To1y AV9 Ta0o a1122b mp3 T0 V8 P2P biet2 A11000000000B",  # runs with keys that stay literal
    "b\u0301a1 x\u0302 To\u03231",  # combining marks
]
