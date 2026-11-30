"""Theme tokens and embedded window icon images."""

APP_ICON_PNG_BASE64 = (
    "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"
    "+zw1mp7m/wPOgoWGSYzUlwAAAABJRU5ErkJggg=="
)

APP_ICON_PNG_16_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAADB0lEQVR42l2TS2icZRSGn/P93/9nJv9kkknGCWmTdkiiRvES"
    "xaioK9GNCxHEW2lV6kp02U1XQRFcCroRUVBbUBE3LkRwJXUjaoKXpoZcSjKJNLfJ5DaZzHzfd1xMs9CzOWf1vIfznlcmUfMW"
    "Et4oXLu74MbO1l3tVEBFEP5bis16zdtiZaM5e/n92tgfk6gRgIv5vRe3demjv1pfdFXDPGAA/R9AkMhTMGXuy7yyn4sGXn93"
    "vfeyXEy37to0S799c/RCUg1zTjBGRUFVRUxbWwMgIgiqIfRGo/al/NetgpyYsEZ6X73Wei+phjmXkwEbaLUFjeB9e7ZRB0E9"
    "IhCRmKqfd9NHn8WPZ98+b+u+NrQV5lQkkoDDaQtU8eroSfsRhM29Ctmkm5Y/wosHjNl219VJfdCAqpFI1HlcaJLYDE+Onydj"
    "U8ZOPsojY88y0n8vh80tHrvjeYb6bsdgQEQCTq2RiKZrUCqUGSk+TDE/RKYj5Ynx1zBisDbmgdGnKXWP0tc1SKn7NJ1pjp3l"
    "GlEkGCGi5Q/pLwxz28BDpNluGs0DspkurE3wvr3Z8MA4zjfoiFNynT2EEDAGjNcW2STPzPIVfvj9YxZvTNGT3sLc6s8cNGrY"
    "KGH/sMaPVy+RxJ2s1RaprM+QxBnAYW86jNcWm3srrO0usnu4wY3teY6adXKdPVTWr7K6Pct0/D0bOxVq9RXuzN1KwLcBIIBg"
    "TUJsEv5eucLE6DPcP/wUgUDTNVjbXeL6+p9YiREbE9Tjg8dG2SOh7lSCoCgheNKOEr/Mf0smySMiTC18RzYptL9TDQQFUIm8"
    "2GyUXy1EZdFW0Ehi/DEkKfLTzFcokCZFgnpAiCRG1YVictrmkp4VuVBauKfud3/9cu+5uOrnnUhkFAUFYyIAQvA3LyWoutBr"
    "R+yZ/s9dxnRPtMNUqp7d138+nGp8klbdIoigeBAB9LihBPqSMhNdLx/k9OSb71QGP5XjOF84MTue9+VzDXZOOZqC8RgJYBQB"
    "fPCYKJBListrbuHSB0sPTk+i5l8OpmTR5K7m1AAAAABJRU5ErkJggg=="
)

APP_ICON_PNG_32_BASE64 = (
    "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"
    "Cwp9x0DKc6YoAAAAAElFTkSuQmCC"
)

APP_ICON_PNGS_BASE64 = (
    (16, APP_ICON_PNG_16_BASE64),
    (32, APP_ICON_PNG_32_BASE64),
    (64, APP_ICON_PNG_BASE64),
)

UI_FONT = "Segoe UI"

CODE_FONT = "Consolas"

THEMES = {
    "dark": {
        "canvas": "#080511",
        "surface": "#15141C",
        "elevated": "#211F2A",
        "entry": "#0D0B14",
        "border": "#393542",
        "border_hover": "#776D86",
        "text": "#F4F0EA",
        "muted": "#B4A9C8",
        "subtle": "#7E7395",
        "accent": "#6F00FF",
        "accent_hover": "#8129D9",
        "selection": "#40384D",
        "scroll_thumb": "#3B3744",
        "scroll_hover": "#686174",
    },
    "light": {
        "canvas": "#F8F7FA",
        "surface": "#FFFFFF",
        "elevated": "#F1EFF7",
        "entry": "#FFFFFF",
        "border": "#E5E0EE",
        "border_hover": "#9A67E8",
        "text": "#16141D",
        "muted": "#6B6478",
        "subtle": "#958DA3",
        "accent": "#6F00FF",
        "accent_hover": "#8129D9",
        "selection": "#DDD0F3",
        "scroll_thumb": "#D5CEE0",
        "scroll_hover": "#B4A9C8",
    },
}

MOON_ICON_PNGS_BASE64 = {
    THEMES["dark"]["text"]: (
        "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABU0lEQVR4nKRTW07CUBCdaftjAon9EOOXdSWWlchO"
        "gJUAK6GuxOuXET+qgcQf2vGcC9WibW3CTdp7O49zTmfmBnLmitocn/lLUkiY8jyIR8u2uKApcfexWRQaPonKAs+D"
        "dKwTgG3+lvpEkxSfGW1mOu8NoGprbC60YgxmR9swvsp6AVA2dyZfxDfuaO5MPgGA7ImZzatkK+0ZW9ILYJdvJtwj"
        "KZeV43hOKmX/K8CqSfdnKqKybf46+53ouwXi6KBeneJNYx1kGF/PkIzi6nT3vrlHyIqxIiW6pdODUv/aOwyN7CVK"
        "8OnqTHUQdCYlEfpVud33CQz0ZIPL0VhaFhWSxBNquAZO9gPAQmLy+N9klY4FMs5Lipbf6YmDFccUAmTVBOLvh4bs"
        "CmJ0zCHTvxKDiR4K5ChRSnk0sUQDvWVHvN1kXl0wbfvXIginCEzIJsfCNin7AgAA///8JnQPAAAABklEQVQDACBh"
        "r9z5v1ueAAAAAElFTkSuQmCC"
    ),
    THEMES["light"]["text"]: (
        "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABi0lEQVR4nKRT3VHCQBDevcQZY4YBR2B4ED07oITQ"
        "AXaQErQCoBKhAksgdkAHHuBDBB6QwbyY5Nw9CIJDnMy4D/eze9+3e9/tCfin2XmBRkPKJEk8Xi8Ws0FhAgamX0k3"
        "jRMfaa8BAppyCcQRuHrtEfCVlt4OCBboPvxhRwQp4IhSKnFmtZFm9oXLt6AQQf2q+WQcBA5DZcBZFcUqQPBp6Gdg"
        "QJxQFbIQQa3W9M3GFoN9gNcIMqsszyweXLfcIsU77/PpYxbYbFYr96KCRPLA82f0ERwC+bUcp9RBs2H1SUBhW3f7"
        "K+ysXr3pkRpdowfC0NJapSA89nF82we2rSBOAOJY0u6IYL6c9oiEsATQwInAyAtmUviTqak5y2I5a0OOcdkmCSWk"
        "ZhuRK7Cy4IVbnhDbyfse6rKJ1so5Lz0jQoue/H5PEEXrseuUJS07rlu5PEVihGMwdaoA3Q7n0zH+PpDGqQ/b+you"
        "UQt4QY0StL41vUJ+8vWzD4Z5d+UPpakPONuOjJtryKIenv0GAAD//2c8ZfEAAAAGSURBVAMAKSSoLXcdD3IAAAAA"
        "SUVORK5CYII="
    ),
}
