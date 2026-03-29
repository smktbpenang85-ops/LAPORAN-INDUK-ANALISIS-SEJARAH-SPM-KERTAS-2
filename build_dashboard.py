from __future__ import annotations

import html
import json
import re
import statistics
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PAPERS_DIR = DATA_DIR / "papers"
HTML_OUT = BASE_DIR / "dashboard.html"
JSON_OUT = DATA_DIR / "analysis.json"

ROOT_FOLDER_ID = "1bhTY21N5bGPQn-cR4cdsspdxvKCEqkBw"
ROOT_URL = f"https://drive.google.com/drive/folders/{ROOT_FOLDER_ID}?usp=sharing"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123 Safari/537.36"


CHAPTERS = [
    {"id": "F4-B1", "short": "T4 Bab 1", "title": "Warisan Negara Bangsa", "keywords": ["kesultanan melayu melaka", "pembesar empat lipatan", "hukum kanun melaka", "undang-undang laut melaka", "alam melayu", "negara bangsa", "wilayah pengaruh", "lambang kebesaran"]},
    {"id": "F4-B2", "short": "T4 Bab 2", "title": "Kebangkitan Nasionalisme", "keywords": ["nasionalisme", "gerakan islah", "kaum muda", "kaum tua", "kesatuan melayu muda", "pan-islamisme", "ibrahim yaakob", "kesedaran nasional"]},
    {"id": "F4-B3", "short": "T4 Bab 3", "title": "Konflik Dunia dan Pendudukan Jepun di Negara Kita", "keywords": ["perang dunia", "pendudukan jepun", "tentera jepun", "force 136", "mppa ja", "gerila anti-jepun", "kempetai"]},
    {"id": "F4-B4", "short": "T4 Bab 4", "title": "Era Peralihan Kuasa British di Negara Kita", "keywords": ["malayan union", "harold macmichael", "british military administration", "bma", "putera-amcja", "perlembagaan rakyat"]},
    {"id": "F4-B5", "short": "T4 Bab 5", "title": "Persekutuan Tanah Melayu 1948", "keywords": ["persekutuan tanah melayu 1948", "jawatankuasa kerja", "perjanjian persekutuan tanah melayu 1948", "majlis raja-raja"]},
    {"id": "F4-B6", "short": "T4 Bab 6", "title": "Ancaman Komunis dan Perisytiharan Darurat", "keywords": ["komunis", "darurat", "parti komunis malaya", "pkm", "rancangan briggs", "kampung baru", "min yuen", "templer"]},
    {"id": "F4-B7", "short": "T4 Bab 7", "title": "Usaha ke Arah Kemerdekaan", "keywords": ["sistem ahli", "communities liaison committee", "clc", "pakatan murni", "rombongan merdeka", "rundingan kemerdekaan"]},
    {"id": "F4-B8", "short": "T4 Bab 8", "title": "Pilihan Raya", "keywords": ["pilihan raya", "kabinet pertama", "majlis perundangan persekutuan", "parti perikatan", "pilihan raya umum 1955"]},
    {"id": "F4-B9", "short": "T4 Bab 9", "title": "Perlembagaan Persekutuan Tanah Melayu 1957", "keywords": ["suruhanjaya reid", "perjanjian persekutuan tanah melayu 1957", "unsur tradisi", "kedudukan istimewa orang melayu", "kewarganegaraan", "bahasa melayu"]},
    {"id": "F4-B10", "short": "T4 Bab 10", "title": "Pemasyhuran Kemerdekaan", "keywords": ["pemasyhuran kemerdekaan", "stadium merdeka", "laungan merdeka", "detik pemasyhuran", "pengertian kemerdekaan"]},
    {"id": "F5-B1", "short": "T5 Bab 1", "title": "Kedaulatan Negara", "keywords": ["kedaulatan negara", "kedaulatan", "supremasi undang-undang", "keutuhan wilayah", "kesetiaan rakyat"]},
    {"id": "F5-B2", "short": "T5 Bab 2", "title": "Perlembagaan Persekutuan", "keywords": ["perlembagaan persekutuan", "kebebasan asasi", "pindaan perlembagaan", "parlimen", "mahkamah atasan"]},
    {"id": "F5-B3", "short": "T5 Bab 3", "title": "Raja Berperlembagaan dan Demokrasi Berparlimen", "keywords": ["raja berperlembagaan", "demokrasi berparlimen", "yang di-pertuan agong", "dewan rakyat", "dewan negara", "jemaah menteri"]},
    {"id": "F5-B4", "short": "T5 Bab 4", "title": "Sistem Persekutuan", "keywords": ["sistem persekutuan", "pembahagian kuasa", "senarai persekutuan", "senarai negeri", "senarai bersama", "kerajaan tempatan"]},
    {"id": "F5-B5", "short": "T5 Bab 5", "title": "Pembentukan Malaysia", "keywords": ["pembentukan malaysia", "suruhanjaya cobbold", "jawatankuasa antara kerajaan", "jppk", "brunei", "sabahan", "sarawak", "singapura", "1963"]},
    {"id": "F5-B6", "short": "T5 Bab 6", "title": "Cabaran Selepas Pembentukan Malaysia", "keywords": ["konfrontasi", "pemisahan singapura", "cabaran selepas pembentukan malaysia", "ancaman komunis di sarawak", "keselamatan sempadan"]},
    {"id": "F5-B7", "short": "T5 Bab 7", "title": "Membina Kesejahteraan Negara", "keywords": ["perpaduan negara", "rukun negara", "dasar pendidikan kebangsaan", "bahasa kebangsaan", "integrasi nasional", "sukan sebagai alat perpaduan"]},
    {"id": "F5-B8", "short": "T5 Bab 8", "title": "Membina Kemakmuran Negara", "keywords": ["dasar ekonomi baru", "deb", "dasar pembangunan nasional", "kemiskinan", "penyusunan semula masyarakat", "wawasan 2020"]},
    {"id": "F5-B9", "short": "T5 Bab 9", "title": "Dasar Luar Malaysia", "keywords": ["dasar luar malaysia", "asean", "komanwel", "oic", "pertubuhan bangsa-bangsa bersatu", "zopfan", "nam", "antartika"]},
]

CHAPTER_MAP = {chapter["id"]: chapter for chapter in CHAPTERS}


@dataclass
class FileItem:
    file_id: str
    parent_id: str
    name: str
    mime: str
    size: int | None
    state: str


def ensure_dirs() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    PAPERS_DIR.mkdir(exist_ok=True)


def fetch_text(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8", errors="ignore")


def download_file(file_id: str, destination: Path) -> None:
    request = urllib.request.Request(
        f"https://drive.google.com/uc?export=download&id={urllib.parse.quote(file_id)}",
        headers={"User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        destination.write_bytes(response.read())


def parse_folder_items(folder_html: str) -> list[dict]:
    text = html.unescape(folder_html)
    pattern = re.compile(
        r'\\x5b\\x22(?P<file_id>[A-Za-z0-9_-]{20,})\\x22,'
        r'\\x5b\\x22(?P<parent_id>[A-Za-z0-9_-]{20,})\\x22\\x5d,'
        r'\\x22(?P<name>.*?)\\x22,'
        r'\\x22(?P<mime>.*?)\\x22,'
        r'.*?,.*?,.*?,.*?,.*?,.*?,.*?,.*?,'
        r'(?P<size>null|\\d+),',
        re.S,
    )
    items = []
    seen = set()
    for match in pattern.finditer(text):
        file_id = match.group("file_id")
        name = bytes(match.group("name"), "utf-8").decode("unicode_escape")
        key = (file_id, name)
        if key in seen:
            continue
        seen.add(key)
        items.append(
            {
                "file_id": file_id,
                "parent_id": match.group("parent_id"),
                "name": name,
                "mime": match.group("mime").replace("\\/", "/"),
                "size": None if match.group("size") == "null" else int(match.group("size")),
            }
        )
    return items


def parse_root_states(folder_html: str) -> list[dict]:
    rows = []
    for item in parse_folder_items(folder_html):
        if item["mime"] == "application/vnd.google-apps.folder" and item["name"].endswith("2025"):
            rows.append({"name": item["name"], "folder_id": item["file_id"]})
    return sorted(rows, key=lambda row: row["name"])


def normalize_text(text: str) -> str:
    text = text.lower().replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return text


def extract_questions(text: str) -> list[dict]:
    cleaned = re.sub(r"\n{2,}", "\n\n", text.replace("\r", "\n"))
    matches = list(re.finditer(r"(?m)^\s*(\d{1,2})\.\s+", cleaned))
    questions = []
    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(cleaned)
        questions.append({"number": int(match.group(1)), "text": cleaned[start:end].strip()})
    return questions


def classify_question(question_text: str) -> dict:
    normalized = normalize_text(question_text)
    ranked = []
    for chapter in CHAPTERS:
        hits = [keyword for keyword in chapter["keywords"] if keyword in normalized]
        if hits:
            score = len(hits) + sum(min(len(keyword), 24) / 24 for keyword in hits)
            ranked.append((score, chapter, hits))
    if not ranked:
        return {"chapter_id": "UNMAPPED", "chapter_short": "Belum dipadan", "chapter_title": "Belum dipadan", "confidence": 0.0, "matched_keywords": []}
    ranked.sort(key=lambda row: row[0], reverse=True)
    best_score, chapter, hits = ranked[0]
    second = ranked[1][0] if len(ranked) > 1 else 0.0
    confidence = min(0.98, 0.55 + (best_score - second) * 0.12 + min(best_score, 3) * 0.07)
    return {"chapter_id": chapter["id"], "chapter_short": chapter["short"], "chapter_title": chapter["title"], "confidence": round(confidence, 2), "matched_keywords": hits[:6]}


def section_weight(number: int) -> float:
    if number <= 4:
        return 1.0
    if number <= 8:
        return 1.35
    return 1.7


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def build_html(dataset: dict) -> str:
    payload = json.dumps(dataset, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="ms">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Dashboard Analisis SPM Sejarah 2025</title>
  <style>
    :root {{
      --bg: #f3efe4;
      --panel: #fffaf1;
      --ink: #1f2933;
      --muted: #5f6c7b;
      --accent: #a63d40;
      --accent2: #264653;
      --accent3: #f4a261;
      --line: #ddcfbb;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: Georgia, "Times New Roman", serif; color: var(--ink); background: radial-gradient(circle at top left, rgba(244,162,97,.28), transparent 28%), radial-gradient(circle at top right, rgba(38,70,83,.18), transparent 22%), linear-gradient(180deg, #f8f4ea 0%, var(--bg) 100%); }}
    .wrap {{ width: min(1280px, calc(100% - 32px)); margin: 24px auto 48px; }}
    .hero, .panel {{ border: 1px solid var(--line); border-radius: 22px; background: var(--panel); box-shadow: 0 14px 38px rgba(73, 52, 28, .08); }}
    .hero {{ padding: 28px; background: linear-gradient(135deg, rgba(255,250,241,.98), rgba(249,239,221,.9)); }}
    .panel {{ padding: 20px; }}
    h1, h2 {{ margin: 0; }}
    h1 {{ font-size: clamp(2rem, 4vw, 3.4rem); line-height: 1.02; }}
    h2 {{ font-size: 1.2rem; }}
    .subtitle {{ margin-top: 12px; max-width: 900px; color: var(--muted); line-height: 1.6; }}
    .meta {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-top: 22px; }}
    .metric {{ border: 1px solid var(--line); background: rgba(255,255,255,.75); border-radius: 18px; padding: 16px; }}
    .metric strong {{ display: block; font-size: 1.8rem; color: var(--accent); }}
    .metric span {{ color: var(--muted); font-size: .95rem; }}
    .grid {{ display: grid; grid-template-columns: 1.15fr .85fr; gap: 18px; margin-top: 18px; }}
    .stack {{ display: grid; gap: 18px; }}
    .prediction-list, .finding-list, .evidence-list, .chart {{ display: grid; gap: 12px; margin-top: 14px; }}
    .prediction, .finding, .evidence {{ border: 1px solid var(--line); border-radius: 16px; background: rgba(255,255,255,.78); padding: 14px; }}
    .prediction {{ border-left: 5px solid var(--accent); }}
    .score {{ float: right; color: var(--accent2); font-weight: 700; }}
    small {{ display: block; color: var(--muted); margin-top: 6px; line-height: 1.45; }}
    .bar {{ display: grid; grid-template-columns: minmax(170px, 240px) 1fr 52px; gap: 10px; align-items: center; font-size: .95rem; }}
    .track {{ height: 16px; border-radius: 999px; background: #eadfce; overflow: hidden; }}
    .fill {{ height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--accent2), var(--accent3)); }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 14px; font-size: .92rem; }}
    th, td {{ padding: 10px 8px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }}
    th {{ color: var(--muted); font-size: .82rem; text-transform: uppercase; letter-spacing: .05em; }}
    .heatmap-wrap {{ overflow: auto; margin-top: 14px; border-radius: 16px; border: 1px solid var(--line); }}
    .heatmap td:nth-child(n+2), .heatmap th:nth-child(n+2) {{ text-align: center; }}
    .badge {{ display: inline-block; padding: 4px 8px; border-radius: 999px; background: #efe5d3; color: var(--accent2); font-size: .8rem; margin-right: 6px; margin-top: 6px; }}
    .footnote {{ margin-top: 14px; color: var(--muted); font-size: .9rem; line-height: 1.55; }}
    @media (max-width: 980px) {{ .grid {{ grid-template-columns: 1fr; }} .bar {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <div class="wrap">
    <section class="hero">
      <h1>Dashboard Analisis SPM Sejarah 2025</h1>
      <p class="subtitle">Berdasarkan folder Google Drive yang anda beri, dashboard ini menganalisis <strong>Kertas 2 PDF</strong> mengikut negeri/kumpulan untuk mengesan bab yang paling kerap muncul dan paling luas liputannya. Jika sesetengah PDF hanya berupa imbasan tanpa OCR, negeri tersebut ditandakan sebagai liputan terhad dan tidak dipaksa masuk ke dalam statistik ramalan.</p>
      <div class="meta" id="metrics"></div>
    </section>
    <div class="grid">
      <div class="stack">
        <section class="panel"><h2>Jangkaan Bab Berpotensi Tinggi 2026</h2><div class="prediction-list" id="predictions"></div></section>
        <section class="panel"><h2>Bab Paling Kerap Muncul</h2><div class="chart" id="bars"></div></section>
        <section class="panel"><h2>Matriks Negeri x Bab</h2><div class="heatmap-wrap"><table class="heatmap" id="heatmap"></table></div><p class="footnote">Nombor menunjukkan berapa kali bab itu dikesan dalam set negeri tersebut.</p></section>
      </div>
      <div class="stack">
        <section class="panel"><h2>Dapatan Utama</h2><div class="finding-list" id="findings"></div></section>
        <section class="panel"><h2>Sampel Bukti Soalan</h2><div class="evidence-list" id="evidence"></div></section>
        <section class="panel"><h2>Ringkasan Bab</h2><table id="chapter-table"></table></section>
      </div>
    </div>
  </div>
  <script>
    const data = {payload};
    const fmt = new Intl.NumberFormat('ms-MY');
    const pct = (v) => `${{Math.round(v * 100)}}%`;
    document.getElementById('metrics').innerHTML = [
      ['Negeri / kumpulan', data.summary.total_states],
      ['Set Kertas 2 ditemui', data.summary.total_papers],
      ['Set berjaya diekstrak teks', data.summary.text_extractable_papers],
      ['Soalan dipadankan', data.summary.mapped_questions],
      ['Kadar padanan', pct(data.summary.mapping_rate)]
    ].map(([label, value]) => `<div class="metric"><strong>${{fmt.format(value)}}</strong><span>${{label}}</span></div>`).join('');
    document.getElementById('predictions').innerHTML = data.predictions.map((row, i) => `
      <div class="prediction">
        <div><strong>#${{i + 1}} ${{row.short}} - ${{row.title}}</strong><span class="score">${{row.score}}</span></div>
        <small>Muncul ${{row.occurrences}} kali dalam ${{row.state_coverage}} negeri/kumpulan dan ${{row.paper_coverage}} set. Bahagian berat tinggi: ${{row.high_section_hits}} kali.</small>
      </div>`).join('');
    const maxWeight = Math.max(...data.chapter_summary.map(r => r.weighted_occurrences), 1);
    document.getElementById('bars').innerHTML = data.chapter_summary.slice(0, 10).map(row => `
      <div class="bar">
        <div>${{row.short}}<br><span style="color:var(--muted)">${{row.title}}</span></div>
        <div class="track"><div class="fill" style="width:${{(row.weighted_occurrences / maxWeight) * 100}}%"></div></div>
        <div>${{row.weighted_occurrences.toFixed(1)}}</div>
      </div>`).join('');
    const topHeat = data.chapter_summary.slice(0, 8);
    document.getElementById('heatmap').innerHTML = `<tr><th>Negeri</th>${{topHeat.map(ch => `<th>${{ch.short}}</th>`).join('')}}</tr>` + data.state_matrix.map(row => `
      <tr><td>${{row.state}}</td>${{topHeat.map(ch => {{
        const value = row.counts[ch.id] || 0;
        const alpha = Math.min(0.9, value / 6);
        return `<td style="background: rgba(166,61,64,${{alpha}}); color:${{value ? 'white' : '#5f6c7b'}}">${{value || ''}}</td>`;
      }}).join('')}}</tr>`).join('');
    document.getElementById('findings').innerHTML = data.findings.map(item => `<div class="finding"><strong>${{item.title}}</strong><small>${{item.body}}</small></div>`).join('');
    document.getElementById('evidence').innerHTML = data.evidence.map(item => `<div class="evidence"><strong>${{item.chapter}}</strong><small>${{item.state}} | ${{item.paper}} | Soalan ${{item.question_number}}</small><small>${{item.snippet}}</small><div>${{item.keywords.map(k => `<span class="badge">${{k}}</span>`).join('')}}</div></div>`).join('');
    document.getElementById('chapter-table').innerHTML = `<tr><th>Bab</th><th>Kekerapan</th><th>Negeri</th><th>Set</th><th>Skor</th></tr>` + data.chapter_summary.map(row => `<tr><td><strong>${{row.short}}</strong><br>${{row.title}}</td><td>${{row.occurrences}}</td><td>${{row.state_coverage}}</td><td>${{row.paper_coverage}}</td><td>${{row.score}}</td></tr>`).join('');
  </script>
</body>
</html>"""


def main() -> None:
    ensure_dirs()
    states = parse_root_states(fetch_text(ROOT_URL))
    papers: list[FileItem] = []

    for state in states:
        state_name = state["name"].replace(" 2025", "")
        folder_html = fetch_text(f"https://drive.google.com/drive/folders/{state['folder_id']}?usp=sharing")
        for item in parse_folder_items(folder_html):
            upper = item["name"].upper()
            if item["mime"] == "application/pdf" and "KERTAS 2" in upper and "SKEMA" not in upper:
                papers.append(FileItem(item["file_id"], item["parent_id"], item["name"], item["mime"], item["size"], state_name))

    papers.sort(key=lambda row: (row.state, row.name))
    chapter_occurrences = Counter()
    chapter_weighted = Counter()
    chapter_states = defaultdict(set)
    chapter_papers = defaultdict(set)
    chapter_high_hits = Counter()
    state_matrix = defaultdict(Counter)
    evidence_map = defaultdict(list)
    analyzed_questions = []
    mapped = 0
    total_questions = 0
    text_extractable_papers = 0
    scan_only_papers = []

    for paper in papers:
        filename = slugify(f"{paper.state}-{paper.name}") + ".pdf"
        pdf_path = PAPERS_DIR / filename
        if not pdf_path.exists() or pdf_path.stat().st_size == 0:
            download_file(paper.file_id, pdf_path)
        try:
            reader = PdfReader(str(pdf_path))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            continue
        questions = extract_questions(text)
        text_quality = len(re.sub(r"\s+", "", text))
        if text_quality > 200 and questions:
            text_extractable_papers += 1
        else:
            scan_only_papers.append({"state": paper.state, "paper": paper.name})
            continue
        total_questions += len(questions)
        for question in questions:
            match = classify_question(question["text"])
            if match["chapter_id"] == "UNMAPPED":
                continue
            mapped += 1
            chapter_id = match["chapter_id"]
            weight = section_weight(question["number"])
            chapter_occurrences[chapter_id] += 1
            chapter_weighted[chapter_id] += weight
            chapter_states[chapter_id].add(paper.state)
            chapter_papers[chapter_id].add(paper.name)
            state_matrix[paper.state][chapter_id] += 1
            if question["number"] >= 9:
                chapter_high_hits[chapter_id] += 1
            snippet = re.sub(r"\s+", " ", question["text"]).strip()
            evidence_map[chapter_id].append({"state": paper.state, "paper": paper.name, "question_number": question["number"], "snippet": snippet[:280] + ("..." if len(snippet) > 280 else ""), "keywords": match["matched_keywords"], "confidence": match["confidence"]})
            analyzed_questions.append({"state": paper.state, "paper": paper.name, "question_number": question["number"], "chapter_id": chapter_id, "chapter_short": match["chapter_short"], "chapter_title": match["chapter_title"], "confidence": match["confidence"], "keywords": match["matched_keywords"], "weight": weight})

    chapter_summary = []
    for chapter in CHAPTERS:
        cid = chapter["id"]
        score = round(chapter_weighted[cid] * 0.5 + len(chapter_states[cid]) * 1.8 + len(chapter_papers[cid]) * 0.35 + chapter_high_hits[cid] * 1.4, 1)
        chapter_summary.append({"id": cid, "short": chapter["short"], "title": chapter["title"], "occurrences": chapter_occurrences[cid], "state_coverage": len(chapter_states[cid]), "paper_coverage": len(chapter_papers[cid]), "weighted_occurrences": round(chapter_weighted[cid], 2), "high_section_hits": chapter_high_hits[cid], "score": score})
    chapter_summary.sort(key=lambda row: row["score"], reverse=True)

    findings = []
    if chapter_summary:
        top = chapter_summary[0]
        findings.append({"title": f"{top['short']} paling dominan", "body": f"{top['title']} muncul {top['occurrences']} kali dan dikesan merentasi {top['state_coverage']} negeri/kumpulan. Ini menjadikannya calon kuat untuk fokus ulang kaji 2026."})
        form5 = next((row for row in chapter_summary if row["id"].startswith("F5") and row["occurrences"] > 0), None)
        if form5:
            findings.append({"title": "Tingkatan 5 masih sangat aktif", "body": f"{form5['short']} - {form5['title']} mengekalkan liputan {form5['state_coverage']} negeri/kumpulan, jadi bab Tingkatan 5 tidak boleh diketepikan walaupun banyak set mengulang bab Tingkatan 4."})
        spreads = [row["state_coverage"] for row in chapter_summary if row["occurrences"] > 0]
        if spreads:
            findings.append({"title": "Liputan negeri penting untuk beza bab panas", "body": f"Median liputan negeri bagi bab yang muncul ialah {statistics.median(spreads):.0f}. Bab yang melepasi median ini lebih sesuai dijadikan keutamaan jangkaan berbanding bab yang hanya muncul terpencil."})
    if scan_only_papers:
        blocked_states = sorted({row["state"] for row in scan_only_papers})
        findings.append({"title": "Sebahagian negeri masih liputan terhad", "body": f"{len(scan_only_papers)} set daripada {len(blocked_states)} negeri/kumpulan hanya tersedia sebagai PDF imbasan tanpa teks OCR yang boleh diekstrak secara tempatan. Statistik ramalan semasa lebih kuat untuk negeri yang mempunyai PDF berteks, manakala negeri berikut memerlukan semakan manual/OCR jika anda mahu liputan penuh: {', '.join(blocked_states)}."})

    evidence = []
    for chapter in chapter_summary[:4]:
        for item in sorted(evidence_map[chapter["id"]], key=lambda row: (-row["confidence"], row["state"]))[:2]:
            evidence.append({"chapter": f"{chapter['short']} - {chapter['title']}", **item})

    dataset = {
        "generated_from": ROOT_URL,
        "summary": {
            "total_states": len(states),
            "total_papers": len(papers),
            "text_extractable_papers": text_extractable_papers,
            "scan_only_papers": len(scan_only_papers),
            "total_questions_extracted": total_questions,
            "mapped_questions": mapped,
            "mapping_rate": 0 if total_questions == 0 else mapped / total_questions,
        },
        "predictions": chapter_summary[:6],
        "chapter_summary": chapter_summary,
        "state_matrix": [{"state": state["name"].replace(" 2025", ""), "counts": dict(state_matrix[state["name"].replace(" 2025", "")])} for state in states],
        "findings": findings,
        "evidence": evidence,
        "scan_only": scan_only_papers,
        "questions": analyzed_questions,
    }

    JSON_OUT.write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8")
    HTML_OUT.write_text(build_html(dataset), encoding="utf-8")
    print(f"States found: {len(states)}")
    print(f"Papers analyzed: {len(papers)}")
    print(f"Mapped questions: {mapped}")
    print(f"Dashboard: {HTML_OUT}")


if __name__ == "__main__":
    main()
