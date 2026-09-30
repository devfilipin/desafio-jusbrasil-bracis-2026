import re

# Nível 2: mantém o texto original intacto e tolera ruído apenas na extração.
OCR_D = r"[0-9OoIlLSsGg]"
SEP = r"(?:[\s.\-]+)"
# CNJ com pontuação normal, faltando ou parcialmente corrompida após o hífen principal.
NOISY_CNJ = rf"(?<![A-Za-z0-9]){OCR_D}{{1,7}}\s*-\s*{OCR_D}{{2}}[\s.\-]*{OCR_D}{{4}}[\s.\-]*{OCR_D}[\s.\-]*{OCR_D}{{2}}[\s.\-]*{OCR_D}{{4}}(?![A-Za-z0-9])"
# 1.821.663 / 1 821 663 / 33.-474 / 6G.838 / 1741784
NOISY_SIMPLE = rf"(?<![A-Za-z0-9])(?:{OCR_D}{{1,3}}{SEP}{OCR_D}{{3}}(?:{SEP}{OCR_D}{{3}})?|{OCR_D}{{4,7}})(?![A-Za-z0-9])"

CNJ_RE = re.compile(NOISY_CNJ)
SIMPLE_NUMBER_RE = re.compile(NOISY_SIMPLE)
UF_SUFFIX_RE = re.compile(r"(?i)\s*(?:/\s*|\-\s*|\(\s*)([A-Z]{2})(?:\s*\))?")

# Abreviações têm fronteira explícita para não achar RE dentro de REPresentado/REferência.
ABBR = (
    r"ED\.?\s*cl\.?|ED|Ag\.?\s*Int\.?|Ag\.?\s*Rg\.?|AgR|"
    r"Ag\.?\s*REsp|AgREsp|A\.?\s*REsp|AREspEl|AREsp|R\.?\s*Esp\.?|Rec\.?\s*Esp\.?|REsp|"
    r"RHC|HC|RMS|Rcl|RSE|APL|REspe|AI|ARR|AIRR|RR|RRAg|AR|SLS|RE|ARE|R-Rp"
)

CASE_CUE = re.compile(
    rf"(?ix)(?:"
    r"processo\s+n[º°o.]?|autos\s+n[º°o.]?|reclama[çc][aã]o|recl\.?|recurso\s+especial(?:\s+eleitoral)?|"
    r"agravo(?:\s+interno|\s+regimental|\s+de\s+instrumento|\s+em\s+recurso\s+especial(?:\s+eleitoral)?)?|"
    r"recurso\s+em\s+habeas\s+corpus|habeas\s+corpus|recurso\s+em\s+(?:m|rn)andado\s+de\s+seguran[çc]a|"
    r"recurso\s+ordin[aá]rio(?:\s+em\s+(?:m|rn)andado\s+de\s+seguran[çc]a)?|recurso\s+extraordin[aá]rio|"
    r"apela[çc][aã]o(?:\s+criminal)?|recurso\s+em\s+sentido\s+estrito|recurso\s+de\s+revista|"
    r"(?:m|rn)andado\s+de\s+seguran[çc]a|suspens[aã]o\s+de\s+liminar\s+e\s+de\s+senten[çc]a|"
    rf"(?<![A-Za-z0-9])(?:{ABBR})(?![A-Za-z0-9])|"
    r"TST\s*[- ]\s*[A-Za-z -]+"
    r")"
)

SUMULA_RE = re.compile(
    r"(?ix)\b(?:(?:S|5)[uú](?:m|rn)ula|S[uú]m\.?)\s+(?:Vinculante\s+)?(?:n[º°o.]?\s*)?\d+(?:\s*(?:do|da|/|-)?\s*(?:STF|STJ|TSE|TST|STM))?\b"
)

STATUTE_RE = re.compile(
    r"(?sx)\b(?i:artigo|art\.?)\s*[0-9OoIlLSsGg]{1,3}(?:\.[0-9OoIlLSsGg]{3})*[º°o]?"
    r"[\s\S]{0,90}?"
    r"(?:CPC(?:/\d{4})?|C[oó]digo\s+de\s+Processo\s+Civil|CLT|Consolida[çc][aã]o\s+das\s+Leis\s+do\s+Trabalho|"
    r"C[oó]digo\s+Civil|\bCC\b|C[oó]digo\s+de\s+Defesa\s+do\s+Consumidor|\bCDC\b|"
    r"Constitui[çc][aã]o(?:\s+Fed\w*ral|\s+da\s+Rep[uú]blica)?|CF(?:/88)?|"
    r"C[oó]digo\s+de\s+Processo\s+Penal|\bCPP\b|C[oó]digo\s+Penal\s+Militar|\bCPM\b|"
    r"C[oó]digo\s+Eleitoral|Lei\s+Complementar\s+n?[º°o.]?\s*\d+(?:/\d{4})?|"
    r"Lei\s+n?[º°o.]?\s*\d{1,3}(?:\.\d{3})*(?:/\d{2,4})?)"
)

# Referências sem número, mas com tribunal/ano/relator. Padrões separados evitam
# começar num "acórdão recorrido" anterior à citação verdadeira.
INCOMPLETE_PATTERNS = [
    re.compile(
        r"(?ix)\b(?:julgado|precedente|ac[oó]rd[aã]o)\s+do\s+(?:STF|STJ|TSE|TST|STM)"
        r"[^.;:]{0,45}?\b(?:19|20)\d{2}\b[^.;:]{0,55}?"
        r"(?:pela\s+|sob\s+|da\s+)?relatoria\s+d[ec]\s+(?:Min(?:istro|istra)?\.?\s*)?[^,;:.]{2,90}"
    ),
    re.compile(
        r"(?ix)\b(?:Reclama[çc][aã]o|Agravo\s+em\s+Recurso\s+Especial|Recurso\s+em\s+Habeas\s+Corpus|"
        r"Rcl|REsp|AgREsp|AREsp|RHC|RMS|RE|ARE|APL|RSE)"
        r"(?:\s+do\s+(?:STF|STJ|TSE|TST|STM))?\s*,?\s*(?:de|em)\s+(?:19|20)\d{2}\s*,?\s*"
        r"(?:Rel\.?|Relator(?:a)?)\s*(?:Min(?:istro|istra)?\.?\s*)?[^,;:.]{2,90}"
    ),
]

TEMA_RE = re.compile(
    r"(?ix)\bT[eêe]m[aã]\s+(?:n[º°o.]?\s*)?[0-9OoIlLSsGg]{1,3}(?:\.[0-9OoIlLSsGg]{3})*\s+da\s+repercuss[aã]o\s+geral\b"
)


def _header_end(text):
    m = re.search(r"\n\s*\n", text[:1200])
    return m.end() if m else min(450, len(text))


def _own_process_in_header(text, start, end):
    if start >= max(_header_end(text), 400):
        return False
    raw = text[start:end]
    if re.match(r"(?ix)^\s*(?:processo|autos)\s*(?:n[º°o.]?\s*)?", raw):
        return True
    before = text[max(0, start - 120):start]
    return bool(re.search(r"(?ix)\b(?:processo|autos|n[úu]mero\s+dos\s+autos|proc\.)\b[^\n]{0,90}$", before))


def _expand_case(text, num_start, num_end):
    left = max(0, num_start - 210)
    before = text[left:num_start]

    blank = list(re.finditer(r"\n\s*\n", before))
    if blank:
        cut = blank[-1].end()
        left += cut
        before = before[cut:]

    cues = list(CASE_CUE.finditer(before))
    if not cues:
        return None

    cue = cues[-1]
    gap = before[cue.end():]
    if len(gap) > 75:
        return None
    start = left + cue.start()

    # Se houver "Processo nº TST- ..." imediatamente antes da cadeia processual,
    # isso faz parte da citação (quando não é o processo do próprio cabeçalho).
    broader = text[max(left, start - 90):start]
    pm_process = re.search(r"(?ix)(?:processo|autos)\s+n[º°o.]?\s*(?:TST\s*[- ]\s*)?[A-Za-z. -]{0,55}$", broader)
    if pm_process:
        start = max(left, start - 90) + pm_process.start()
    else:
        prefix_window_start = max(left, start - 125)
        prefix = text[prefix_window_start:start]
        pm = re.search(
            r"(?ix)(?:(?:primeiro|segundo|terceiro|quarto|quinto)\s+)?"
            r"(?:(?:embargos?\s+de\s+declara[çc][aã]o|ED\.?\s*cl\.?|ED|agravo\s+interno|Ag\.?\s*Int\.?|"
            r"agravo\s+regimental|Ag\.?\s*Rg\.?|AgR|AG\.?\s*REG\.?)\s*(?:no|na|nos|nas|em|-)\s*)+$",
            prefix,
        )
        if pm:
            start = prefix_window_start + pm.start()

    end = num_end
    suffix = UF_SUFFIX_RE.match(text[end:end + 24])
    if suffix:
        end += suffix.end()
    return start, end



def _tighten_case_span(text, start, end):
    """Remove obvious prose accidentally captured around a process citation.

    Keeps composite procedural prefixes, but trims leading connective prose and
    trailing clauses after the identifier/UF. This is format-driven, not tied
    to any document or gold example.
    """
    raw = text[start:end]
    # Trailing comma/semicolon/colon starts prose after the citation.
    m = re.search(r"[,;:](?=\s|$)", raw)
    if m:
        end = start + m.start()
        raw = text[start:end]

    # If expansion started before the actual procedural cue, keep the nearest
    # cue that still contains the identifier.
    cues = list(CASE_CUE.finditer(raw))
    if cues:
        # Prefer the earliest cue in the last compact citation chain. A large
        # prose prefix is not part of the citation.
        last = cues[-1]
        prefix = raw[:last.start()]
        if len(prefix) > 35 and ("\n" in prefix or "." in prefix or "," in prefix):
            start += last.start()
    return start, end

def _dedupe(items):
    priority = {"sumula": 5, "dispositivo": 5, "tema": 4, "acordao": 3, "incompleta": 1}
    items = sorted(items, key=lambda x: (x["inicio"], -(x["fim"] - x["inicio"]), -priority[x["familia"]]))
    out = []
    for item in items:
        keep = True
        for i, old in enumerate(out):
            inter = max(0, min(item["fim"], old["fim"]) - max(item["inicio"], old["inicio"]))
            if not inter:
                continue
            smaller = min(item["fim"] - item["inicio"], old["fim"] - old["inicio"])
            if smaller and inter / smaller >= 0.85:
                p_new, p_old = priority[item["familia"]], priority[old["familia"]]
                if p_new > p_old or (p_new == p_old and item["fim"] - item["inicio"] > old["fim"] - old["inicio"]):
                    out[i] = item
                keep = False
                break
        if keep:
            out.append(item)
    return sorted(out, key=lambda x: (x["inicio"], x["fim"]))


def extract_candidates(text):
    out = []

    def add(m, familia):
        out.append({"inicio": m.start(), "fim": m.end(), "trecho": text[m.start():m.end()], "familia": familia})

    for m in SUMULA_RE.finditer(text):
        add(m, "sumula")
    for m in STATUTE_RE.finditer(text):
        add(m, "dispositivo")
    for m in TEMA_RE.finditer(text):
        add(m, "tema")

    numbers = list(CNJ_RE.finditer(text)) + list(SIMPLE_NUMBER_RE.finditer(text))
    numbers.sort(key=lambda m: (m.start(), -(m.end() - m.start())))
    used = []
    for m in numbers:
        if any(m.start() >= a and m.end() <= b for a, b in used):
            continue
        token = m.group(0).strip()
        clean = token.translate(str.maketrans({"O":"0","o":"0","I":"1","l":"1","L":"1","S":"5","s":"5","G":"6","g":"9"}))
        clean_digits = "".join(c for c in clean if c.isdigit())
        if len(clean_digits) == 4 and clean_digits.isdigit() and 1900 <= int(clean_digits) <= 2099:
            continue
        used.append((m.start(), m.end()))
        span = _expand_case(text, m.start(), m.end())
        if not span:
            continue
        start, end = _tighten_case_span(text, *span)
        if _own_process_in_header(text, start, end):
            continue
        out.append({"inicio": start, "fim": end, "trecho": text[start:end], "familia": "acordao"})

    for pattern in INCOMPLETE_PATTERNS:
        for m in pattern.finditer(text):
            raw = m.group(0).rstrip()
            out.append({"inicio": m.start(), "fim": m.start() + len(raw), "trecho": raw, "familia": "incompleta"})

    return _dedupe(out)
