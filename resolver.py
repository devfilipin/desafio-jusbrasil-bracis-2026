import re
import sqlite3
import unicodedata
from collections import defaultdict

OCR_TRANS = str.maketrans({"O":"0", "o":"0", "I":"1", "l":"1", "L":"1", "S":"5", "s":"5", "G":"6", "g":"9"})
OCR_D = r"[0-9OoIlLSsGg]"
SEP = r"(?:[\s.\-]+)"
NOISY_CNJ = rf"(?<![A-Za-z0-9]){OCR_D}{{1,7}}\s*-\s*{OCR_D}{{2}}[\s.\-]*{OCR_D}{{4}}[\s.\-]*{OCR_D}[\s.\-]*{OCR_D}{{2}}[\s.\-]*{OCR_D}{{4}}(?![A-Za-z0-9])"
NOISY_SIMPLE = rf"(?<![A-Za-z0-9])(?:{OCR_D}{{1,3}}{SEP}{OCR_D}{{3}}(?:{SEP}{OCR_D}{{3}})?|{OCR_D}{{4,7}})(?![A-Za-z0-9])"
CNJ_RE = re.compile(NOISY_CNJ)
SIMPLE_RE = re.compile(NOISY_SIMPLE)

SIMPLE_NUM = r"(?:\d{1,3}(?:\.\d{3}){1,2}|\d{1,7})"
CNJ_NUM = r"(?:\d{1,7}\s*-\s*\d{2}\s*\.\s*\d{4}\s*\.\s*\d\s*\.\s*\d{2}\s*\.\s*\d{4})"

CASE_ALIASES = {
    "AGRAVO INTERNO NO AGRAVO EM RECURSO ESPECIAL": "AGINT_ARESP",
    "AGRAVO REGIMENTAL NO AGRAVO EM RECURSO ESPECIAL": "AGRG_ARESP",
    "AGRAVO EM RECURSO ESPECIAL ELEITORAL": "ARESP_EL",
    "AGRAVO EM RECURSO ESPECIAL": "ARESP",
    "RECURSO ORDINARIO EM MANDADO DE SEGURANCA": "RMS",
    "RECURSO EM MANDADO DE SEGURANCA": "RMS",
    "RECURSO EM HABEAS CORPUS": "RHC",
    "RECURSO ESPECIAL ELEITORAL": "RESPE",
    "RECURSO ESPECIAL": "RESP",
    "RECURSO EXTRAORDINARIO": "RE",
    "RECURSO EM SENTIDO ESTRITO": "RSE",
    "AGRAVO DE INSTRUMENTO EM RECURSO DE REVISTA": "AIRR",
    "RECURSO DE REVISTA": "RR",
    "APELACAO CRIMINAL": "APL",
    "APELACAO": "APL",
    "RECLAMACAO": "RCL",
    "HABEAS CORPUS": "HC",
    "AGRAVO INTERNO": "AGINT",
    "AGRAVO INTEMO": "AGINT",  # possível OCR rn -> m
    "AGRAVO REGIMENTAL": "AGR",
    "AGRAVO DE INSTRUMENTO": "AI",
    "MANDADO DE SEGURANCA": "MS",
    "RNANDADO DE SEGURANCA": "MS",  # possível OCR m -> rn
    "SUSPENSAO DE LIMINAR E DE SENTENCA": "SLS",
    "AGRESP": "ARESP", "ARESPEL": "ARESP_EL", "ARESP": "ARESP", "RESP": "RESP", "RHC": "RHC", "HC": "HC", "RMS": "RMS",
    "A RESP": "ARESP", "REC ESP": "RESP", "R ESP": "RESP", "AG INT": "AGINT", "RCL": "RCL", "RSE": "RSE", "APL": "APL", "RESPE": "RESPE", "ARE": "ARE",
    "RE": "RE", "AIRR": "AIRR", "ARR": "ARR", "RR": "RR", "RRAG": "RRAG", "AR": "AR", "SLS": "SLS"
}

COMPACT_ALIASES = {
    "RECURSOESPECIAL": "RESP",
    "RECESP": "RESP",
    "RESP": "RESP",
    "AGRAVOEMRECURSOESPECIAL": "ARESP",
    "ARESP": "ARESP",
    "AGRAVOEMRECURSOESPECIALELEITORAL": "ARESP_EL",
    "ARESPEL": "ARESP_EL",
    "RECURSOEMHABEASCORPUS": "RHC",
    "RHC": "RHC",
    "RECLAMACAO": "RCL",
    "RCL": "RCL",
    "RECURSOEXTRAORDINARIO": "RE",
    "RE": "RE",
    "RECURSOEMMANDADODESEGURANCA": "RMS",
    "RMS": "RMS",
    "RECURSOEMSENTIDOESTRITO": "RSE",
    "RSE": "RSE",
    "APELACAO": "APL",
    "APL": "APL",
}

UF_BY_NAME = {
    "ACRE":"AC","ALAGOAS":"AL","AMAPA":"AP","AMAZONAS":"AM","BAHIA":"BA","CEARA":"CE","DISTRITO FEDERAL":"DF",
    "ESPIRITO SANTO":"ES","GOIAS":"GO","MARANHAO":"MA","MATO GROSSO":"MT","MATO GROSSO DO SUL":"MS","MINAS GERAIS":"MG",
    "PARA":"PA","PARAIBA":"PB","PARANA":"PR","PERNAMBUCO":"PE","PIAUI":"PI","RIO DE JANEIRO":"RJ","RIO GRANDE DO NORTE":"RN",
    "RIO GRANDE DO SUL":"RS","RONDONIA":"RO","RORAIMA":"RR","SANTA CATARINA":"SC","SAO PAULO":"SP","SERGIPE":"SE","TOCANTINS":"TO"
}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).upper()
    return re.sub(r"\s+", " ", s).strip()


def numeric_key(s):
    fixed = (s or "").translate(OCR_TRANS)
    return "".join(c for c in fixed if c.isdigit())


def digits(s):
    return "".join(c for c in (s or "") if c.isdigit())


def case_class(s):
    n = re.sub(r"[^A-Z0-9 ]+", " ", norm(s))
    n = re.sub(r"\s+", " ", n).strip()
    for alias, key in sorted(CASE_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
        # casa palavras/expressões inteiras; evita interpretar "REC ESP" como "RE"
        if re.search(r"(?:^| )" + re.escape(alias) + r"(?: |$)", n):
            return key

    compact = re.sub(r"[^A-Z0-9]", "", norm(s))
    # variantes como R.Esp. / Rec. Esp. / R Esp
    compact = compact.replace("RECESP", "RECESP")
    for alias, key in sorted(COMPACT_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
        if alias in compact:
            return key
    return None


def law_key(s):
    human = norm(s)
    compact = re.sub(r"[^A-Z0-9]", "", human)
    if "13105" in compact or "CODIGO DE PROCESSO CIVIL" in human or re.search(r"\bCPC\b", human): return "CPC"
    if "5452" in compact or "CONSOLIDACAO DAS LEIS DO TRABALHO" in human or re.search(r"\bCLT\b", human): return "CLT"
    if "10406" in compact or "CODIGO CIVIL" in human or re.search(r"\bCC\b", human): return "CC"
    if "8078" in compact or "CODIGO DE DEFESA DO CONSUMIDOR" in human or re.search(r"\bCDC\b", human): return "CDC"
    if "CONSTITUICAO" in compact or re.search(r"\bCF(?:/88)?\b", human): return "CF"
    if "3689" in compact or "CODIGO DE PROCESSO PENAL" in human or re.search(r"\bCPP\b", human): return "CPP"
    if "1001" in compact or "CODIGO PENAL MILITAR" in human or re.search(r"\bCPM\b", human): return "CPM"
    if "4737" in compact or "CODIGO ELEITORAL" in human: return "CE"
    if "COMPLEMENTAR" in human and re.search(r"\b64\b", human): return "LC64"
    m = re.search(r"(?i)Lei\s+(?:Complementar\s+)?n?[º°o.]?\s*([0-9.]+)", s or "")
    if m: return "LEI:" + digits(m.group(1))
    return None


def person(s):
    n = norm(s)
    n = re.sub(r"\b(?:MIN\.?|MINISTRO|MINISTRA|DR\.?|DRA\.?)\b", " ", n)
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]+", " ", n)).strip() or None


def process_phrase(s):
    n = norm(s)
    replacements = [
        (r"\bAGRAVO INTERNO\b|\bAG\.?\s*INT\.?\b", " AGINT "),
        (r"\bAGRAVO REGIMENTAL\b|\bAG\.?\s*RG\.?\b|\bAGR\b", " AGRG "),
        (r"\bEMBARGOS? DE DECLARACAO\b|\bED\.?\s*CL\.?\b", " EDCL "),
        (r"\bRECURSO ESPECIAL\b|\bR\.?\s*ESP\.?\b|\bREC\.?\s*ESP\.?\b|\bRESP\b", " RESP "),
        (r"\bAGRAVO EM RECURSO ESPECIAL\b|\bA\.?\s*RESP\b|\bARESP\b", " ARESP "),
    ]
    for pat, rep in replacements:
        n = re.sub(pat, rep, n)
    n = re.sub(r"\bN[Oº°.]?\b", " ", n)
    return re.sub(r"[^A-Z0-9]+", " ", n).strip()


class CanonicalIndex:
    def __init__(self, db_path):
        self.db_path = str(db_path)
        self.records = []
        self.by_id = {}
        self.by_number = defaultdict(list)
        self.sumulas = []
        self.statutes = []
        self._load()

    def _load(self):
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        rows = con.execute("SELECT documento_id,id,tribunal,ano,relator,natureza,tipo,texto FROM documentos").fetchall()
        con.close()
        for row in rows:
            r = dict(row)
            r["id"] = int(r["id"])
            r.update(numero=None, uf=None, classe=None, artigo=None, diploma=None, sumula_numero=None, vinculante=False, header_phrase=process_phrase(r["texto"][:260]))
            self._parse_record(r)
            self.records.append(r)
            self.by_id[r["id"]] = r
            if r["numero"]: self.by_number[r["numero"]].append(r)
            if r["natureza"] == "sumula": self.sumulas.append(r)
            if r["natureza"] == "dispositivo": self.statutes.append(r)

    def _parse_record(self, r):
        if r["natureza"] == "sumula":
            m = re.search(r"(?i)S[uú]mula\s+(Vinculante\s+)?(?:n[º°o.]?\s*)?(\d+)", r["texto"][:250])
            if m:
                r["sumula_numero"] = int(m.group(2)); r["vinculante"] = bool(m.group(1))
            return
        if r["natureza"] == "dispositivo":
            m = re.match(r"(?is)^Artigo\s+(\d+)[º°o]?\s+(?:da|do)\s+(.+?)(?=\s+Art\.)", r["texto"][:500])
            if m:
                r["artigo"] = str(int(m.group(1))); r["diploma"] = law_key(m.group(2))
            return

        text, tribunal = r["texto"].replace("\r", " "), (r["tribunal"] or "").upper()
        m = None
        if tribunal == "STJ":
            m = re.search(rf"(?is)^(.{{0,170}}?)\bN[º°o.]?\s*({SIMPLE_NUM})\s*(?:[-/]\s*|\(\s*)([A-Z]{{2}})\b", text[:500])
            if m:
                r["numero"], r["uf"], r["classe"] = digits(m.group(2)), m.group(3).upper(), case_class(m.group(1)); return
        if tribunal == "STF":
            m = re.search(rf"(?is)^.{{0,110}}?([A-ZÀ-ÖØ-Ý.() /\-]{{3,100}}?)\s+({SIMPLE_NUM})\s+([A-ZÀ-ÖØ-Ý ]{{4,35}}?)\s+RELATOR", text[:350])
            if m:
                r["numero"], r["uf"], r["classe"] = digits(m.group(2)), UF_BY_NAME.get(norm(m.group(3))), case_class(m.group(1)); return
        if tribunal == "TSE":
            m = re.search(rf"(?is)AC[ÓO]RD[ÃA]O\s+(.{{2,150}}?)\s+N[º°o.]?\s*({CNJ_NUM}|{SIMPLE_NUM})", text[:650])
            if m:
                r["numero"], r["classe"] = digits(m.group(2)), case_class(m.group(1)); return
        if tribunal == "STM":
            m = re.search(rf"(?is)([A-ZÀ-ÖØ-Ý ]{{2,80}}?)\s+N[º°o.]?\s*({CNJ_NUM})(?:\s*/\s*([A-Z]{{2}}))?", text[:750])
            if m:
                r["numero"], r["uf"], r["classe"] = digits(m.group(2)), (m.group(3) or None), case_class(m.group(1)); return
        if tribunal == "TST":
            m = re.search(rf"(?i)\bTST-([A-Z][A-Z-]{{0,35}}?)-({CNJ_NUM})\b", text[:12000])
            if m:
                r["numero"], r["classe"] = digits(m.group(2)), case_class(m.group(1)); return

        matches = list(re.finditer(r"(?<!\d)\d{1,7}\s*-\s*\d{2}\s*\.\s*\d{4}\s*\.\s*\d\s*\.\s*\d{2}\s*\.\s*\d{4}(?!\d)", text))
        if matches:
            best = min(matches, key=lambda x: x.start())
            if best.start() < 2000:
                r["numero"] = digits(best.group(0)); r["classe"] = case_class(text[max(0,best.start()-80):best.start()])


def _explicit_tribunal(raw):
    m = re.search(r"(?i)\b(STF|STJ|TSE|TST|STM)\b", raw)
    return m.group(1).upper() if m else None


def interpret(candidate):
    raw, family = candidate["trecho"], candidate["familia"]
    if family == "tema":
        m = re.search(r"[0-9OoIlLSsGg]{1,3}(?:\.[0-9OoIlLSsGg]{3})*", raw)
        return {"family":"tema", "numero":numeric_key(m.group(0)) if m else None}
    if family == "sumula":
        cleaned = raw.replace("5", "S", 1)
        cleaned = re.sub(r"(?i)S[uú]rnula", "Súmula", cleaned)
        m = re.search(r"(?i)(?:S[uú]mula|S[uú]m\.?)\s+(Vinculante\s+)?(?:n[º°o.]?\s*)?(\d+)", cleaned)
        return {"family":"sumula", "numero":int(m.group(2)) if m else None, "vinculante":bool(m and m.group(1)), "tribunal":"STF" if m and m.group(1) else _explicit_tribunal(raw)}
    if family == "dispositivo":
        m = re.search(r"\b(?i:artigo|art\.?)\s*([0-9OoIlLSsGg]{1,3}(?:\.[0-9OoIlLSsGg]{3})*)", raw)
        return {"family":"dispositivo", "artigo":numeric_key(m.group(1)) if m else None, "diploma":law_key(raw)}
    if family == "incompleta":
        y = re.search(r"\b((?:19|20)\d{2})\b", raw)
        rel = None
        for pat in (r"(?i)relatoria\s+de\s+([^,.;\n]{3,80})", r"(?i)relator(?:a)?\s*[:\-]?\s*(?:Min(?:istro|istra)?\.?\s*)?([^,.;\n]{3,80})"):
            m = re.search(pat, raw)
            if m: rel = person(m.group(1)); break
        return {"family":"incompleta", "tribunal":_explicit_tribunal(raw), "ano":int(y.group(1)) if y else None, "relator":rel}

    m = CNJ_RE.search(raw) or SIMPLE_RE.search(raw)
    numero = numeric_key(m.group(0)) if m else None
    uf = None
    if m:
        mu = re.search(r"(?i)^\s*(?:/\s*|\-\s*|\(\s*)([A-Z]{2})", raw[m.end():])
        if mu: uf = mu.group(1).upper()
    cls = case_class(raw[:m.start()] if m else raw)
    tribunal = _explicit_tribunal(raw)
    if not tribunal:
        if cls in {"RESP","ARESP","RHC","RMS","AGINT_ARESP","AGRG_ARESP"}: tribunal = "STJ"
        elif cls in {"RE","ARE"}: tribunal = "STF"
        elif cls in {"RESPE","ARESP_EL"}: tribunal = "TSE"
    return {"family":"acordao", "numero":numero, "uf":uf, "classe":cls, "tribunal":tribunal, "phrase":process_phrase(raw[:m.start()] if m else raw)}


def _unique_ids(records):
    return sorted({r["id"] for r in records})


def resolve(candidate, index):
    ident = interpret(candidate)
    family = ident["family"]

    if family == "tema":
        return "inventada", None
    if family == "sumula":
        if ident["numero"] is None: return "incompleta", None
        recs = [r for r in index.sumulas if r["sumula_numero"] == ident["numero"]]
        if ident["vinculante"]: recs = [r for r in recs if r["vinculante"]]
        if ident.get("tribunal"): recs = [r for r in recs if r["tribunal"] == ident["tribunal"]]
    elif family == "dispositivo":
        if not ident["artigo"]: return "incompleta", None
        recs = [r for r in index.statutes if r["artigo"] == str(int(ident["artigo"]))]
        if ident.get("diploma"): recs = [r for r in recs if r["diploma"] == ident["diploma"]]
    elif family == "incompleta":
        return "incompleta", None
    else:
        if not ident["numero"]: return "incompleta", None
        recs = list(index.by_number.get(ident["numero"], []))
        if ident.get("tribunal"): recs = [r for r in recs if r["tribunal"] == ident["tribunal"]]
        if ident.get("uf") and recs:
            exact = [r for r in recs if r["uf"] == ident["uf"]]
            known = [r for r in recs if r["uf"]]
            if exact: recs = exact
            elif known: recs = []
        if ident.get("classe") and len(recs) > 1:
            exact = [r for r in recs if r["classe"] == ident["classe"]]
            if exact: recs = exact
        if len(recs) > 1 and ident.get("phrase"):
            phrase = ident["phrase"]
            exact_phrase = [r for r in recs if phrase and phrase in r.get("header_phrase", "")]
            if len(exact_phrase) == 1:
                recs = exact_phrase

    ids = _unique_ids(recs)
    if len(ids) == 1: return "real", ids[0]
    if len(ids) == 0: return "inventada", None
    return "incompleta", None
