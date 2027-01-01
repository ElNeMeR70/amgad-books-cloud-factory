# -*- coding: utf-8 -*-
"""
Zero-Secret Headless Cloud Backend Shim (Cloudflare R2 + Firebase FCM HTTP v1)
All credentials are injected exclusively via encrypted GitHub Actions Secrets (environment variables).
"""
import base64
import datetime
import email.utils
import hashlib
import hmac
import io
import json
import os
import shutil
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

ACCOUNT_ID = os.environ.get('R2_ACCOUNT_ID', '').strip()
BUCKET_NAME = os.environ.get('R2_BUCKET_NAME', 'digital-solutions-media').strip()
ACCESS_KEY_ID = os.environ.get('R2_ACCESS_KEY_ID', '').strip()
SECRET_ACCESS_KEY = os.environ.get('R2_SECRET_ACCESS_KEY', '').strip()
FCM_TOPIC_ALL = 'amgad_all'


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def _get_google_utc_epoch() -> int:
    try:
        req = urllib.request.Request('https://oauth2.googleapis.com/token', method='HEAD')
        with urllib.request.urlopen(req, timeout=8) as resp:
            hdr = resp.headers.get('Date')
            if hdr:
                return int(email.utils.parsedate_to_datetime(hdr).timestamp())
    except Exception:
        pass
    return int(time.time())


class PureR2Client:
    @staticmethod
    def _sign(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()

    @classmethod
    def _signing_key(cls, datestamp: str) -> bytes:
        k_date = cls._sign(('AWS4' + SECRET_ACCESS_KEY).encode('utf-8'), datestamp)
        k_region = cls._sign(k_date, 'auto')
        k_service = cls._sign(k_region, 's3')
        return cls._sign(k_service, 'aws4_request')

    def presigned_url(self, method: str, key: str = '', extra_query: dict | None = None, expires: int = 900) -> str:
        if not ACCOUNT_ID or not ACCESS_KEY_ID or not SECRET_ACCESS_KEY:
            raise RuntimeError('Missing R2_ACCOUNT_ID / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY env vars.')
        endpoint_host = f'{ACCOUNT_ID}.r2.cloudflarestorage.com'
        endpoint_url = f'https://{endpoint_host}'
        now = datetime.datetime.now(datetime.timezone.utc)
        amz_date = now.strftime('%Y%m%dT%H%M%SZ')
        datestamp = now.strftime('%Y%m%d')
        cred_scope = f'{datestamp}/auto/s3/aws4_request'

        encoded_key = urllib.parse.quote(key.lstrip('/'), safe='/~')
        canonical_uri = f'/{BUCKET_NAME}/{encoded_key}' if encoded_key else f'/{BUCKET_NAME}'

        params = {
            'X-Amz-Algorithm': 'AWS4-HMAC-SHA256',
            'X-Amz-Credential': f'{ACCESS_KEY_ID}/{cred_scope}',
            'X-Amz-Date': amz_date,
            'X-Amz-Expires': str(expires),
            'X-Amz-SignedHeaders': 'host',
        }
        if extra_query:
            params.update(extra_query)

        sorted_items = sorted(params.items(), key=lambda kv: (kv[0], str(kv[1])))
        canonical_qs = '&'.join(
            f"{urllib.parse.quote(str(k), safe='~')}={urllib.parse.quote(str(v), safe='~')}"
            for k, v in sorted_items
        )
        canonical_headers = f'host:{endpoint_host}\n'
        canonical_request = '\n'.join([
            method.upper(),
            canonical_uri,
            canonical_qs,
            canonical_headers,
            'host',
            'UNSIGNED-PAYLOAD',
        ])
        string_to_sign = '\n'.join([
            'AWS4-HMAC-SHA256',
            amz_date,
            cred_scope,
            hashlib.sha256(canonical_request.encode('utf-8')).hexdigest(),
        ])
        sig = hmac.new(
            self._signing_key(datestamp),
            string_to_sign.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()
        return f'{endpoint_url}{canonical_uri}?{canonical_qs}&X-Amz-Signature={sig}'

    def generate_presigned_url(self, ClientMethod: str, Params: dict, ExpiresIn: int = 900) -> str:
        method_map = {'put_object': 'PUT', 'get_object': 'GET', 'delete_object': 'DELETE'}
        return self.presigned_url(method_map.get(ClientMethod, 'GET'), Params.get('Key', ''), expires=ExpiresIn)

    def get_object(self, Bucket: str, Key: str) -> dict:
        url = self.presigned_url('GET', Key)
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = resp.read()
        return {'Body': io.BytesIO(data)}

    def delete_object(self, Bucket: str, Key: str):
        url = self.presigned_url('DELETE', Key)
        req = urllib.request.Request(url, method='DELETE')
        with urllib.request.urlopen(req, timeout=45) as resp:
            return resp.status

    def list_objects_v2(self, Bucket: str, Prefix: str = '') -> dict:
        contents = []
        cont_token = None
        while True:
            q = {'list-type': '2', 'prefix': Prefix}
            if cont_token:
                q['continuation-token'] = cont_token
            url = self.presigned_url('GET', '', extra_query=q)
            req = urllib.request.Request(url, method='GET')
            with urllib.request.urlopen(req, timeout=45) as resp:
                xml_bytes = resp.read()
            root = ET.fromstring(xml_bytes)
            ns = root.tag.split('}')[0] + '}' if root.tag.startswith('{') else ''
            for elem in root.findall(f'{ns}Contents'):
                k_el = elem.find(f'{ns}Key')
                s_el = elem.find(f'{ns}Size')
                if k_el is not None and k_el.text:
                    contents.append({
                        'Key': k_el.text,
                        'Size': int(s_el.text) if s_el is not None and s_el.text else 0,
                    })
            trunc_el = root.find(f'{ns}IsTruncated')
            next_el = root.find(f'{ns}NextContinuationToken')
            if trunc_el is not None and trunc_el.text == 'true' and next_el is not None and next_el.text:
                cont_token = next_el.text
            else:
                break
        return {'Contents': contents}


def get_s3_client():
    return PureR2Client()


def r2_put_bytes(
    s3,
    key: str,
    body_bytes: bytes,
    content_type: str = 'application/json; charset=utf-8',
    cache_max_age: int = 3600,
):
    last_err = None
    for attempt in range(4):
        try:
            presigned_url = s3.generate_presigned_url(
                'put_object',
                Params={'Bucket': BUCKET_NAME, 'Key': key},
                ExpiresIn=1800,
            )
            req = urllib.request.Request(
                presigned_url,
                data=body_bytes,
                method='PUT',
                headers={
                    'Content-Type': content_type,
                    'Cache-Control': f'public, max-age={cache_max_age}',
                },
            )
            with urllib.request.urlopen(req, timeout=300) as resp:
                return resp.status
        except Exception as e:
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise last_err


def find_ffmpeg_exe() -> str:
    exe = shutil.which('ffmpeg')
    if exe:
        return exe
    raise RuntimeError('ffmpeg executable not found on PATH.')


def send_fcm_push_broadcast(title: str, body: str, notif_id: str, extra_data: dict | None = None) -> str:
    sa_raw = os.environ.get('FIREBASE_SA_JSON', '').strip()
    if not sa_raw:
        raise RuntimeError('FIREBASE_SA_JSON secret is not set.')
    sa = json.loads(sa_raw)
    project_id = sa['project_id']
    client_email = sa['client_email']
    private_key_pem = sa['private_key'].encode('utf-8')

    now_ts = _get_google_utc_epoch()
    jwt_header = _b64url(json.dumps({'alg': 'RS256', 'typ': 'JWT'}).encode('utf-8'))
    jwt_claims = _b64url(json.dumps({
        'iss': client_email,
        'scope': 'https://www.googleapis.com/auth/firebase.messaging',
        'aud': 'https://oauth2.googleapis.com/token',
        'iat': now_ts - 10,
        'exp': now_ts + 3500,
    }).encode('utf-8'))
    signing_input = f'{jwt_header}.{jwt_claims}'.encode('ascii')

    priv_key = serialization.load_pem_private_key(private_key_pem, password=None)
    signature = priv_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    assertion = f'{jwt_header}.{jwt_claims}.{_b64url(signature)}'

    token_body = urllib.parse.urlencode({
        'grant_type': 'urn:ietf:params:oauth:grant-type:jwt-bearer',
        'assertion': assertion,
    }).encode('utf-8')
    token_req = urllib.request.Request(
        'https://oauth2.googleapis.com/token',
        data=token_body,
        method='POST',
        headers={'Content-Type': 'application/x-www-form-urlencoded'},
    )
    with urllib.request.urlopen(token_req, timeout=20) as tresp:
        access_token = json.loads(tresp.read().decode('utf-8'))['access_token']

    data_map = {'id': str(notif_id), 'title': title, 'body': body}
    if extra_data:
        for k, v in extra_data.items():
            if v is not None:
                data_map[str(k)] = str(v)

    fcm_payload = {
        'message': {
            'topic': FCM_TOPIC_ALL,
            'notification': {'title': title, 'body': body},
            'data': data_map,
            'android': {
                'priority': 'HIGH',
                'ttl': '259200s',
                'notification': {
                    'channel_id': 'amgadsamir_new_sermons',
                    'sound': 'default',
                    'default_vibrate_timings': True,
                    'default_light_settings': True,
                    'notification_priority': 'PRIORITY_MAX',
                    'visibility': 'PUBLIC',
                },
            },
        }
    }
    fcm_req = urllib.request.Request(
        f'https://fcm.googleapis.com/v1/projects/{project_id}/messages:send',
        data=json.dumps(fcm_payload, ensure_ascii=False).encode('utf-8'),
        method='POST',
        headers={
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json; charset=utf-8',
        },
    )
    with urllib.request.urlopen(fcm_req, timeout=20) as fresp:
        res_data = json.loads(fresp.read().decode('utf-8'))
        return res_data.get('name', '')
