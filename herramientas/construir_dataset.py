"""Construye el dataset histórico del Quini 6 a partir de la descarga cruda.

Entradas:
  raw_q6r.jsonl   una línea JSON por sorteo, de quini-6-resultados.com.ar:
                  [nro, "DD-MM-AAAA", title, {modalidad: "NN - NN ..."}, extra_txt, [[seccion, aciertos, ganadores, premio], ...]]
  oficial.json    (opcional) {"<etiqueta>": {"ok": bool, "txt": "..."}} del visor oficial de extractos
Salidas en outdir:
  quini6_sorteos_largo.csv, quini6_historico.csv, quini6_premios.csv,
  calidad_dataset.md, verificacion_oficial.csv, MANIFIESTO.json
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

MODS = ["tradicional", "la_segunda", "revancha", "siempre_sale"]
SECCION_A_MOD = {
    "SORTEO TRADICIONAL": "tradicional",
    "LA SEGUNDA DEL QUINI 6": "la_segunda",
    "LA SEGUNDA DEL QUINI 6 REVANCHA": "revancha",
    "EL QUINI QUE SIEMPRE SALE": "siempre_sale",
    "QUINI 6 POZO EXTRA": "premio_extra",
}
BASE_URL = "https://www.quini-6-resultados.com.ar/quini6/sorteo-{n}-del-dia-{f}.htm"
DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]


def parse_nums(s: str) -> list[int] | None:
    toks = re.findall(r"\d+", s or "")
    return [int(t) for t in toks] if toks else None


def parse_money(s: str) -> float | None:
    s = (s or "").replace("$", "").strip()
    if not s:
        return None
    # formato argentino: miles con punto, decimales con coma
    if not re.fullmatch(r"\d{1,3}(\.\d{3})*(,\d+)?|\d+(,\d+)?", s):
        return None  # mal formado en la fuente: se informa, no se adivina
    return float(s.replace(".", "").replace(",", "."))


def validate_draw(nums: list[int] | None) -> list[str]:
    errs = []
    if nums is None:
        return ["sin números"]
    if len(nums) != 6:
        errs.append(f"{len(nums)} números")
    if len(set(nums)) != len(nums):
        errs.append("números repetidos")
    if any(n < 0 or n > 45 for n in nums):
        errs.append("fuera de 00-45")
    return errs


def main(raw_path: str, outdir: str, oficial_path: str | None = None, extraido_en: str = ""):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    raw_bytes = Path(raw_path).read_bytes()
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    records = [
        json.loads(line)
        for line in raw_bytes.decode("utf-8").splitlines()
        if line.strip().startswith("[")
    ]

    largo, premios, issues = [], [], []
    by_n = {}
    for nro, fecha_s, title, mods, _extra_txt, prem in records:
        d = datetime.strptime(fecha_s, "%d-%m-%Y").date()
        url = BASE_URL.format(n=nro, f=fecha_s)
        by_n[nro] = {"fecha": d, "mods": {}}
        # coherencia título vs URL
        m = re.search(r"Sorteo:\s*(\d+)\s+del\s+\w+\s+(\d{1,2})-(\d{1,2})-(\d{4})", title or "")
        if (
            not m
            or int(m.group(1)) != nro
            or date(int(m.group(4)), int(m.group(3)), int(m.group(2))) != d
        ):
            issues.append((nro, fecha_s, "-", "título de la página no coincide con número/fecha"))
        for mod in MODS:
            raw = mods.get(mod)
            if raw is None:
                continue
            nums = parse_nums(raw)
            errs = validate_draw(nums)
            if errs:
                issues.append((nro, fecha_s, mod, "; ".join(errs) + f" [{raw}]"))
                continue
            orden_fuente = "ordenado" if nums == sorted(nums) else "no_ordenado"
            by_n[nro]["mods"][mod] = sorted(nums)
            largo.append(
                {
                    "concurso": nro,
                    "fecha": d.isoformat(),
                    "dia_semana": DIAS[d.weekday()],
                    "modalidad": mod,
                    **{f"n{i + 1}": v for i, v in enumerate(sorted(nums))},
                    "orden_en_fuente": orden_fuente,
                    "fuente": "quini-6-resultados.com.ar",
                    "url": url,
                    "extraido_en": extraido_en,
                }
            )
        for sec, aciertos, ganadores, premio in prem:
            mod = SECCION_A_MOD.get(sec.strip().upper())
            monto = parse_money(premio)
            if monto is None and premio.strip():
                issues.append(
                    (
                        nro,
                        fecha_s,
                        mod or sec,
                        f"importe de premio mal formado en la fuente: '{premio}'",
                    )
                )
            vac = ganadores.strip().lower().startswith("vac")
            premios.append(
                {
                    "concurso": nro,
                    "fecha": d.isoformat(),
                    "modalidad": mod or sec,
                    "aciertos": aciertos.strip(),
                    "ganadores": 0
                    if vac
                    else (int(ganadores) if ganadores.strip().isdigit() else ""),
                    "vacante": vac,
                    "importe_texto": premio.strip(),
                    "importe": "" if monto is None else monto,
                    "fuente": "quini-6-resultados.com.ar",
                    "url": url,
                }
            )

    nros = sorted(by_n)
    # correlatividad y calendario
    faltan = [n for n in range(nros[0], nros[-1] + 1) if n not in by_n]
    fechas_dup = [f for f, c in Counter(v["fecha"] for v in by_n.values()).items() if c > 1]
    no_monot = [
        n for a, n in zip(nros, nros[1:], strict=False) if by_n[n]["fecha"] <= by_n[a]["fecha"]
    ]
    fuera_dia = [(n, by_n[n]["fecha"]) for n in nros if by_n[n]["fecha"].weekday() not in (2, 6)]
    combos = Counter((m, tuple(v)) for n in nros for m, v in by_n[n]["mods"].items())
    repetidas = [(m, c, k) for (m, c), k in combos.items() if k > 1]
    cobertura = {m: [n for n in nros if m in by_n[n]["mods"]] for m in MODS}

    # Verificación contra el extracto oficial (texto "n;trad;seg;rev;ss;extra18;g5|p5|g4|p4")
    verif, verif_prem = [], []
    if oficial_path and Path(oficial_path).exists():
        prem_idx = {(p["concurso"], p["modalidad"], p["aciertos"]): p for p in premios}
        for line in Path(oficial_path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            parts = line.strip().split(";")
            n = int(parts[0])
            for mod, raw in zip(MODS, parts[1:5], strict=False):
                of_nums = sorted(int(x) for x in raw.split("-")) if raw != "NA" else None
                ag = by_n.get(n, {}).get("mods", {}).get(mod)
                verif.append(
                    {
                        "concurso": n,
                        "modalidad": mod,
                        "oficial": of_nums,
                        "agregador": ag,
                        "coincide": of_nums is not None and of_nums == ag,
                    }
                )
            g5, p5, g4, p4 = parts[6].split("|")
            for ac, g, p in (("5", g5, p5), ("4", g4, p4)):
                ag = prem_idx.get((n, "tradicional", ac), {})
                og = int(g.replace(".", ""))
                op = parse_money(p)
                verif_prem.append(
                    {
                        "concurso": n,
                        "categoria": f"tradicional {ac} aciertos",
                        "ganadores_oficial": og,
                        "ganadores_agregador": ag.get("ganadores"),
                        "premio_oficial": op,
                        "premio_agregador": ag.get("importe"),
                        "coincide": og == ag.get("ganadores") and op == ag.get("importe"),
                    }
                )

    # Escritura
    cols_l = [
        "concurso",
        "fecha",
        "dia_semana",
        "modalidad",
        "n1",
        "n2",
        "n3",
        "n4",
        "n5",
        "n6",
        "orden_en_fuente",
        "fuente",
        "url",
        "extraido_en",
    ]
    with open(out / "quini6_sorteos_largo.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols_l)
        w.writeheader()
        w.writerows(sorted(largo, key=lambda r: (r["concurso"], MODS.index(r["modalidad"]))))
    with open(out / "quini6_premios.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(premios[0].keys()))
        w.writeheader()
        w.writerows(premios)
    # Formato ancho compatible con el proyecto: solo sorteos con las 4 modalidades
    completos = [n for n in nros if all(m in by_n[n]["mods"] for m in MODS)]
    with open(out / "quini6_historico.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["fecha", "tradicional", "la_segunda", "revancha", "siempre_sale", "concurso"])
        for n in completos:
            w.writerow(
                [by_n[n]["fecha"].isoformat()]
                + ["-".join(f"{x:02d}" for x in by_n[n]["mods"][m]) for m in MODS]
                + [n]
            )
    # Subconjunto reciente para pruebas rápidas del backtest (es lento con el histórico completo)
    with open(out / "quini6_historico_ultimos300.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["fecha", "tradicional", "la_segunda", "revancha", "siempre_sale", "concurso"])
        for n in completos[-300:]:
            w.writerow(
                [by_n[n]["fecha"].isoformat()]
                + ["-".join(f"{x:02d}" for x in by_n[n]["mods"][m]) for m in MODS]
                + [n]
            )
    if verif:
        with open(out / "verificacion_oficial.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(
                f, fieldnames=["concurso", "modalidad", "oficial", "agregador", "coincide"]
            )
            w.writeheader()
            for r in verif:
                w.writerow(
                    {
                        **r,
                        "oficial": "-".join(f"{x:02d}" for x in r["oficial"])
                        if r["oficial"]
                        else "",
                        "agregador": "-".join(f"{x:02d}" for x in r["agregador"])
                        if r["agregador"]
                        else "",
                    }
                )

    if verif_prem:
        with open(out / "verificacion_oficial_premios.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(verif_prem[0].keys()))
            w.writeheader()
            w.writerows(verif_prem)

    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.csv"))}
    manifest = {
        "generado_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "extraido_en": extraido_en,
        "fuente": "https://www.quini-6-resultados.com.ar",
        "crudo_sha256": raw_sha,
        "archivos_sha256": hashes,
        "concursos": [nros[0], nros[-1]],
        "n_concursos": len(nros),
    }
    (out / "MANIFIESTO.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Reporte
    L = []
    L.append("# Calidad del dataset Quini 6\n")
    L.append(
        f"- Fuente: quini-6-resultados.com.ar (una página por concurso), extraído {extraido_en}"
    )
    L.append(
        f"- Concursos: {nros[0]} a {nros[-1]} ({len(nros)} descargados; {len(faltan)} faltantes en el rango)"
    )
    L.append(f"- Fechas: {by_n[nros[0]]['fecha']} a {by_n[nros[-1]]['fecha']}")
    L.append(
        f"- Concursos con las 4 modalidades: {len(completos)} (desde el {completos[0] if completos else '-'})"
    )
    for m in MODS:
        c = cobertura[m]
        L.append(
            f"- {m}: {len(c)} extracciones"
            + (f", desde el concurso {c[0]} ({by_n[c[0]]['fecha']})" if c else "")
        )
    L.append(f"- Hash SHA-256 de la descarga cruda: `{raw_sha}`\n")
    L.append("## Controles\n")
    L.append("| Control | Resultado |\n| --- | --- |")
    L.append(
        f"| Concursos faltantes en el rango | {len(faltan)}{': ' + ', '.join(map(str, faltan[:30])) if faltan else ''} |"
    )
    L.append(f"| Fechas duplicadas | {len(fechas_dup)} |")
    L.append(
        f"| Fecha no creciente con el número | {len(no_monot)}{': ' + ', '.join(map(str, no_monot[:20])) if no_monot else ''} |"
    )
    L.append(f"| Sorteos fuera de miércoles/domingo | {len(fuera_dia)} |")
    L.append(
        f"| Extracciones inválidas (≠6, repetidos, fuera de rango) | {sum(1 for i in issues if i[2] in MODS and 'importe' not in i[3])} |"
    )
    L.append(f"| Combinaciones idénticas repetidas en una modalidad | {len(repetidas)} |")
    L.append(
        f"| Importes de premio mal formados en la fuente | {sum(1 for i in issues if 'importe' in i[3])} |"
    )
    if verif:
        ok = sum(r["coincide"] for r in verif)
        L.append(
            f"| Números que coinciden con el extracto oficial | {ok}/{len(verif)} extracciones |"
        )
        okp = sum(r["coincide"] for r in verif_prem)
        L.append(
            f"| Premios de Tradicional (4 y 5 aciertos) que coinciden con el oficial | {okp}/{len(verif_prem)} |"
        )
    L.append("")
    if fuera_dia:
        L.append("## Sorteos fuera de miércoles/domingo\n")
        L.append(
            ", ".join(f"{n} ({d.isoformat()} {DIAS[d.weekday()]})" for n, d in fuera_dia[:200])
            + "\n"
        )
    if issues:
        L.append("## Observaciones por concurso\n")
        L.append("| Concurso | Fecha | Modalidad | Detalle |\n| --- | --- | --- | --- |")
        for i in issues[:500]:
            L.append("| " + " | ".join(map(str, i)) + " |")
    if verif and not all(r["coincide"] for r in verif):
        L.append("\n## Diferencias con el extracto oficial\n")
        for r in verif:
            if not r["coincide"]:
                L.append(
                    f"- {r['concurso']} {r['modalidad']}: oficial={r['oficial']} agregador={r['agregador']}"
                )
    if verif_prem and not all(r["coincide"] for r in verif_prem):
        L.append("\n## Diferencias de premios con el extracto oficial\n")
        L.append(
            "| Concurso | Categoría | Ganadores oficial | Ganadores agregador | Premio oficial | Premio agregador |\n| --- | --- | --- | --- | --- | --- |"
        )
        for r in verif_prem:
            if not r["coincide"]:
                L.append(
                    f"| {r['concurso']} | {r['categoria']} | {r['ganadores_oficial']} | {r['ganadores_agregador']} | {r['premio_oficial']} | {r['premio_agregador']} |"
                )
    (out / "calidad_dataset.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:20]))


if __name__ == "__main__":
    main(
        sys.argv[1],
        sys.argv[2],
        sys.argv[3] if len(sys.argv) > 3 else None,
        sys.argv[4] if len(sys.argv) > 4 else "",
    )
