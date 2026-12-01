"""Italian text normalisation for the voice: on-screen text keeps figures, the voice reads words.

    5,5%         -> cinque virgola cinque per cento
    +32,4%       -> più trentadue virgola quattro per cento
    2,50%        -> due virgola cinquanta per cento
    49.294       -> quarantanovemiladuecentonovantaquattro
    €1,2 mld     -> uno virgola due miliardi di euro
    $98          -> novantotto dollari
    17 dicembre  -> diciassette dicembre ; 1° -> primo ; 2026 -> duemilaventisei
"""
import re
from num2words import num2words

ABBR = {
    r"\bBCE\b": "Bi Ci E", r"\bUE\b": "Unione europea", r"\bUSA\b": "Stati Uniti", r"\bFed\b": "Fed", r"\bPIL\b": "Pil",
    r"\bIPCA\b": "I Pi Ci A", r"\bNIC\b": "Nic", r"\bOPA\b": "opa", r"\bOPS\b": "o pi esse", r"\bAI\b": "intelligenza artificiale",
    r"\bIA\b": "intelligenza artificiale", r"\bS&P 500\b": "Esse and Pi cinquecento", r"\bFTSE MIB\b": "Futsi Mib",
    r"\bFtse Mib\b": "Futsi Mib", r"\bISM\b": "I esse emme", r"\bPMI\b": "Pi emme i", r"\bCEO\b": "amministratore delegato",
    r"\bWTI\b": "W T I", r"\bBrent\b": "Brent", r"\bNasdaq\b": "Nasdaq", r"\bDow Jones\b": "Dow Jones", r"\bEurostat\b": "Eurostat",
    r"\bIstat\b": "Istat", r"\bt/t\b": "sul trimestre", r"\ba/a\b": "sull'anno", r"\bp\.p\.": "punti percentuali",
}
MULT = {"mld": "miliardi", "miliardi": "miliardi", "mln": "milioni", "milioni": "milioni", "mila": "mila", "bn": "miliardi", "M": "milioni"}


def _int(s):
    return num2words(int(s), lang="it")


def number(raw):
    """Italian figure (dot thousands, comma decimals) to words; decimals read as a number ('2,50' -> due virgola cinquanta)."""
    raw = raw.strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", raw):
        raw = raw.replace(".", "")
    whole, _, dec = raw.partition(",")
    w = _int(whole or "0")
    if dec:
        lead = len(dec) - len(dec.lstrip("0"))
        w += " virgola " + " ".join(["zero"] * lead) + (" " if lead and dec.lstrip("0") else "") + (_int(dec.lstrip("0")) if dec.lstrip("0") else "")
    return w.strip()


def speakable(text):
    t = re.sub(r"<[^>]+>", "", text).replace("’", "'").replace("–", ",").replace("—", ",")
    for k, v in ABBR.items():
        t = re.sub(k, v, t)
    sign = lambda s: {"+": "più ", "-": "meno ", "−": "meno "}.get(s, "")
    num = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?"

    # money with symbol before: €1,2 mld / $98 / € 5
    def money(m):
        cur = "euro" if m.group(1) == "€" else "dollari"
        mult = m.group(3)
        if mult:
            return f"{number(m.group(2))} {MULT[mult]} di {cur}"
        return f"{number(m.group(2))} {cur}"
    def clock(m):
        h, mi = int(m.group(1)), int(m.group(2))
        return _int(str(h)) + ("" if mi == 0 else " e " + _int(str(mi)))
    t = re.sub(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\b(?!\s?%)", clock, t)
    t = re.sub(r"([€$])\s?(" + num + r")(?:\s?(mld|mln|bn|M)\b)?", money, t)
    # amounts followed by the currency word stay words: "2,5 miliardi di euro"
    t = re.sub(r"([+\-−]?)(" + num + r")\s?%", lambda m: f"{sign(m.group(1))}{number(m.group(2))} per cento", t)
    t = re.sub(r"\b1°", "primo", t)
    t = re.sub(r"([+\-−])(" + num + r")\b", lambda m: f"{sign(m.group(1))}{number(m.group(2))}", t)
    t = re.sub(num, lambda m: number(m.group(0)), t)
    t = t.replace(" & ", " e ").replace("&", " e ")
    return re.sub(r"\s+", " ", t).strip()


if __name__ == "__main__":
    for s in ["L'inflazione resta al 5,5%.", "Energia +32,4%, tariffe regolamentate +62,7%.", "Il tasso sui depositi è al 2,50%.",
              "FTSE MIB a 49.294 punti, +0,04%.", "La BCE decide il 17 dicembre 2026.", "Un'OPA da €1,2 mld.", "Il Brent a $98.",
              "Il petrolio ha perso quasi il 21% a novembre.", "Calo dello 0,3% sul mese.", "Il Nasdaq: -3,8% a novembre."]:
        print(s, "->", speakable(s))
