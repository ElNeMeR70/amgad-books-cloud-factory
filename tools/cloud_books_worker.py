#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
24/7 Serverless Cloud Illustrated & Religiously-Verified Royal Books Factory (V4)
Runs 100% on GitHub Actions Ubuntu x64 Cloud Servers (0% Local PC Load, $0.00 Cost).
All credentials come exclusively from encrypted GitHub Actions Secrets.
"""
import argparse
import base64
import concurrent.futures
import datetime
import gc
import hashlib
import html
import json
import os
import random
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import traceback
import urllib.parse
import numpy as np
import requests
import urllib3.util.connection
from cryptography.fernet import Fernet

urllib3.util.connection.HAS_IPV6 = False

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(TOOLS_DIR, '..'))
sys.path.insert(0, TOOLS_DIR)

import sermon_manager_gui as g
import transcript_to_book_pdf as tb
import royal_book_engine as rbe
import quran_mushaf_verifier as qmv

LOG_PATH = os.path.join(TOOLS_DIR, 'books_factory_cloud.log')
STATUS_PATH = os.path.join(TOOLS_DIR, 'books_factory_status.json')
BASE_COVER_PATH = os.path.join(TOOLS_DIR, 'royal_cover_leather_base.jpg')
ART_BANNERS_DIR = os.path.join(TOOLS_DIR, 'art_banners')
SHEIKH_JPG_PATH = os.path.join(PROJECT_DIR, 'assets', 'sheikh_amgad.jpg')
OUT_BOOKS_DIR = os.path.join(PROJECT_DIR, 'build', 'royal_books')
QUARANTINED_IDS_PATH = os.path.join(TOOLS_DIR, 'quarantined_ids.json')

LOCAL_LLM_DIR = os.path.join(TOOLS_DIR, '.local_llm')
LLAMA_UBUNTU_TAR_URL = 'https://github.com/ggml-org/llama.cpp/releases/download/b13876/llama-b13876-bin-ubuntu-x64.tar.gz'
LOCAL_LLM_GGUF = os.path.join(LOCAL_LLM_DIR, 'models', 'Qwen2.5-7B-Instruct-Q4_K_M.gguf')
LOCAL_LLM_GGUF_URL = 'https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q4_K_M.gguf'
LOCAL_LLM_URL = 'http://127.0.0.1:18089'

CF_ACCOUNT_ID = os.environ.get('R2_ACCOUNT_ID', '').strip()
CF_OAUTH_R2_KEY = 'amgad_samir/_internal/cf_wrangler_oauth_v1.fernet'
SHARD_INDEX = 0
SHARD_COUNT = 1

_CF_TOKEN_CACHE = {'token': '', 'fetched_at': 0.0}
_CF_QUOTA_COOLDOWN_UNTIL = 0.0
_LOCAL_WHISPER_MODEL = None
_LLAMA_SERVER_PROC = None

THEME_ROTATION = [
    'crimson',
    'emerald',
    'sapphire',
    'amber',
    'amethyst',
    'turquoise',
    'burgundy',
    'indigo',
    'olive',
    'bronze',
    'teal',
    'walnut',
]

LLM_CASCADE = [
    '@cf/mistralai/mistral-small-3.1-24b-instruct',
    '@cf/meta/llama-4-scout-17b-16e-instruct',
    '@cf/meta/llama-3.3-70b-instruct-fp8-fast',
]

CANONICAL_KHUTBAT_AL_HAJAH = (
    'إنَّ الحمدَ للهِ نحمدُه ونستعينُه ونستغفرُه، ونعوذُ باللهِ من شرورِ أنفسِنا ومن سيِّئاتِ أعمالِنا، '
    'مَن يهدِه اللهُ فلا مُضلَّ له، ومَن يُضللْ فلا هاديَ له، وأشهدُ أن لا إلهَ إلا اللهُ وحدَه لا شريكَ له، '
    'وأشهدُ أنَّ محمَّداً عبدُه ورسولُه ﷺ؛ فإنَّ أصدقَ الحديثِ كتابُ اللهِ تعالى، وخيرَ الهَديِ هديُ محمَّدٍ ﷺ، '
    'وشرَّ الأمورِ مُحدثاتُها، وكلَّ مُحدثةٍ بدعةٌ، وكلَّ بدعةٍ ضلالةٌ.'
)

KHUTBAH_MARKERS = (
    'نستعينه', 'نستغفره', 'استغفلوا', 'المسعين', 'شرور', 'شبوري', 'فلا مضل', 'فلامه',
    'فلا هادي', 'هارية', 'أصدق الحديث', 'محدثاتها', 'محلقة', 'بدعة', 'ضلالة', 'بلالة',
    'حق تقاته', 'حققة قاته', 'تساءلون', 'تساقلون', 'قولا سديدا', 'سديدة',
)

CLASSICAL_POLISH_RULES = [
    (r'صلى الله عليه وسلم[ةه]?', 'ﷺ'),
    (r'عليه الصلاه والسلام', 'عليه الصلاة والسلام'),
    (r'سبحانه وتعال[ىةه]', 'سبحانه وتعالى'),
    (r'\bعزا? وجل[ةه]?\b', 'عز وجل'),
    (r'رضي الله عنه[مما]?', 'رضي الله عنه'),
    (r'\bما قالوش لسه\b', 'ولم يُخبره بعدُ'),
    (r'\bما قالوا لسه\b', 'ولم يُخبره بعدُ'),
    (r'\bيا ترى هتطلع إيه\b', 'ليت شعري ما هذه السورة'),
    (r'\bهتطلع إيه\b', 'ما عساها أن تكون'),
    (r'\bهتطلع\b', 'أتكون'),
    (r'\bعن هذه الصورة\b', 'عن هذه السورة'),
    (r'\bالفياتحة\b', 'الفاتحة'),
    (r'\bالفاتاحة\b', 'الفاتحة'),
    (r'\bسواب\b', 'ثواب'),
    (r'\bالسواب\b', 'الثواب'),
    (r'\bضرجات[يه]\b', 'درجاته'),
    (r'\bعلشان\b', 'لأجل'),
    (r'\bعشان\b', 'لأجل'),
    (r'\bكده كده\b', 'لا محالة'),
    (r'\bكدا كدا\b', 'لا محالة'),
    (r'\bمش\s+', 'ليس '),
    (r'\bده\b', 'هذا'),
    (r'\bدي\b', 'هذه'),
    (r'\bإزاي\b', 'كيف'),
    (r'\bازاي\b', 'كيف'),
    (r'\bبتاع[ةه]?\b', 'الخاص بـ'),
    (r'\bبرض[ووه]\b', 'كذلك'),
    (r'\bدنيانه\b', 'دنيانا'),
]


def log(msg: str):
    ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
    line = f'[{ts}][Shard {SHARD_INDEX}/{SHARD_COUNT}] {msg}'
    try:
        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass
    print(line, flush=True)


def write_status(data: dict):
    data['updated_at'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    try:
        with open(STATUS_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _get_fernet() -> Fernet:
    sec = os.environ.get('R2_SECRET_ACCESS_KEY', '').encode('utf-8')
    digest = hashlib.sha256(b'amgad-wrangler-oauth-v1:' + sec).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def _linux_wrangler_toml_path() -> str:
    return os.path.expanduser('~/.config/.wrangler/config/default.toml')


def get_cf_ai_headers(force_refresh: bool = False) -> dict:
    """
    Uses CF_API_TOKEN if configured; otherwise on Shard 0 uses encrypted R2-persisted Wrangler OAuth
    so rotated refresh_tokens survive across GitHub Actions runs without collision across shards!
    """
    explicit_tok = os.environ.get('CF_API_TOKEN', '').strip()
    if explicit_tok:
        return {'Authorization': f'Bearer {explicit_tok}', 'Content-Type': 'application/json'}

    if SHARD_INDEX != 0:
        raise RuntimeError('Shard > 0 uses dedicated cloud Linux Qwen2.5-7B engine directly to avoid OAuth token rotation races.')

    now = time.time()
    if not force_refresh and _CF_TOKEN_CACHE['token'] and (now - _CF_TOKEN_CACHE['fetched_at'] < 1500):
        return {'Authorization': f"Bearer {_CF_TOKEN_CACHE['token']}", 'Content-Type': 'application/json'}

    s3 = g.get_s3_client()
    wt_path = _linux_wrangler_toml_path()
    os.makedirs(os.path.dirname(wt_path), exist_ok=True)

    if not os.path.exists(wt_path) or force_refresh:
        try:
            enc_bytes = s3.get_object(g.BUCKET_NAME, CF_OAUTH_R2_KEY)['Body'].read()
            toml_text = _get_fernet().decrypt(enc_bytes).decode('utf-8')
            with open(wt_path, 'w', encoding='utf-8') as f:
                f.write(toml_text)
        except Exception as e:
            raise RuntimeError(f'Encrypted Wrangler OAuth not available in R2: {e}')

    if force_refresh or (now - _CF_TOKEN_CACHE['fetched_at'] >= 1500):
        try:
            subprocess.run(['npx', '--yes', 'wrangler', 'whoami'], capture_output=True, timeout=60)
            if os.path.exists(wt_path):
                updated_toml = open(wt_path, 'r', encoding='utf-8', errors='ignore').read()
                if 'oauth_token' in updated_toml:
                    enc_new = _get_fernet().encrypt(updated_toml.encode('utf-8'))
                    g.r2_put_bytes(s3, CF_OAUTH_R2_KEY, enc_new, content_type='application/octet-stream', cache_max_age=0)
        except Exception as e:
            log(f'  [Wrangler cloud refresh note]: {e}')

    if os.path.exists(wt_path):
        txt = open(wt_path, 'r', encoding='utf-8', errors='ignore').read()
        m = re.search(r'oauth_token\s*=\s*"([^"]+)"', txt)
        if m:
            _CF_TOKEN_CACHE['token'] = m.group(1)
            _CF_TOKEN_CACHE['fetched_at'] = now
            return {'Authorization': f"Bearer {_CF_TOKEN_CACHE['token']}", 'Content-Type': 'application/json'}
    raise RuntimeError('Cloudflare OAuth token unavailable.')


def parallel_download_file(url: str, dest_path: str, num_parts: int = 8):
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    rh = requests.head(url, allow_redirects=True, timeout=30)
    rh.raise_for_status()
    total = int(rh.headers.get('Content-Length', 0))
    final_url = rh.url
    if os.path.exists(dest_path) and total > 0 and os.path.getsize(dest_path) == total:
        return

    if total <= 50 * 1024 * 1024:
        with requests.get(final_url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(dest_path, 'wb') as f:
                for ch in r.iter_content(chunk_size=1024 * 1024):
                    if ch:
                        f.write(ch)
        return

    log(f'  [Cloud Fast Bootstrap] Downloading {os.path.basename(dest_path)} ({total/(1024**3):.2f} GB) across {num_parts} streams...')
    part_size = (total + num_parts - 1) // num_parts
    part_files = []
    ranges = []
    for i in range(num_parts):
        st_b = i * part_size
        en_b = min(total - 1, (i + 1) * part_size - 1)
        if st_b > en_b:
            break
        pf = f'{dest_path}.part{i:02d}'
        part_files.append((pf, en_b - st_b + 1))
        ranges.append((i, st_b, en_b, pf))

    def _dl_part(spec):
        idx_p, s_b, e_b, pf = spec
        expected_len = e_b - s_b + 1
        for attempt in range(5):
            cur_len = os.path.getsize(pf) if os.path.exists(pf) else 0
            if cur_len >= expected_len:
                return True
            hdr = {'Range': f'bytes={s_b + cur_len}-{e_b}'}
            try:
                with requests.get(final_url, headers=hdr, stream=True, timeout=60) as r:
                    r.raise_for_status()
                    with open(pf, 'ab' if cur_len > 0 else 'wb') as f:
                        for chunk in r.iter_content(chunk_size=1024 * 1024):
                            if chunk:
                                f.write(chunk)
                if os.path.getsize(pf) >= expected_len:
                    return True
            except Exception:
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f'Failed downloading part {idx_p}')

    with concurrent.futures.ThreadPoolExecutor(max_workers=num_parts) as pool:
        futs = [pool.submit(_dl_part, sp) for sp in ranges]
        for fut in concurrent.futures.as_completed(futs):
            fut.result()

    tmp_merged = dest_path + '.merging'
    with open(tmp_merged, 'wb') as out_f:
        for pf, _ in part_files:
            with open(pf, 'rb') as in_f:
                shutil.copyfileobj(in_f, out_f, length=1024 * 1024 * 8)
            os.remove(pf)
    os.replace(tmp_merged, dest_path)
    log(f'  [Cloud Fast Bootstrap] Ready: {os.path.basename(dest_path)}!')


def _find_or_install_linux_llama_server() -> str:
    bin_root = os.path.join(LOCAL_LLM_DIR, 'ubuntu_bin')
    for root, _, files in os.walk(bin_root):
        if 'llama-server' in files:
            exe = os.path.join(root, 'llama-server')
            os.chmod(exe, os.stat(exe).st_mode | stat.S_IEXEC)
            return exe

    os.makedirs(bin_root, exist_ok=True)
    tar_path = os.path.join(LOCAL_LLM_DIR, 'llama-ubuntu-x64.tar.gz')
    parallel_download_file(LLAMA_UBUNTU_TAR_URL, tar_path, num_parts=4)
    with tarfile.open(tar_path, 'r:gz') as tf:
        tf.extractall(bin_root)
    try:
        os.remove(tar_path)
    except Exception:
        pass

    for root, _, files in os.walk(bin_root):
        if 'llama-server' in files:
            exe = os.path.join(root, 'llama-server')
            os.chmod(exe, os.stat(exe).st_mode | stat.S_IEXEC)
            return exe
    raise RuntimeError('llama-server binary not found inside extracted Ubuntu archive.')


def ensure_cloud_linux_llm_server() -> bool:
    global _LLAMA_SERVER_PROC
    try:
        r = requests.get(f'{LOCAL_LLM_URL}/health', timeout=2)
        if r.status_code == 200:
            return True
    except Exception:
        pass

    server_exe = _find_or_install_linux_llama_server()
    if not os.path.exists(LOCAL_LLM_GGUF) or os.path.getsize(LOCAL_LLM_GGUF) < 4_400_000_000:
        parallel_download_file(LOCAL_LLM_GGUF_URL, LOCAL_LLM_GGUF, num_parts=8)

    lib_dirs = [os.path.dirname(server_exe)]
    for root, _, files in os.walk(os.path.join(LOCAL_LLM_DIR, 'ubuntu_bin')):
        if any(fn.endswith('.so') or '.so.' in fn for fn in files):
            if root not in lib_dirs:
                lib_dirs.append(root)
    env = os.environ.copy()
    existing_ld = env.get('LD_LIBRARY_PATH', '')
    env['LD_LIBRARY_PATH'] = ':'.join(lib_dirs + ([existing_ld] if existing_ld else []))

    threads = max(2, os.cpu_count() or 4)
    log(f'  [Cloud Linux LLM] Starting Qwen2.5-7B-Instruct-Q4_K_M on {threads} server vCPUs...')
    _LLAMA_SERVER_PROC = subprocess.Popen(
        [
            server_exe,
            '-m', LOCAL_LLM_GGUF,
            '--host', '127.0.0.1',
            '--port', '18089',
            '-c', '8192',
            '-t', str(threads),
            '--repeat-penalty', '1.15',
        ],
        cwd=os.path.dirname(server_exe),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(60):
        time.sleep(2)
        try:
            r = requests.get(f'{LOCAL_LLM_URL}/health', timeout=3)
            if r.status_code == 200:
                log('  [Cloud Linux LLM] Qwen2.5-7B-Instruct server READY on 127.0.0.1:18089!')
                return True
        except Exception:
            pass
    log('  [Cloud Linux LLM] Warning: llama-server did not become healthy within 120s.')
    return False


def probe_audio_duration(audio_path: str) -> float:
    ff = g.find_ffmpeg_exe()
    p = subprocess.run([ff, '-i', audio_path], capture_output=True, text=True, encoding='utf-8', errors='ignore')
    m = re.search(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', p.stderr)
    if m:
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    return 0.0


def transcribe_lecture_v3(audio_path: str, title: str) -> tuple[list[dict], float]:
    global _LOCAL_WHISPER_MODEL
    dur_sec = probe_audio_duration(audio_path)
    ff = g.find_ffmpeg_exe()

    if dur_sec > 0 and dur_sec < 150:
        return [], dur_sec

    threads = max(2, os.cpu_count() or 4)
    log(f'  [Cloud Whisper Large-V3-Turbo] Transcribing {dur_sec/60.0:.1f}m lecture on {threads} cloud vCPUs (8m streaming chunks)...')
    from faster_whisper import WhisperModel
    if _LOCAL_WHISPER_MODEL is None:
        _LOCAL_WHISPER_MODEL = WhisperModel(
            'deepdml/faster-whisper-large-v3-turbo-ct2',
            device='cpu',
            compute_type='int8',
            cpu_threads=threads,
            download_root=tb.WHISPER_CACHE_DIR,
        )

    chunk_sec = 480
    sample_rate = 16000
    bytes_per_chunk = chunk_sec * sample_rate * 2

    proc = subprocess.Popen(
        [ff, '-nostdin', '-threads', '2', '-i', audio_path, '-f', 's16le', '-ac', '1', '-acodec', 'pcm_s16le', '-ar', str(sample_rate), '-'],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )

    all_segments = []
    total_samples = 0
    prompt_str = f'بسم الله الرحمن الرحيم، محاضرة علمية شرعية باللغة العربية الفصحى وتفسير القرآن الكريم بعنوان {title}.'

    try:
        while True:
            buf = bytearray()
            while len(buf) < bytes_per_chunk:
                piece = proc.stdout.read(min(1048576, bytes_per_chunk - len(buf)))
                if not piece:
                    break
                buf.extend(piece)
            if not buf:
                break
            if len(buf) % 2 == 1:
                buf = buf[:-1]
            if len(buf) < sample_rate * 2:
                total_samples += len(buf) // 2
                break

            offset_sec = total_samples / float(sample_rate)
            total_samples += len(buf) // 2

            audio_np = np.frombuffer(buf, dtype=np.int16).astype(np.float32) / 32768.0
            del buf
            gc.collect()

            segs_iter, _ = _LOCAL_WHISPER_MODEL.transcribe(
                audio_np,
                language='ar',
                beam_size=3,
                vad_filter=True,
                vad_parameters={'min_silence_duration_ms': 500},
                condition_on_previous_text=False,
                initial_prompt=prompt_str,
            )
            for sg in segs_iter:
                tx = polish_arabic_prose(sg.text or '')
                if tx and len(tx) >= 2:
                    all_segments.append({
                        'start': round(offset_sec + float(sg.start), 1),
                        'end': round(offset_sec + float(sg.end), 1),
                        'text': tx,
                    })
            del audio_np
            gc.collect()
    finally:
        try:
            if proc.stdout:
                proc.stdout.close()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        gc.collect()

    actual_dur = round(total_samples / float(sample_rate), 1)
    if dur_sec <= 0 or abs(actual_dur - dur_sec) > 5.0:
        dur_sec = actual_dur if actual_dur > 0 else dur_sec
    if dur_sec < 150:
        return [], dur_sec
    return all_segments, dur_sec


def polish_arabic_prose(text: str) -> str:
    s = qmv.strip_foreign_hallucinations(text)
    for pat, rep in CLASSICAL_POLISH_RULES:
        s = re.sub(pat, rep, s)
    s = re.sub(r'\s+([،.؛:؟!])', r'\1', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def sanitize_and_verify_inline_ayahs(paragraph: str, verifier: qmv.QuranMushafVerifier) -> str:
    return qmv.heal_and_verify_paragraph_quran(paragraph, verifier)


def select_two_art_banners(title: str, series_name: str) -> tuple[tuple[str, str, str], tuple[str, str, str]]:
    """Selects 2 complementary full-color Islamic paintings + badges & captions for this lecture."""
    combined = f'{title} {series_name}'
    if any(k in combined for k in ('سورة', 'آيات', 'تدبر', 'الفاتحة', 'الحجرات', 'الحديد', 'التكاثر', 'الكافرون', 'قرآن')):
        p1 = ('quran_nur.jpg', '🎨 لوحة تدبُّرية (١): أنوار الوحي والقرآن', f'إشراقاتُ التلاوة والتدبُّر في رحاب مجلس «{qmv.truncate_whole_words(title, 38)}»')
        p2 = ('mihrab_dawn.jpg', '🎨 لوحة إيمانية (٢): محراب الخشوع والسكينة', 'أثرُ كلامِ اللهِ تعالى في إحياء القلوب وتزكية النفوس وبناء البصيرة')
    elif any(k in combined for k in ('عابد', 'عالم', 'فقه', 'كتاب', 'شرح', 'الدرس', 'منظومة', 'عمدة', 'الآداب', 'أبا ذر')):
        p1 = ('library_hikmah.jpg', '🎨 لوحة علمية (١): ميراث العلم والعلماء', f'مجالسُ الفقهِ والأدبِ الموروثِ في «{qmv.truncate_whole_words(title, 38)}»')
        p2 = ('mihrab_dawn.jpg', '🎨 لوحة تربوية (٢): الجمع بين العلم والعمل', 'شرفُ العلمِ الشرعيِّ حين يقترنُ بخشيةِ اللهِ والعبادةِ والزهدِ في الدنيا')
    elif any(k in combined for k in ('مريم', 'آسية', 'قدوتك', 'القلق', 'الاكتئاب', 'السكينة', 'أستخيرك', 'إخوة')):
        p1 = ('fountain_sakina.jpg', '🎨 لوحة إيمانية (١): ينابيع السكينة واليقين', f'طمأنينةُ القلبِ بحُسن التوكُّل على الله في مجلس «{qmv.truncate_whole_words(title, 38)}»')
        p2 = ('tazkiyah_oasis.jpg', '🎨 لوحة تزكوية (٢): طريق الثبات والاصطفاء', 'منازلُ الصابرين والصادقين في السير إلى رضوان الله عز وجل')
    elif any(k in combined for k in ('الحريق', 'مات', 'الآخرة', 'إبليس', 'الغضب', 'الإفك', 'التوبة')):
        p1 = ('hereafter_horizon.jpg', '🎨 لوحة تأمُّلية (١): فقه الابتلاء والمآل', f'وقفةُ اعتبارٍ وبصيرةٍ إيمانيةٍ في مجلس «{qmv.truncate_whole_words(title, 38)}»')
        p2 = ('fountain_sakina.jpg', '🎨 لوحة إيمانية (٢): برد الرضا بقضاء الله', 'عاقبةُ الصبرِ والاحتسابِ وما أعدَّه اللهُ لأهل البلاء والثبات من عظيم الأجر')
    else:
        p1 = ('mihrab_dawn.jpg', '🎨 لوحة إيمانية (١): محراب الذِّكر واليقظة', f'من أنوارِ الهدايةِ ومقاصدِ مجلس «{qmv.truncate_whole_words(title, 38)}»')
        p2 = ('tazkiyah_oasis.jpg', '🎨 لوحة تزكوية (٢): مسالك السائرين إلى الله', 'تجديدُ العهدِ مع اللهِ تعالى وترجمةُ العلمِ إلى عملٍ صالحٍ متقبَّل')

    return (
        (os.path.join(ART_BANNERS_DIR, p1[0]), p1[1], p1[2]),
        (os.path.join(ART_BANNERS_DIR, p2[0]), p2[1], p2[2]),
    )


def strip_garbled_khutbat_al_hajah(segments: list[dict]) -> tuple[bool, list[dict]]:
    """
    Detects opening Prophetic Khutbat al-Hajah (`00:00`..`01:35`) so we replace ASR-distorted
    Khutbah phrases with the 100% canonical vowelled Khutbat al-Hajah + verified Taqwa Ayah!
    """
    if not segments:
        return False, segments
    opening_window = ' '.join(s['text'] for s in segments if float(s.get('start', 0)) < 95.0)
    hits = sum(1 for mk in KHUTBAH_MARKERS if mk in opening_window)
    if hits < 2:
        return False, segments

    trimmed = []
    passed_amma_baad = False
    for s in segments:
        st = float(s.get('start', 0))
        tx = s.get('text', '')
        if not passed_amma_baad and st < 110.0:
            if 'أما بعد' in tx or 'اما بعد' in tx:
                passed_amma_baad = True
                after = re.split(r'[أا]ما بعد[،,.:\s]*', tx, maxsplit=1)[-1].strip()
                # Also strip trailing Khutbat al-Hajah formula if speaker said أما بعد before فإن أصدق الحديث
                if 'في النار' in after:
                    after = after.split('في النار', 1)[-1].strip(' .،؛:')
                if len(after) > 12 and not any(mk in after for mk in ('أصدق الحديث', 'محدثاتها', 'كل بدعة')):
                    trimmed.append({'start': s['start'], 'end': s['end'], 'text': after})
                continue
            if st < 75.0 or any(mk in tx for mk in KHUTBAH_MARKERS):
                continue
            passed_amma_baad = True
        elif st < 115.0 and any(mk in tx for mk in ('أصدق الحديث', 'شر الأمور', 'كل بدعة ضلالة')):
            if 'في النار' in tx:
                rem = tx.split('في النار', 1)[-1].strip(' .،؛:')
                if len(rem) > 14:
                    trimmed.append({'start': s['start'], 'end': s['end'], 'text': rem})
            continue
        trimmed.append(s)

    return True, (trimmed if len(trimmed) >= 3 else segments)


def s3_get_bytes_retry(s3, key: str, retries: int = 5) -> bytes:
    for attempt in range(retries):
        try:
            return s3.get_object(g.BUCKET_NAME, key)['Body'].read()
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2.0 * (attempt + 1))
    return b''


def clean_display_title(raw_title: str, series_name: str = '') -> str:
    t = raw_title.strip()
    if series_name and t.endswith(f'- {series_name}'):
        t = t[: -len(f'- {series_name}')].strip()
    t = re.sub(r'\s*-\s*خطب الجمعة\s*$', '', t)
    t = re.sub(r'\s*الشيخ [أا]مجد سمير\s*$', '', t)
    return t.strip(' -–—|') or raw_title.strip()




def parse_llm_json(raw_content: str) -> dict | None:
    if not raw_content:
        return None
    s = raw_content.strip()
    if '```' in s:
        m = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', s, flags=re.S)
        if m:
            s = m.group(1)
    b_start = s.find('{')
    b_end = s.rfind('}')
    if b_start >= 0 and b_end > b_start:
        s = s[b_start: b_end + 1]
    try:
        return json.loads(s)
    except Exception:
        return None



def call_cf_llm_json(sys_msg: str, usr_msg: str, max_tokens: int = 2400) -> dict | None:
    global _CF_QUOTA_COOLDOWN_UNTIL
    # 1. On Shard 0 (or if CF_API_TOKEN is set), try Cloudflare 24B/70B first when free Neurons are available
    if (SHARD_INDEX == 0 or os.environ.get('CF_API_TOKEN')) and CF_ACCOUNT_ID and time.time() >= _CF_QUOTA_COOLDOWN_UNTIL:
        for model_name in LLM_CASCADE:
            for attempt in range(2):
                try:
                    hdr = get_cf_ai_headers(force_refresh=(attempt == 1))
                    rl = requests.post(
                        f'https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/{model_name}',
                        headers=hdr,
                        json={
                            'messages': [
                                {'role': 'system', 'content': sys_msg},
                                {'role': 'user', 'content': usr_msg},
                            ],
                            'max_tokens': max_tokens,
                            'temperature': 0.12,
                        },
                        timeout=60,
                    )
                    if rl.status_code in (401, 403) and attempt == 0:
                        continue
                    if rl.status_code == 429:
                        _CF_QUOTA_COOLDOWN_UNTIL = time.time() + 1800
                        break
                    if rl.status_code == 200:
                        j = rl.json().get('result', {})
                        content = ((j.get('choices') or [{}])[0].get('message') or {}).get('content') or j.get('response') or ''
                        cand = parse_llm_json(content)
                        if cand and isinstance(cand.get('paragraphs'), list) and len(cand['paragraphs']) >= 1:
                            return cand
                except Exception as e:
                    if attempt == 1:
                        log(f'  [CF LLM {model_name} fallback note]: {e}')
            if time.time() < _CF_QUOTA_COOLDOWN_UNTIL:
                break

    # 2. Unlimited 24/7 Cloud Linux Qwen2.5-7B-Instruct-Q4_K_M Server (16 GB GitHub Actions Runner)
    if ensure_cloud_linux_llm_server():
        for attempt in range(3):
            try:
                rl = requests.post(
                    f'{LOCAL_LLM_URL}/v1/chat/completions',
                    json={
                        'messages': [
                            {'role': 'system', 'content': sys_msg},
                            {'role': 'user', 'content': usr_msg},
                        ],
                        'max_tokens': max_tokens,
                        'temperature': 0.12,
                        'response_format': {'type': 'json_object'},
                    },
                    timeout=420,
                )
                if rl.status_code == 200:
                    content = ((rl.json().get('choices') or [{}])[0].get('message') or {}).get('content') or ''
                    cand = parse_llm_json(content)
                    if cand and isinstance(cand.get('paragraphs'), list) and len(cand['paragraphs']) >= 1:
                        return cand
            except Exception as e:
                log(f'  [Cloud Linux LLM retry {attempt+1}]: {e}')
                time.sleep(3)
    return None


def scholarly_edit_and_verify_chapter_v3(
    ch_index: int,
    total_chapters: int,
    lecture_title: str,
    series_name: str,
    raw_paragraphs: list[dict],
    verifier: qmv.QuranMushafVerifier,
) -> dict:
    """
    Two-Pass Scholarly Authoring & Independent Religious/Linguistic Proofreading + Official Mushaf Verification!
    """
    combined_raw = '\n\n'.join(p['text'] for p in raw_paragraphs)
    if len(combined_raw) > 4300:
        combined_raw = combined_raw[:4300].rsplit(' ', 1)[0]

    extra_fields_prompt = ''
    if ch_index == 1:
        extra_fields_prompt = (
            ',\n  "pillars": [\n'
            '    {"head": "الركيزة الأولى (كلمتان)", "body": "شرح علمي مركز في ٨ كلمات"},\n'
            '    {"head": "الركيزة الثانية (كلمتان)", "body": "شرح علمي مركز في ٨ كلمات"},\n'
            '    {"head": "الركيزة الثالثة (كلمتان)", "body": "شرح علمي مركز في ٨ كلمات"}\n'
            '  ],\n'
            '  "pillars_outcome": "الثمرة الإيمانية الجامعة لهذه الركائز الثلاث في جملة فصيحة"'
        )
    elif ch_index == total_chapters:
        extra_fields_prompt = (
            ',\n  "practical_rx": [\n'
            '    "١) وصية عملية أولى فصيحة مستخلصة من هذا الدرس...",\n'
            '    "٢) وصية عملية ثانية فصيحة مستخلصة من هذا الدرس...",\n'
            '    "٣) وصية عملية ثالثة فصيحة مستخلصة من هذا الدرس...",\n'
            '    "٤) وصية عملية رابعة لنشر الفائدة والمداومة عليها..."\n'
            '  ]'
        )

    # PASS 1: Faithful Fusha Tahdheeb & Scholarly Tahqiq (Never compress/distort theological qualifiers or stories!)
    sys_pass1 = (
        'أنت عالم محقق ومهذِّب لغوي أمين لتفريغ الدروس العلمية الشرعية باللغة العربية الفصحى الرصينة. '
        'مهمتك تهذيب النص المفرَّغ من العامية الشفهية إلى العربية الفصحى السليمة مع الحفاظ الأمين الكامل على جميع جمل الشيخ ومعانيه وضوابطه العقدية وتفاصيل القصص القرآني والنبوي دون اختصار مخل أو إعادة تأليف من عندك! '
        'قواعد شرعية قطعية لا تقبل التهاون: '
        '١) التزم حرفياً بمعاني الشيخ وضوابطه الشرعية (مثل التفريق بين ظاهر البلاء وحقيقة حكمة الله في سورة الكهف، ونسبة كل قول لصاحبه بدقة في سورة يوسف وغيرها)؛ يُمنع اختراع أي حكم أو عبارة لم يقلها الشيخ، ويُمنع تكرار الفقرات. '
        '٢) يُمنع كتابة عبارات وصفية بضمير الغائب مثل (يبدأ الشيخ بالحديث عن...) أو (يُذكر أن...) بل صُغ الكلام الفصيح مباشرةً. '
        '٣) لا تكتب نص أي آية قرآنية من ذاكرتك أبداً، بل ضع مكانها الرمز `[[QURAN:رقم_السورة:رقم_الآية]]` فقط. أخرج JSON صالح فقط.'
    )

    usr_pass1 = f"""حرِّر المبحث رقم ({ch_index} من {total_chapters}) من كتاب محاضرة «{lecture_title}» ضمن ({series_name}) لفضيلة الشيخ أمجد سمير:
---
{combined_raw}
---
أخرج JSON صالح فقط بهذا الهيكل:
{{
  "chapter_title": "عنوان علمي فصيح ومشرق للمبحث (٤ إلى ٨ كلمات)",
  "summary": "خلاصة علمية فصيحة تامة المعنى لأهم مقاصد المبحث (١٢ إلى ٢٠ كلمة)",
  "hikmah_quote": "درة إيمانية أو حكمة بليغة فصيحة مستخلصة من هذا المبحث في سطر واحد مؤثر",
  "paragraphs": [
    "الفقرة الأولى محررة بعربية فصيحة رصينة واضحة تماماً...",
    "الفقرة الثانية محررة بعربية فصيحة رصينة واضحة تماماً...",
    "الفقرة الثالثة محررة بعربية فصيحة رصينة واضحة تماماً..."
  ],
  "quran_refs": [
    {{"surah": 1, "ayah_start": 1, "ayah_end": 1, "context_title": "موضع الاستشهاد القرآني"}}
  ]{extra_fields_prompt}
}}
تنبيهات شرعية حاسمة:
١) يُحظر حظراً مطلقاً كتابة أي آية قرآنية أو جزء من آية من ذاكرتك داخل الفقرات (`paragraphs`) لا بين « » ولا بين ﴿ ﴾ ولا بدون أقواس! كلما أردت الاستشهاد بآية قرآنية داخل الفقرة فاكتب مكانها الرمز `[[QURAN:رقم_السورة:رقم_الآية]]` فقط (مثال: `وقال يوسف عليه السلام: [[QURAN:12:33]]`، `وقصَّ يوسف رؤياه على أبيه: [[QURAN:12:4]]`)، وسيقوم النظام بإدراج الآية حرفياً بالرسم العثماني من المصحف المعتمد!
٢) تحرَّ الدقة التامة في نسبة الأقوال في القصص القرآني (مَن القائل ومَن المخاطَب).
٣) لا تكتب نص الآية من ذاكرتك داخل `quran_refs` بل اكتب رقم السورة (1..114) ورقم الآية فقط؛ وإن لم يكن في المقطع آية محددة متيقنة فاجعل "quran_refs": []."""

    draft = call_cf_llm_json(sys_pass1, usr_pass1, max_tokens=2500)
    if not draft or not isinstance(draft.get('paragraphs'), list) or not draft['paragraphs']:
        raise RuntimeError(f'Pass-1 Scholarly LLM failed on chapter {ch_index}')

    # PASS 2: Independent Religious & Linguistic Verification Pass!
    sys_pass2 = (
        'أنت مدقق شرعي ولغوي صارم للكتب الإسلامية قبل طباعتها. '
        'افحص النص المعروض عليك بدقة متناهية: صحِّح أي ركاكة أو كلمة غامضة أو خطأ نحوي أو إملائي أو عامي متبقٍّ، '
        'وحوِّل أي جملة خبرية من نوع (يتحدث الشيخ عن / يسلط الشيخ الضوء على) إلى صياغة علمية مباشرة، '
        'وتأكد أن كل جملة عربية فصيحة مستقيمة المعنى تماماً تليق بكتاب ديني منشور، وأخرج JSON النهائي فقط.'
    )
    usr_pass2 = f"""دقِّق هذا المبحث المحرَّر من كتاب «{lecture_title}» تدقيقاً شرعياً ولغوياً نهائياً وأخرج JSON المصحَّح بنفس المفاتيح:
{json.dumps({
    'chapter_title': draft.get('chapter_title', ''),
    'summary': draft.get('summary', ''),
    'hikmah_quote': draft.get('hikmah_quote', ''),
    'paragraphs': draft.get('paragraphs', []),
}, ensure_ascii=False, indent=2)}"""

    reviewed = call_cf_llm_json(sys_pass2, usr_pass2, max_tokens=2400)
    if reviewed and isinstance(reviewed.get('paragraphs'), list) and len(reviewed['paragraphs']) >= 1:
        draft['chapter_title'] = reviewed.get('chapter_title') or draft.get('chapter_title')
        draft['summary'] = reviewed.get('summary') or draft.get('summary')
        draft['hikmah_quote'] = reviewed.get('hikmah_quote') or draft.get('hikmah_quote')
        draft['paragraphs'] = reviewed['paragraphs']

    ch_title = qmv.truncate_whole_words(polish_arabic_prose(str(draft.get('chapter_title') or f'المبحث {tb.arabic_ordinal(ch_index)}')), 68)
    ch_summary = qmv.truncate_whole_words(polish_arabic_prose(str(draft.get('summary') or '')), 145)
    hikmah = qmv.truncate_whole_words(polish_arabic_prose(str(draft.get('hikmah_quote') or '')), 165)
    hikmah = hikmah.strip('«»" ')

    import difflib
    clean_paras = []
    n_raw = max(1, len(raw_paragraphs))
    out_p_list = [p for p in draft['paragraphs'] if isinstance(p, str) and p.strip()]
    for idx_p, p_str in enumerate(out_p_list):
        mapped_raw_idx = min(n_raw - 1, int(idx_p * n_raw / max(1, len(out_p_list))))
        ts_sec = int(raw_paragraphs[mapped_raw_idx]['ts'])
        p_clean = polish_arabic_prose(p_str)
        p_clean = sanitize_and_verify_inline_ayahs(p_clean, verifier)
        if not p_clean:
            continue
        # Drop duplicate/near-duplicate paragraphs (>= 72% overlap with an earlier paragraph in this chapter)
        is_dup = any(difflib.SequenceMatcher(None, p_clean, prev['text']).ratio() >= 0.72 for prev in clean_paras)
        if not is_dup:
            clean_paras.append({'ts': ts_sec, 'text': p_clean})

    # PASS 3: Official 6,236-Ayah Uthmani Mushaf Verification
    verified_ayah_boxes = []
    raw_norm_words = set(qmv.normalize_arabic(combined_raw + ' ' + lecture_title + ' ' + ' '.join(p['text'] for p in clean_paras)).split())
    seen_refs = set()
    for qref in (draft.get('quran_refs') or [])[:3]:
        try:
            s_num = int(qref.get('surah', 0))
            a_st = int(qref.get('ayah_start', 0))
            a_en = int(qref.get('ayah_end') or a_st)
            if not (1 <= s_num <= 114 and a_st >= 1):
                continue
            ref_key = (s_num, a_st, a_en)
            if ref_key in seen_refs:
                continue
            exact = verifier.get_exact_range(s_num, a_st, a_en)
            if not exact:
                continue
            uth_txt, ref_label = exact
            ayah_norm_words = [w for w in qmv.normalize_arabic(uth_txt).split() if len(w) >= 4]
            surah_norm = qmv.normalize_arabic(verifier.surahs[str(s_num)]['name'])
            overlap = sum(1 for w in set(ayah_norm_words) if w in raw_norm_words)
            if overlap >= 1 or (surah_norm and surah_norm in raw_norm_words) or not ayah_norm_words:
                seen_refs.add(ref_key)
                ctx_t = qmv.truncate_whole_words(polish_arabic_prose(str(qref.get('context_title') or 'شاهد قرآني كريم')), 56)
                verified_ayah_boxes.append({
                    'title': f'۞ {ctx_t} ({ref_label})',
                    'uthmani': f'﴿ {uth_txt} ﴾',
                })
        except Exception:
            pass

    if not ch_summary and clean_paras:
        ch_summary = qmv.truncate_whole_words(clean_paras[0]['text'], 130)

    return {
        'title': ch_title,
        'summary': ch_summary,
        'hikmah': hikmah,
        'paragraphs': clean_paras,
        'ayah_boxes': verified_ayah_boxes,
        'pillars': draft.get('pillars') if isinstance(draft.get('pillars'), list) else None,
        'pillars_outcome': polish_arabic_prose(str(draft.get('pillars_outcome') or '')),
        'practical_rx': draft.get('practical_rx') if isinstance(draft.get('practical_rx'), list) else None,
    }


def build_royal_spec_v3(
    track_id: int,
    raw_title: str,
    series_name: str,
    duration_sec: float,
    segments: list[dict],
    theme_key: str,
    verifier: qmv.QuranMushafVerifier,
) -> dict:
    clean_t = clean_display_title(raw_title, series_name)
    theme_label = rbe.ROYAL_THEMES[theme_key]['label']
    dur_min = max(1, int(round(duration_sec / 60.0)))

    # Detect and separate opening Prophetic Khutbat al-Hajah so it is 100% canonical!
    has_khutbah, body_segments = strip_garbled_khutbat_al_hajah(segments)

    target_span = max(240, min(600, int(max(duration_sec, 720) / 5.5)))
    raw_chapters = tb.group_segments_into_chapters(body_segments, chapter_span_sec=target_span)
    if len(raw_chapters) > 7:
        target_span = int(duration_sec / 6.5) + 30
        raw_chapters = tb.group_segments_into_chapters(body_segments, chapter_span_sec=target_span)
    if not raw_chapters:
        raise RuntimeError(f'No chapters could be grouped for {clean_t}')

    edited_chapters = []
    total_ch = len(raw_chapters)
    for idx, r_ch in enumerate(raw_chapters, 1):
        log(f'  [V3 Two-Pass Tahqiq] Editing & proofreading chapter {idx}/{total_ch} ({rbe.fmt_mmss(int(r_ch["start_sec"]))})...')
        ed = scholarly_edit_and_verify_chapter_v3(
            ch_index=idx,
            total_chapters=total_ch,
            lecture_title=clean_t,
            series_name=series_name,
            raw_paragraphs=r_ch['paragraphs'],
            verifier=verifier,
        )
        ed['start_sec'] = 0 if (idx == 1 and has_khutbah) else int(r_ch['start_sec'])
        edited_chapters.append(ed)

    art1, art2 = select_two_art_banners(clean_t, series_name)

    node_styles = ['', 'gold', 'teal', 'rose']
    mm_nodes = []
    step_indices = np.linspace(0, len(edited_chapters) - 1, min(4, len(edited_chapters)), dtype=int)
    seen_ci = set()
    for ci in step_indices:
        if int(ci) in seen_ci:
            continue
        seen_ci.add(int(ci))
        ech = edited_chapters[int(ci)]
        mm_nodes.append({
            'title': f'{len(mm_nodes) + 1}. {qmv.truncate_whole_words(ech["title"], 44)} ({rbe.fmt_mmss(ech["start_sec"])})',
            'body': ech['summary'],
            'style': node_styles[len(mm_nodes) % 4],
        })
    while len(mm_nodes) < 4:
        idx_n = len(mm_nodes) + 1
        mm_nodes.append({
            'title': f'{idx_n}. الثمرات الإيمانية والعملية للمجلس',
            'body': f'تحقيق المقاصد التربوية والوصايا السلوكية المستفادة من مجلس «{clean_t}» ({dur_min} دقيقة).',
            'style': node_styles[(idx_n - 1) % 4],
        })

    arabic_nums = ['١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩', '١٠']
    toc_rows = [
        {
            'num': arabic_nums[i] if i < len(arabic_nums) else str(i + 1),
            'title': ech['title'],
            'sec': ech['start_sec'],
        }
        for i, ech in enumerate(edited_chapters[:10])
    ]

    chapters_out = []
    mid_ch_idx = max(0, total_ch // 2)
    short_title_head = qmv.truncate_whole_words(clean_t, 34)

    for idx, ech in enumerate(edited_chapters):
        num_ord = tb.arabic_ordinal(idx + 1)
        st_sec = ech['start_sec']
        blocks = []

        # Insert 100% canonical Prophetic Khutbat al-Hajah + verified Uthmani Taqwa Ayah at opening of Friday sermons!
        if idx == 0 and has_khutbah:
            blocks.append({
                'type': 'khutbah_para',
                'sec': 0,
                'html': html.escape(CANONICAL_KHUTBAT_AL_HAJAH),
            })
            taqwa_ayah = verifier.get_exact_range(3, 102, 102)
            if taqwa_ayah:
                blocks.append({
                    'type': 'ayah_box',
                    'sec': 20,
                    'title': html.escape(f'۞ وصيَّةُ اللهِ بتقواه في مستهلِّ المجلس ({taqwa_ayah[1]})'),
                    'html': html.escape(f'﴿ {taqwa_ayah[0]} ﴾'),
                })

        for p_idx, p in enumerate(ech['paragraphs']):
            p_html = html.escape(p['text'])
            p_sec = int(p['ts'])
            if idx == 0 and p_idx == 0 and not has_khutbah:
                blocks.append({'type': 'khutbah_para', 'sec': p_sec, 'html': p_html})
            else:
                blocks.append({'type': 'para', 'sec': p_sec, 'html': p_html})

            if p_idx == 0 and ech['ayah_boxes']:
                for ab in ech['ayah_boxes']:
                    blocks.append({
                        'type': 'ayah_box',
                        'sec': p_sec,
                        'title': html.escape(ab['title']),
                        'html': html.escape(ab['uthmani']),
                    })

        # Golden Hikmah Medallion Card on Chapters
        if ech.get('hikmah') and len(ech['hikmah']) >= 18:
            blocks.append({
                'type': 'hikmah_card',
                'html': html.escape(ech['hikmah']),
            })

        # Chapter 1 Visuals: Full-Color Islamic Art Painting #1 + Bespoke 3-Pillar Triad Infographic!
        if idx == 0:
            if os.path.exists(art1[0]):
                blocks.append({
                    'type': 'art_banner',
                    'img_path': art1[0],
                    'badge': html.escape(art1[1]),
                    'caption': html.escape(art1[2]),
                })

            raw_pillars = ech.get('pillars') or []
            clean_pillars = []
            seen_p_bodies = set()
            for pl in raw_pillars[:3]:
                if isinstance(pl, dict) and pl.get('head') and pl.get('body'):
                    hd = qmv.truncate_whole_words(polish_arabic_prose(str(pl['head'])), 24)
                    bd = qmv.truncate_whole_words(polish_arabic_prose(str(pl['body'])), 68)
                    if 'الركيزة' in hd or bd in seen_p_bodies:
                        continue
                    seen_p_bodies.add(bd)
                    clean_pillars.append({'head': html.escape(hd), 'body': html.escape(bd)})
            if len(clean_pillars) == 3:
                blocks.append({
                    'type': 'diagram_pillars',
                    'title': f'🏛️ تشجير بصري (١): المرتكزات العلمية الثلاثة لمجلس «{html.escape(short_title_head)}»',
                    'pillars': clean_pillars,
                    'outcome': html.escape(qmv.truncate_whole_words(ech.get('pillars_outcome') or ech['summary'], 95)),
                })
            else:
                blocks.append({
                    'type': 'diagram_flow_3',
                    'title': f'📊 رسم تفصيلي (١): البناء المنهجي لمجلس «{html.escape(short_title_head)}»',
                    'items': [
                        {'head': '١. المنطلق والتأصيل', 'desc': 'تحريرُ أصل المسألة في ضوء نصوص الكتاب والسنَّة'},
                        {'head': f'🌟 {html.escape(qmv.truncate_whole_words(clean_t, 28))} 🌟', 'desc': f'ضمن ({html.escape(series_name)}) • مدة المجلس {dur_min} دقيقة', 'center': True},
                        {'head': '٣. الأثر والتطبيق', 'desc': 'تزكيةُ القلب وتحويلُ العلم إلى عملٍ راسخٍ في السلوك'},
                    ],
                })

        # Chapter 2 Visual: 3-Stage Structural Progression Flow
        if idx == 1 and total_ch >= 3:
            blocks.append({
                'type': 'diagram_flow_3',
                'title': f'📊 رسم تفصيلي (٢): مسار التحقُّق الإيماني في «{html.escape(short_title_head)}»',
                'items': [
                    {'head': '١. الفهم والبصيرة', 'desc': html.escape(qmv.truncate_whole_words(edited_chapters[0]['title'], 44))},
                    {'head': f'🌟 {html.escape(qmv.truncate_whole_words(ech["title"], 48))} 🌟', 'desc': 'محورُ الانتقال من المعرفة النظرية إلى اليقين القلبي', 'center': True},
                    {'head': '٣. الثمرة والعمل', 'desc': html.escape(qmv.truncate_whole_words(edited_chapters[-1]['title'], 44))},
                ],
            })

        # Mid-Book Visuals: Full-Color Islamic Art Painting #2 + Analytical Chapter Table
        if idx == mid_ch_idx and total_ch >= 2:
            if os.path.exists(art2[0]):
                blocks.append({
                    'type': 'art_banner',
                    'img_path': art2[0],
                    'badge': html.escape(art2[1]),
                    'caption': html.escape(art2[2]),
                })
            t_rows = []
            for r_i, r_ech in enumerate(edited_chapters[:6], 1):
                t_rows.append([
                    f'🎧 المبحث ({arabic_nums[r_i - 1]}) [{rbe.fmt_mmss(r_ech["start_sec"])}]',
                    html.escape(qmv.truncate_whole_words(r_ech['title'], 44)),
                    html.escape(qmv.truncate_whole_words(r_ech['summary'], 95)),
                ])
            blocks.append({
                'type': 'diagram_table',
                'title': '📊 جدول تفصيلي: خلاصة المباحث العلمية والتوقيتات المرجعية للكتاب',
                'headers': ['المحطة الزمنية', 'عنوان المبحث المحرَّر', 'خلاصة الفائدة العلمية'],
                'rows': t_rows,
            })

        # Final Chapter Visuals: 4-Step Roadmap + Bespoke Practical Action Prescription
        if idx == total_ch - 1:
            blocks.append({
                'type': 'diagram_stepper',
                'title': '🧭 خارطة الطريق العملية: مراتب الانتفاع بمجالس العلم الشرعي',
                'steps': [
                    {'title': 'حُسن الاستماع', 'sub': 'إحضار القلب والذهن'},
                    {'title': 'التدبُّر والتقييد', 'sub': 'ضبط الشواهد والفوائد'},
                    {'title': 'مجاهدة النفس', 'sub': 'تطبيق العلم في الواقع'},
                    {'title': 'الثبات والبلاغ', 'sub': 'المداومة ونشر الخير', 'highlight': True},
                ],
            })
            custom_rx = ech.get('practical_rx') or []
            clean_rx = [
                html.escape(qmv.truncate_whole_words(polish_arabic_prose(str(x)), 135))
                for x in custom_rx if isinstance(x, str) and len(str(x).strip()) >= 15
            ][:4]
            if len(clean_rx) < 3:
                clean_rx = [
                    '١) اجمع بين قراءة هذا الكتاب المحقَّق وسماع المحاضرة بالضغط على التوقيتات الصوتية.',
                    '٢) قيِّد أهمَّ ثلاث فوائد لمستْ قلبَك في «كشكول فوائدي» داخل التطبيق وراجعها أسبوعياً.',
                    '٣) حوِّل العلمَ إلى عملٍ سلوكيٍّ مباشر في يومك؛ فإنَّ العلمَ يهتفُ بالعمل فإن أجابه وإلا ارتحل.',
                    '٤) شارك الكتابَ أو باركود الحلقة هديَّةً دعويةً لمن تحبُّ؛ فالدالُّ على الخير كفاعله.',
                ]
            blocks.append({
                'type': 'diagram_rx',
                'title': f'🌿 الوصايا العملية والتطبيقية من مجلس «{html.escape(short_title_head)}»',
                'items': clean_rx,
            })

        chapters_out.append({
            'kicker': f'الفصل {num_ord} • التوقيت الصوتي {rbe.fmt_mmss(st_sec)}',
            'title': html.escape(ech['title']),
            'blocks': blocks,
        })

    return {
        'track_id': track_id,
        'theme': theme_key,
        'use_banner': False,
        'title': clean_t,
        'subtitle': f'تحقيقٌ علميٌّ مصوَّرٌ ومُشجَّرٌ من ({series_name}) — مدة المجلس {dur_min} دقيقة',
        'series_name': series_name,
        'catalog_description': (
            f'{theme_label} المصوَّرة المحقَّقة — كتابٌ محرَّرٌ بالعربية الفصحى ومضبوطُ الآياتِ على المصحف العثماني '
            f'ومدعَّمٌ باللوحات الفنية والخرائط الذهنية لمجلس «{clean_t}» (إعداد م. محمود النمر).'
        ),
        'dedication_paragraphs': [
            'الحمدُ للهِ الذي شَرَّفَ أهلَ العلمِ ورفعَ درجاتِهم، وجعلَ مجالسَ الذِّكر والوحي حياةً للقلوب ونوراً للبصائر، والصلاةُ والسلامُ على نبيِّنا محمدٍ ﷺ وعلى آلهِ وصحبهِ أجمعين.. أمَّا بعد:',
            f'فهذا الكتابُ المصوَّرُ والمُشجَّرُ يضمُّ بين دفَّتَيه تحريراً علميّاً فصيحاً ومحقَّقاً ومفهرساً بالتوقيت الصوتي لمجلس <strong>«{html.escape(clean_t)}»</strong> ضمن <strong>({html.escape(series_name)})</strong> لفضيلة الشيخ <strong>أمجد سمير</strong> — حفظه اللهُ ونفعَ بعلمه —، مع ضبط الآيات القرآنية الكريمة حرفيّاً على رسم المصحف العثماني المعتمد.',
            'وقد أُخرج في هذه الطبعة الملوكية المزوَّدة باللوحات الفنية الإسلامية والخريطة الذهنية والجداول التفصيلية والربط الصوتي المباشر، تيسيراً لطلبة العلم، وسائلاً اللهَ الكريمَ أن يتقبَّله صدقةً جاريةً وعلماً نافعاً.',
        ],
        'mindmap': {
            'hub_title': html.escape(clean_t),
            'hub_sub': f'تشجيرُ المباحث المحقَّقة للمجلس ضمن ({html.escape(series_name)}) • {len(edited_chapters)} مباحث مفهرسة',
            'nodes': [
                {'title': html.escape(n['title']), 'body': html.escape(n['body']), 'style': n['style']}
                for n in mm_nodes
            ],
        },
        'toc': [
            {'num': r['num'], 'title': html.escape(r['title']), 'sec': r['sec']}
            for r in toc_rows
        ],
        'chapters': chapters_out,
    }





def s3_get_bytes_retry(s3, key: str, retries: int = 4) -> bytes:
    last_e = None
    for i in range(retries):
        try:
            return s3.get_object(g.BUCKET_NAME, key)['Body'].read()
        except Exception as e:
            last_e = e
            time.sleep(2 * (i + 1))
    raise last_e


def collect_all_candidate_tracks(s3) -> tuple[list[dict], set[int], int]:
    cat = json.loads(s3_get_bytes_retry(s3, 'amgad_samir/remote_catalog.json').decode('utf-8'))
    existing_books = cat.get('books', [])
    done_v4_ids = set()
    skipped_short_ids = set()
    illustrated_count = 0

    for b in existing_books:
        url = str(b.get('pdf_url') or '')
        if '_v4.pdf' in url or b.get('engine_version') == 'v4':
            illustrated_count += 1
            if b.get('track_id') is not None:
                done_v4_ids.add(int(b['track_id']))
                # Ensure atomic per-book metadata mirror exists on R2
                meta_key = f"amgad_samir/books_meta/book_{int(b['track_id'])}_v4.json"
                b_copy = dict(b)
                b_copy['engine_version'] = 'v4'

    # Also read atomic per-book metadata & short-audio skip markers across all parallel shards!
    try:
        objs = s3.list_objects_v2(g.BUCKET_NAME, Prefix='amgad_samir/books_meta/').get('Contents', [])
        for obj in objs:
            k = obj.get('Key', '')
            m_done = re.search(r'/book_(\d+)_v4\.json$', k)
            if m_done:
                done_v4_ids.add(int(m_done.group(1)))
            m_skip = re.search(r'/skip_short_(\d+)\.json$', k)
            if m_skip:
                skipped_short_ids.add(int(m_skip.group(1)))
    except Exception as e:
        log(f'  [books_meta list note]: {e}')

    quarantined_ids = set()
    if os.path.exists(QUARANTINED_IDS_PATH):
        try:
            quarantined_ids.update(int(x) for x in json.load(open(QUARANTINED_IDS_PATH, 'r', encoding='utf-8')))
        except Exception:
            pass
    quarantined_ids.update({910980616, 927758235, 10019})

    flagship_first = [
        927758235, 910980616, 10019, 10011, 961166378, 10013, 10015,
        10021, 961313473, 977943997, 974612569, 951544712, 959500664,
    ]

    candidates = []
    seen_ids = set()

    try:
        ls_raw = json.loads(s3_get_bytes_retry(s3, 'amgad_samir/latest_sermons.json').decode('utf-8'))
        ls_items = ls_raw if isinstance(ls_raw, list) else ls_raw.get('sermons', ls_raw.get('tracks', []))
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        for item in ls_items:
            tid = int(item.get('id', 0))
            if tid <= 0 or tid in seen_ids or tid == 10029:
                continue
            title = str(item.get('title', '')).strip()
            if 'إعلان دورة' in title:
                continue
            r2_key = str(item.get('r2_key', '')).strip()
            if 'manzilat_altawbah_2' in r2_key or 'ramadan_bila_afyal' in r2_key:
                continue
            unlock_str = item.get('unlock_at')
            if unlock_str:
                try:
                    udt = datetime.datetime.fromisoformat(str(unlock_str).replace('Z', '+00:00'))
                    if udt > now_utc:
                        continue
                except Exception:
                    pass
            url = str(item.get('stream_url') or item.get('transcoding_url') or '')
            if not r2_key and '.r2.dev/' in url:
                r2_key = urllib.parse.unquote(url.split('.r2.dev/', 1)[1])
            if not r2_key:
                continue
            seen_ids.add(tid)
            if tid in done_v4_ids or tid in skipped_short_ids:
                continue
            is_rep = tid in quarantined_ids
            prio = (-50 + flagship_first.index(tid)) if tid in flagship_first else (-1 if is_rep else 0)
            candidates.append({
                'id': tid,
                'title': title,
                'series_name': str(item.get('series_name') or 'خطب ودروس حصرية'),
                'r2_key': r2_key.lstrip('/'),
                'duration_ms': int(item.get('duration_ms') or item.get('duration') or 1800000),
                'is_repair': is_rep,
                'priority': prio,
            })
    except Exception as e:
        log(f'Note reading latest_sermons.json: {e}')

    for tr in cat.get('tracks', []):
        tid = int(tr.get('id', 0))
        if tid <= 0 or tid in seen_ids:
            continue
        url = str(tr.get('transcoding_url') or tr.get('audio_url') or tr.get('stream_url') or '')
        if '.r2.dev/' not in url:
            continue
        r2_key = urllib.parse.unquote(url.split('.r2.dev/', 1)[1]).lstrip('/')
        seen_ids.add(tid)
        if tid in done_v4_ids or tid in skipped_short_ids:
            continue
        is_rep = tid in quarantined_ids
        prio = (-50 + flagship_first.index(tid)) if tid in flagship_first else (-1 if is_rep else 1)
        candidates.append({
            'id': tid,
            'title': str(tr.get('title') or '').strip(),
            'series_name': str(tr.get('series_name') or 'دروس الشيخ أمجد سمير').strip(),
            'r2_key': r2_key,
            'duration_ms': int(tr.get('duration') or 1800000),
            'is_repair': is_rep,
            'priority': prio,
        })

    candidates.sort(key=lambda x: (x['priority'], -x['duration_ms']))
    return candidates, done_v4_ids, max(illustrated_count, len(done_v4_ids))


def publish_entry_to_catalogs(s3, entry: dict) -> int:
    """
    Concurrency-safe multi-shard R2 catalog publisher:
    1. Persists atomic `amgad_samir/books_meta/book_<tid>_v4.json`.
    2. Merges all `books_meta/book_*_v4.json` + existing V4 books + official `off_*` summaries
       into `amgad_samir/remote_catalog.json` so parallel shards never overwrite each other's books!
    """
    entry['engine_version'] = 'v4'
    tid = int(entry['track_id'])
    g.r2_put_bytes(
        s3,
        f'amgad_samir/books_meta/book_{tid}_v4.json',
        json.dumps(entry, ensure_ascii=False, indent=2).encode('utf-8'),
        content_type='application/json; charset=utf-8',
        cache_max_age=60,
    )

    time.sleep(random.uniform(0.15, 0.9))
    cat = json.loads(s3_get_bytes_retry(s3, 'amgad_samir/remote_catalog.json').decode('utf-8'))
    existing = cat.get('books', [])

    by_id = {}
    summaries = []
    ordered_royal_ids = [entry['id']]
    by_id[entry['id']] = entry

    for b in existing:
        bid = str(b.get('id', ''))
        if not bid:
            continue
        if bid.startswith('off_'):
            if not any(s.get('id') == bid for s in summaries):
                summaries.append(b)
        else:
            if bid not in by_id:
                by_id[bid] = b
            if bid not in ordered_royal_ids:
                ordered_royal_ids.append(bid)

    # Pull any sibling shard books from books_meta/ that might have landed concurrently!
    try:
        objs = s3.list_objects_v2(g.BUCKET_NAME, Prefix='amgad_samir/books_meta/book_').get('Contents', [])
        for obj in objs:
            k = obj.get('Key', '')
            m = re.search(r'/book_(\d+)_v4\.json$', k)
            if not m:
                continue
            bid = f'book_tr_{m.group(1)}'
            if bid not in by_id:
                try:
                    b_meta = json.loads(s3_get_bytes_retry(s3, k).decode('utf-8'))
                    by_id[bid] = b_meta
                    ordered_royal_ids.insert(1, bid)
                except Exception:
                    pass
    except Exception as e:
        log(f'  [books_meta merge note]: {e}')

    merged_books = [by_id[bid] for bid in ordered_royal_ids if bid in by_id] + summaries
    cat['books'] = merged_books

    g.r2_put_bytes(
        s3,
        'amgad_samir/remote_catalog.json',
        json.dumps(cat, ensure_ascii=False, indent=2).encode('utf-8'),
        content_type='application/json; charset=utf-8',
        cache_max_age=60,
    )
    return len(merged_books)


def broadcast_new_book_notification(s3, entry: dict, clean_title: str):
    notif_title = f'📚 كتاب مصوَّر محقَّق: {clean_title}'
    notif_body = (
        f'صدر الآن بالطبعة الملوكية المصوَّرة والمحقَّقة على المصحف العثماني ({entry["pages"]} صفحة '
        f'باللوحات الفنية والخريطة الذهنية والربط الصوتي) — اضغط لقراءته الآن.'
    )
    extra_data = {
        'action': 'open_book',
        'book_id': str(entry['id']),
        'pdf_url': str(entry['pdf_url']),
        'book_title': str(entry['title']),
    }
    notif_id = int(time.time() * 1000)
    notif_payload = {
        'id': notif_id,
        'title': notif_title,
        'body': notif_body,
        'category': 'علم وتدبر',
        'created_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        **extra_data,
    }
    try:
        g.r2_put_bytes(
            s3,
            'amgad_samir/latest_notification.json',
            json.dumps(notif_payload, ensure_ascii=False, indent=2).encode('utf-8'),
            content_type='application/json; charset=utf-8',
            cache_max_age=60,
        )
    except Exception as e:
        log(f'  [R2 NOTIF WARNING] {e}')

    try:
        fcm_name = g.send_fcm_push_broadcast(notif_title, notif_body, 'علم وتدبر', extra_data=extra_data)
        log(f'  [FCM PUSH SENT] {notif_title} -> {fcm_name}')
    except Exception as e:
        log(f'  [FCM PUSH WARNING] {e}')


def run_cloud_worker(shard_index: int, shard_count: int, max_minutes: int, max_books: int):
    global SHARD_INDEX, SHARD_COUNT
    SHARD_INDEX = shard_index
    SHARD_COUNT = shard_count
    start_wall = time.time()

    log('======================================================================')
    log(f'🚀 CLOUD V4 ILLUSTRATED & MUSHAF-VERIFIED BOOKS WORKER (Shard {shard_index}/{shard_count})')
    log('======================================================================')

    verifier = qmv.QuranMushafVerifier()
    verifier.ensure_loaded()
    s3 = g.get_s3_client()

    all_pending, done_ids, _ = collect_all_candidate_tracks(s3)
    my_pending = [item for item in all_pending if (int(item['id']) % shard_count) == shard_index]
    log(f'Total pending across all shards: {len(all_pending)} | Done V4: {len(done_ids)} | Assigned to Shard {shard_index}: {len(my_pending)}')

    if not my_pending:
        log(f'Shard {shard_index} has 0 remaining lectures! Exiting cleanly.')
        return

    processed_now = 0
    for idx_item, item in enumerate(my_pending, 1):
        elapsed_min = (time.time() - start_wall) / 60.0
        if max_minutes > 0 and elapsed_min >= max_minutes:
            log(f'Reached wave time budget ({elapsed_min:.1f}m >= {max_minutes}m). Exiting cleanly for auto-continue wave!')
            break

        tid = int(item['id'])
        title = item['title']
        series = item['series_name']
        r2_key = item['r2_key']
        is_repair = bool(item.get('is_repair', False))
        # Deterministic per-track theme rotation so parallel shards use all 12 royal jewel palettes evenly!
        theme_key = THEME_ROTATION[(tid + idx_item) % len(THEME_ROTATION)]

        t_book = time.time()
        log(f'\n--- [Shard {shard_index} • {idx_item}/{len(my_pending)}] Building V4 Book ({theme_key}) for #{tid}: {title} ---')

        try:
            segments = None
            dur_sec = 0.0
            try:
                old_tr_raw = s3.get_object(g.BUCKET_NAME, f'amgad_samir/transcripts/{tid}.json')['Body'].read().decode('utf-8')
                old_tr = json.loads(old_tr_raw)
                if old_tr.get('engine_version') == 'v3_large_v3_turbo' and old_tr.get('segments'):
                    segments = old_tr['segments']
                    dur_sec = float(old_tr.get('duration_sec') or 1500.0)
                    log(f'  Reusing verified large-v3-turbo transcript ({len(segments)} segments).')
            except Exception:
                segments = None

            if not segments:
                ext = '.mp3' if r2_key.lower().endswith('.mp3') else '.m4a'
                with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tf:
                    tmp_audio = tf.name
                try:
                    raw_audio = s3_get_bytes_retry(s3, r2_key)
                    with open(tmp_audio, 'wb') as f_out:
                        f_out.write(raw_audio)
                    del raw_audio
                    gc.collect()
                    segments, dur_sec = transcribe_lecture_v3(tmp_audio, title)
                finally:
                    try:
                        os.remove(tmp_audio)
                    except Exception:
                        pass

                if dur_sec < 150 or not segments:
                    log(f'  Marking short/empty audio ({dur_sec:.0f}s) skipped in R2: {title}')
                    g.r2_put_bytes(
                        s3,
                        f'amgad_samir/books_meta/skip_short_{tid}.json',
                        json.dumps({'track_id': tid, 'duration_sec': dur_sec, 'title': title}, ensure_ascii=False).encode('utf-8'),
                        content_type='application/json; charset=utf-8',
                        cache_max_age=3600,
                    )
                    continue

                tr_payload = {
                    'engine_version': 'v3_large_v3_turbo',
                    'track_id': tid,
                    'title': title,
                    'series_name': series,
                    'duration_sec': dur_sec,
                    'segments_count': len(segments),
                    'segments': segments,
                }
                g.r2_put_bytes(
                    s3,
                    f'amgad_samir/transcripts/{tid}.json',
                    json.dumps(tr_payload, ensure_ascii=False).encode('utf-8'),
                    content_type='application/json; charset=utf-8',
                    cache_max_age=3600,
                )
                log(f'  Uploaded transcript amgad_samir/transcripts/{tid}.json ({len(segments)} segs, {dur_sec:.0f}s).')

            spec = build_royal_spec_v3(
                track_id=tid,
                raw_title=title,
                series_name=series,
                duration_sec=dur_sec,
                segments=segments,
                theme_key=theme_key,
                verifier=verifier,
            )

            entry = rbe.render_and_upload_royal_book(
                spec=spec,
                base_cover_path=BASE_COVER_PATH,
                banner_art_path='',
                sheikh_jpg_path=SHEIKH_JPG_PATH,
                out_dir=OUT_BOOKS_DIR,
                preview_dir='',
                version_tag='v4',
            )

            total_books_now = publish_entry_to_catalogs(s3, entry)
            log(f'  Published V4 Book {entry["pdf_url"]} ({entry["pages"]}p, {entry["size"]}) | Catalog books={total_books_now}')

            if not is_repair:
                broadcast_new_book_notification(s3, entry, spec['title'])
            else:
                log('  [Clean V4 Replacement] Published cache-busted _v4.pdf without duplicate push spam.')

            processed_now += 1
            log(f'  ✅ Finished V4 Illustrated Book #{tid} in {time.time() - t_book:.1f}s!')

            if max_books > 0 and processed_now >= max_books:
                log(f'Reached max_books={max_books}. Exiting cleanly.')
                break

        except Exception as e:
            log(f'  ❌ ERROR on track {tid} ({title}): {e}\n{traceback.format_exc()}')
            gc.collect()
            time.sleep(5)
        finally:
            gc.collect()

    log(f'🎉 Shard {shard_index} wave complete! Built {processed_now} V4 books in {(time.time()-start_wall)/60.0:.1f}m.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shard-index', type=int, default=0)
    ap.add_argument('--shard-count', type=int, default=1)
    ap.add_argument('--max-minutes', type=int, default=275)
    ap.add_argument('--max-books', type=int, default=0)
    ap.add_argument('--check-remaining', action='store_true')
    args = ap.parse_args()

    if args.check_remaining:
        s3 = g.get_s3_client()
        pending, done_ids, _ = collect_all_candidate_tracks(s3)
        print(f'DONE_V4_BOOKS={len(done_ids)}')
        print(f'REMAINING_BOOKS={len(pending)}')
        gh_out = os.environ.get('GITHUB_OUTPUT')
        if gh_out:
            with open(gh_out, 'a', encoding='utf-8') as f:
                f.write(f'done_v4={len(done_ids)}\n')
                f.write(f'remaining={len(pending)}\n')
        return

    run_cloud_worker(
        shard_index=args.shard_index,
        shard_count=args.shard_count,
        max_minutes=args.max_minutes,
        max_books=args.max_books,
    )


if __name__ == '__main__':
    main()
