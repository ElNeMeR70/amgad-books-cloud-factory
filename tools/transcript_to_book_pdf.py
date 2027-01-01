# -*- coding: utf-8 -*-
import os
import re
import shutil

PUBLIC_R2 = os.environ.get('R2_PUBLIC_URL', 'https://pub-ec0807ba7c30446a840968c856a074b1.r2.dev').rstrip('/')
BOOKS_JSON_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'assets', 'books.json'))
WHISPER_CACHE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '.whisper_cache'))
os.makedirs(WHISPER_CACHE_DIR, exist_ok=True)
os.environ.setdefault('HF_HOME', WHISPER_CACHE_DIR)
os.environ.setdefault('HUGGINGFACE_HUB_CACHE', WHISPER_CACHE_DIR)


def fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    h = s // 3600
    m = (s % 3600) // 60
    rem = s % 60
    if h > 0:
        return f'{h}:{m:02d}:{rem:02d}'
    return f'{m:02d}:{rem:02d}'


def fmt_size(num_bytes: int) -> str:
    mb = num_bytes / (1024 * 1024)
    if mb < 1.0:
        return f'{max(1, int(round(num_bytes / 1024)))} KB'
    return f'{mb:.1f} MB'


def find_browser_exe() -> str | None:
    for cmd in ('google-chrome', 'google-chrome-stable', 'chromium-browser', 'chromium'):
        p = shutil.which(cmd)
        if p:
            return p
    return None


def arabic_ordinal(n: int) -> str:
    names = {
        1: 'الأول', 2: 'الثاني', 3: 'الثالث', 4: 'الرابع',
        5: 'الخامس', 6: 'السادس', 7: 'السابع', 8: 'الثامن',
        9: 'التاسع', 10: 'العاشر', 11: 'الحادي عشر', 12: 'الثاني عشر',
    }
    return names.get(n, f'({n})')


def group_segments_into_chapters(segments: list[dict], chapter_span_sec: int = 240) -> list[dict]:
    if not segments:
        return []
    chapters = []
    cur_start = segments[0]['start']
    cur_paras = []
    buf_sents = []
    buf_chars = 0

    def flush_para(ts_sec: float):
        nonlocal buf_sents, buf_chars
        if buf_sents:
            text = re.sub(r'\s+', ' ', ' '.join(buf_sents).strip())
            if text:
                cur_paras.append({'ts': ts_sec, 'text': text})
        buf_sents = []
        buf_chars = 0

    para_start_ts = cur_start
    chapter_idx = 1

    for seg in segments:
        txt = (seg.get('text') or '').strip()
        if not txt:
            continue
        if not buf_sents:
            para_start_ts = seg['start']
        buf_sents.append(txt)
        buf_chars += len(txt)
        if buf_chars >= 340 or (txt.endswith(('.', '؟', '!', '،')) and buf_chars >= 220):
            flush_para(para_start_ts)
        if (seg['end'] - cur_start) >= chapter_span_sec and cur_paras:
            flush_para(para_start_ts)
            first_words = ' '.join(cur_paras[0]['text'].split()[:7]).strip('،.؟! ')
            chapters.append({
                'index': chapter_idx,
                'title': f'المبحث {arabic_ordinal(chapter_idx)}: {first_words}...',
                'start_sec': cur_start,
                'end_sec': seg['end'],
                'paragraphs': cur_paras,
            })
            chapter_idx += 1
            cur_paras = []
            cur_start = seg['end']

    flush_para(para_start_ts)
    if cur_paras:
        first_words = ' '.join(cur_paras[0]['text'].split()[:7]).strip('،.؟! ')
        chapters.append({
            'index': chapter_idx,
            'title': f'المبحث {arabic_ordinal(chapter_idx)}: {first_words}...',
            'start_sec': cur_start,
            'end_sec': segments[-1]['end'],
            'paragraphs': cur_paras,
        })
    return chapters
