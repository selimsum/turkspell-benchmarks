# -*- coding: utf-8 -*-
"""Extended Corpora Compiler for Turkspell Benchmarks.

Builds domain-specific corpora:
1. data/corpora/news_corpus.txt - Turkish news corpus (media, economy, politics, sports)
2. data/corpora/wiki_corpus.txt - Turkish Wikipedia corpus (encyclopedic, science, history, geography)
"""
import csv
import io
import json
import re
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.resolve()
CORPORA_DIR = BASE_DIR / "data" / "corpora"
NEWS_CORPUS_PATH = CORPORA_DIR / "news_corpus.txt"
WIKI_CORPUS_PATH = CORPORA_DIR / "wiki_corpus.txt"


def clean_text_line(line: str) -> str:
    """Normalize whitespace and strip control characters."""
    line = re.sub(r"\s+", " ", line).strip()
    return line


def build_news_corpus(target_words: int = 180000):
    print("\n--- Compiling News Corpus (news_corpus.txt) ---")
    if NEWS_CORPUS_PATH.exists() and NEWS_CORPUS_PATH.stat().st_size > 500000:
        print(f"news_corpus.txt already exists ({NEWS_CORPUS_PATH.stat().st_size:,} bytes). Skipping re-download.")
        return

    # Stream from TR-News on Hugging Face (chunked download)
    url = "https://huggingface.co/datasets/batubayk/TR-News/resolve/main/test.csv"
    req = urllib.request.Request(url, headers={"Range": "bytes=0-3500000"})
    
    print("Downloading news articles from TR-News...")
    raw_data = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", errors="ignore")
    reader = csv.DictReader(io.StringIO(raw_data))

    collected_words = 0
    articles = []

    for row in reader:
        content = row.get("content") or ""
        title = row.get("title") or ""
        text = f"{title}\n{content}".strip()
        if not text or len(text.split()) < 30:
            continue

        clean_lines = [clean_text_line(line) for line in text.split("\n") if clean_text_line(line)]
        article_text = "\n".join(clean_lines)
        words = len(article_text.split())

        articles.append(article_text)
        collected_words += words

        if collected_words >= target_words:
            break

    print(f"Fetched {len(articles)} news articles ({collected_words:,} words).")
    
    CORPORA_DIR.mkdir(parents=True, exist_ok=True)
    with open(NEWS_CORPUS_PATH, "w", encoding="utf-8") as f:
        f.write("\n\n".join(articles) + "\n")

    print(f"Saved news corpus to {NEWS_CORPUS_PATH} ({NEWS_CORPUS_PATH.stat().st_size:,} bytes).")


def build_wiki_corpus(target_words: int = 180000):
    import time
    print("\n--- Compiling Wikipedia Corpus (wiki_corpus.txt) ---")
    if WIKI_CORPUS_PATH.exists() and WIKI_CORPUS_PATH.stat().st_size > 500000:
        print(f"wiki_corpus.txt already exists ({WIKI_CORPUS_PATH.stat().st_size:,} bytes). Skipping re-download.")
        return

    wiki_titles = [
        "T%C3%BCrkiye",
        "Mustafa_Kemal_Atat%C3%BCrk",
        "%C4%B0stanbul",
        "Ankara",
        "%C4%B0zmir",
        "Bursa",
        "Antalya",
        "G%C3%BCne%C5%9F_Sistemi",
        "Kuantum_mekani%C4%9Fi",
        "Yapay_zek%C3%A2",
        "Fotosentez",
        "%C4%B0kinci_D%C3%BCnya_Sava%C5%9F%C4%B1",
        "Birinci_D%C3%BCnya_Sava%C5%9F%C4%B1",
        "Osmanl%C4%B1_%C4%B0mparatorlu%C4%9Fu",
        "Sel%C3%A7uklu_Devleti",
        "DNA",
        "H%C3%BCcre",
        "Atom",
        "Astronomi",
        "Felsefe",
        "Psikoloji",
        "Sosyoloji",
        "T%C3%BCrk_edebiyat%C4%B1",
        "Co%C4%9Frafya",
        "Tarih",
        "Ekonomi",
        "Hukuk",
        "Demokrasi",
        "Evrim",
        "Jeoloji",
        "Kimya",
        "Fizik",
        "Biyoloji",
        "Matematik",
        "M%C3%BCzik",
        "Tiyatro",
        "Sinema",
        "Mimarl%C4%B1k",
        "Arkeoloji",
        "Antropoloji",
        "Dilbilim",
        "Mant%C4%B1k",
        "Etik",
        "Mitoloji",
        "Ekoloji",
        "Bili%C5%9Fsel_bilim",
        "Nanoteknoloji",
        "Genetik",
        "N%C3%B6roloji",
        "Kardiyoloji"
    ]

    collected_words = 0
    articles = []

    headers = {
        "User-Agent": "TurkspellAcademicBenchmark/1.0 (https://github.com/selimsum/turkspell; contact@turkspell.org)"
    }

    print(f"Fetching {len(wiki_titles)} encyclopedic articles from Turkish Wikipedia API...")
    for idx, title in enumerate(wiki_titles, 1):
        url = f"https://tr.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={title}&format=json"
        req = urllib.request.Request(url, headers=headers)
        try:
            res = urllib.request.urlopen(req, timeout=10)
            data = json.loads(res.read())
            pages = data["query"]["pages"]
            for p in pages.values():
                extract = p.get("extract") or ""
                p_title = p.get("title") or title
                if not extract or len(extract.split()) < 30:
                    continue

                clean_lines = [clean_text_line(line) for line in extract.split("\n") if clean_text_line(line)]
                article_text = f"== {p_title} ==\n" + "\n".join(clean_lines)
                words = len(article_text.split())

                articles.append(article_text)
                collected_words += words
                print(f"  [{idx}/{len(wiki_titles)}] {p_title}: {words:,} words (Total: {collected_words:,})")

                if collected_words >= target_words:
                    break
        except Exception as e:
            print(f"  [{idx}/{len(wiki_titles)}] Error fetching {title}: {e}")

        time.sleep(0.15)
        if collected_words >= target_words:
            break

    CORPORA_DIR.mkdir(parents=True, exist_ok=True)
    with open(WIKI_CORPUS_PATH, "w", encoding="utf-8") as f:
        f.write("\n\n".join(articles) + "\n")

    print(f"Saved wiki corpus to {WIKI_CORPUS_PATH} ({WIKI_CORPUS_PATH.stat().st_size:,} bytes, {collected_words:,} words).")


if __name__ == "__main__":
    build_news_corpus()
    build_wiki_corpus()
