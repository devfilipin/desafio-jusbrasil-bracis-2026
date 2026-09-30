import argparse
import csv
from pathlib import Path

from extractor import extract_candidates
from resolver import CanonicalIndex, resolve


def process_text(text: str, index: CanonicalIndex):
    citacoes = []
    for c in extract_candidates(text):
        classificacao, id_canonico = resolve(c, index)
        citacoes.append({
            "inicio": c["inicio"],
            "fim": c["fim"],
            "classificacao": classificacao,
            "id_canonico": id_canonico,
        })
    return citacoes


def encode_citations(citacoes):
    partes = []
    for c in citacoes:
        id_canonico = str(c["id_canonico"]) if c["id_canonico"] is not None else "-"
        # A solução não usa confiança; "-" significa ausência desse campo opcional.
        partes.append(
            f'{int(c["inicio"])},{int(c["fim"])},{c["classificacao"]},{id_canonico},-'
        )
    return "|".join(partes) if partes else "-"


def main():
    parser = argparse.ArgumentParser(
        description="Caça-Alucinações BRACIS 2026: TXT + base canônica -> submission.csv"
    )
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output-file", required=True, type=Path)
    args = parser.parse_args()

    if not args.database.is_file():
        raise SystemExit(f"Banco não encontrado: {args.database}")
    if not args.input_dir.is_dir():
        raise SystemExit(f"Pasta de TXT não encontrada: {args.input_dir}")

    txt_files = sorted(args.input_dir.glob("*.txt"))
    if not txt_files:
        raise SystemExit(f"Nenhum .txt encontrado em: {args.input_dir}")

    args.output_file.parent.mkdir(parents=True, exist_ok=True)
    index = CanonicalIndex(args.database)

    rows = []
    for txt in txt_files:
        text = txt.read_text(encoding="utf-8")
        citacoes = process_text(text, index)
        rows.append((txt.stem, encode_citations(citacoes)))
        print(f"{txt.name}: {len(citacoes)} citações")

    with args.output_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["documento_id", "citacoes"])
        writer.writerows(rows)

    print(f"Saída: {args.output_file} ({len(rows)} documentos)")


if __name__ == "__main__":
    main()
