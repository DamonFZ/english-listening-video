"""
火山引擎 TTS 语音合成调用模块（V3 seed-tts-2.0 大模型接口）。

接口：https://openspeech.bytedance.com/api/v3/tts/unidirectional （HTTP Chunked 单向流式）
鉴权：新版控制台「API Key 快速接入」，请求头 X-Api-Key + X-Api-Resource-Id。
      旧版 V1 的 APPID + Access Token（Bearer/HMAC256）鉴权已废弃，本模块不再使用。

请求体（不含 app 节点）：
  {
    "user": {"uid": "..."},
    "req_params": {
      "text": "...",
      "speaker": "<V3 兼容音色>",
      "audio_params": {"format": "mp3", "sample_rate": 24000, "speech_rate": 15},
      "additions": "<json string, e.g. {\"silence_duration\": 500}>"
    }
  }
注意：additions 在 V3 协议中是 jsonstring（字符串），不是对象，否则服务端会报
  "cannot unmarshal object into ... req_params.additions of type string"。

响应：HTTP chunked 流式，每行一段 JSON，含 code/message/data（base64 音频分片）。
      逐行解析并聚合所有 data 字段，最终 base64 解码拼接成完整音频。

语速/停顿：
  - speed_ratio 由学段 curriculum.tts.speed_ratio 控制（范围 0.5~2.0），
    换算为 V3 speech_rate（范围 [-50,100]，0=1.0x，100=2.0x，-50=0.5x）。
  - read_times > 1 时，把文本重复 read_times 次、用 ". " 连接（利用句末自然停顿），
    并通过 additions.silence_duration 增大句尾停顿。
"""
from __future__ import annotations

import base64
import json
import math
import re
import struct
import tempfile
import time
import uuid
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from config.settings import Settings, VolcTTSConfig, resolve_audio_profile, settings

TTS_URL = "https://openspeech.bytedance.com/api/v3/tts/unidirectional"
# V3 speech_rate 取值范围：[-50, 100]，100=2.0x，-50=0.5x，0=1.0x
SPEED_RATE_MIN = -50
SPEED_RATE_MAX = 100


_ABBREVIATION_RE = re.compile(
    r"(?i)\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|Inc|Ltd|Co"
    r"|e\.g|i\.e|U\.S|U\.K)\."
)
# No. 仅在编号场景（No. 5）是缩写；独立的 No. 是句末否定。
_NO_NUMBER_RE = re.compile(r"(?i)\bNo\.(?=\s*\d)")
# a.m./p.m. 后接小写时间修饰语时属于句内缩写；若后接大写新句则保留句号断句。
_TIME_ABBREVIATION_RE = re.compile(r"\b[aApP]\.m\.(?=\s+[a-z])")
_INITIAL_RE = re.compile(r"(?<![A-Za-z])(?:[A-Z]\.)(?=\s+[A-Z][a-z])")
_ELLIPSIS_RE = re.compile(r"\.{3,}")
_DECIMAL_DOT_RE = re.compile(r"(?<=\d)\.(?=\d)")
_SENTENCE_END_RE = re.compile(r"[.!?]+[\"'”’)\]]*(?=\s|$)")


def split_english_sentences(text: str) -> List[str]:
    """
    按英文句末 .?! 安全拆句，保护 Mr. / a.m. / 10.00 / 7.8 / 省略号等。

    返回保留原标点的句子列表；空白会被规范化为单个空格。无法可靠切分时
    宁可保留为整句，也不把缩写或数字错误切碎。
    """
    source = re.sub(r"\s+", " ", (text or "").strip())
    if not source:
        return []

    protected: List[str] = []

    def protect(match: re.Match[str]) -> str:
        value = match.group(0)
        token = f"@@DOT{len(protected)}@@"
        protected.append((token, value))
        return token

    # 先保护省略号、小数、常见缩写与姓名首字母，再寻找真正的句末边界。
    work = _ELLIPSIS_RE.sub(protect, source)
    work = _DECIMAL_DOT_RE.sub(protect, work)
    work = _NO_NUMBER_RE.sub(protect, work)
    work = _TIME_ABBREVIATION_RE.sub(protect, work)
    work = _ABBREVIATION_RE.sub(protect, work)
    work = _INITIAL_RE.sub(protect, work)

    sentences: List[str] = []
    start = 0
    for match in _SENTENCE_END_RE.finditer(work):
        end = match.end()
        segment = work[start:end].strip()
        if segment:
            sentences.append(segment)
        start = end
    tail = work[start:].strip()
    if tail:
        sentences.append(tail)

    restored: List[str] = []
    for sentence in sentences:
        for token, value in protected:
            sentence = sentence.replace(token, value)
        sentence = sentence.strip()
        if sentence:
            restored.append(sentence)
    return restored or [source]


class VolcTTSError(RuntimeError):
    """火山 TTS 调用失败（含鉴权失败、参数错误、无音频返回等）。"""


@dataclass
class TTSParams:
    """TTS 请求参数（学段配置覆盖默认值）。"""

    voice_type: str
    speed_ratio: float = 1.0
    pause_ms: int = 500
    volume: float = 1.0
    pitch: float = 1.0
    encoding: str = "mp3"
    sample_rate: int = 24000
    read_times: int = 2
    sentence_pause_sec: float = 0.0
    audio_profile_key: str = ""

    @classmethod
    def from_level(
        cls,
        level: str,
        default_config: VolcTTSConfig,
        default_read_times: int = 1,
    ) -> "TTSParams":
        """从 config/audio_profiles.json 构建学段音频参数。"""
        profile = resolve_audio_profile(level)
        return cls(
            voice_type=profile["voice_type"] or default_config.voice_type,
            speed_ratio=float(profile["speed_ratio"]),
            pause_ms=0,
            read_times=max(1, int(default_read_times)),
            sentence_pause_sec=float(profile["sentence_pause_sec"]),
            audio_profile_key=str(profile["key"]),
        )

    @classmethod
    def from_curriculum(
        cls,
        curriculum: Dict[str, Any],
        default_config: VolcTTSConfig,
        default_read_times: int = 2,
    ) -> "TTSParams":
        tts = curriculum.get("tts", {}) or {}
        speed = float(tts.get("speed_ratio", 1.0))
        speed = max(0.5, min(2.0, speed))  # 语义范围，越界钳制避免换算异常
        return cls(
            voice_type=tts.get("voice_type") or default_config.voice_type,
            speed_ratio=speed,
            pause_ms=int(tts.get("pause_ms", 500)),
            read_times=int(tts.get("read_times", default_read_times)),
        )


class VolcTTS:
    """火山引擎 TTS V3 客户端（seed-tts-2.0）。"""

    def __init__(self, config: Optional[VolcTTSConfig] = None, cfg: Optional[Settings] = None):
        self.cfg = cfg or settings
        self.config = config or self.cfg.volc_tts
        self._session = requests.Session()

    # ------------------------------------------------------------------
    def synthesize(
        self,
        text: str,
        output_path: str | Path,
        level: Optional[str] = None,
        params: Optional[TTSParams] = None,
    ) -> Path:
        """把 text 合成为音频文件写入 output_path，返回路径。失败抛 VolcTTSError。"""
        if not self.config.is_configured():
            raise VolcTTSError(
                "火山引擎 TTS V3 未配置：请在 .env 中填写 VOLC_API_KEY 与 VOLC_RESOURCE_ID"
                "（语音技术控制台 -> 大模型语音合成 -> API Key 快速接入）。"
            )

        curriculum: Dict[str, Any] = {}
        if level:
            curriculum = self.cfg.load_curriculum(level)
        if params is None:
            if level:
                params = TTSParams.from_level(
                    level, self.config, default_read_times=self.cfg.video.read_times
                )
                legacy_pause = int((curriculum.get("tts") or {}).get("pause_ms", 0))
                if legacy_pause > 0:
                    params.pause_ms = legacy_pause
            else:
                params = TTSParams.from_curriculum(
                    curriculum, self.config, default_read_times=self.cfg.video.read_times
                )

        final_text = self._repeat_text(text, params.read_times)
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        audio_bytes = self._request(final_text, params)
        if out.suffix.lower() == ".wav":
            # 火山返回 MP3；WAV 试听文件需解码并重编码为真正的 PCM WAV。
            from src.audio_utils import concat_audio

            with tempfile.TemporaryDirectory(prefix="elv_tts_wav_") as td:
                raw_mp3 = Path(td) / "raw.mp3"
                raw_mp3.write_bytes(audio_bytes)
                concat_audio([raw_mp3], out, sample_rate=params.sample_rate)
        else:
            out.write_bytes(audio_bytes)
        return out

    # ------------------------------------------------------------------
    def synthesize_full(
        self,
        text: str,
        output_path: str | Path,
        level: Optional[str] = None,
        params: Optional[TTSParams] = None,
        read_times: Optional[int] = None,
        pause_ms: Optional[int] = None,
    ) -> Path:
        """
        合成完整听力音频：先按学段完成单遍句间停顿，再按 read_times 重复，
        遍间插入 pause_ms 静音。

        - sentence_pause_sec == 0：整篇一次送入 TTS，保留自然连读；
        - sentence_pause_sec > 0：安全拆句后逐句合成，句间插入精确静音；
        - read_times > 1：把上述单遍音频复制 N 份，遍间插入原有 pause_ms。
        """
        curriculum: Dict[str, Any] = {}
        if level:
            curriculum = self.cfg.load_curriculum(level)
        if params is None:
            if level:
                params = TTSParams.from_level(
                    level, self.config, default_read_times=self.cfg.video.read_times
                )
                legacy_pause = int((curriculum.get("tts") or {}).get("pause_ms", 0))
                if legacy_pause > 0:
                    params.pause_ms = legacy_pause
            else:
                params = TTSParams.from_curriculum(
                    curriculum, self.config, default_read_times=self.cfg.video.read_times
                )
        n = max(1, int(read_times if read_times is not None else params.read_times))
        pause = int(pause_ms if pause_ms is not None else params.pause_ms)
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        from src.audio_utils import concat_audio, make_silence

        # 单遍合成（强制 read_times=1，重复由拼接完成）；统一用 WAV 临时片段，
        # 避免多次 MP3 编解码造成额外延迟/间隙，最终只编码一次。
        # 服务端附加尾音归零：句间/遍间静音完全由本地精确控制，避免双重停顿。
        single_params = replace(params, read_times=1, encoding="mp3", pause_ms=0)
        with tempfile.TemporaryDirectory(prefix="elv_tts_") as td:
            td_path = Path(td)
            sentences = split_english_sentences(text)
            sentence_pause_ms = int(round(max(0.0, params.sentence_pause_sec) * 1000))
            if sentence_pause_ms > 0 and len(sentences) > 1:
                speech_parts: list[Path] = []
                for idx, sentence in enumerate(sentences):
                    sentence_clip = td_path / f"sentence_{idx:03d}.wav"
                    self.synthesize(sentence, sentence_clip, level=level, params=single_params)
                    speech_parts.append(sentence_clip)
                    if idx < len(sentences) - 1:
                        sentence_silence = td_path / f"sentence_silence_{idx:03d}.wav"
                        make_silence(
                            sentence_silence, sentence_pause_ms,
                            sample_rate=params.sample_rate,
                        )
                        speech_parts.append(sentence_silence)
                clip = td_path / "single_pass.wav"
                concat_audio(speech_parts, clip, sample_rate=params.sample_rate)
            else:
                clip = td_path / "single_pass.wav"
                self.synthesize(text, clip, level=level, params=single_params)

            if n == 1:
                concat_audio([clip], out, sample_rate=params.sample_rate)
                return out

            # 遍间静音 + 拼接：clip, silence, clip, ...
            silence = td_path / "repeat_silence.wav"
            make_silence(silence, pause, sample_rate=params.sample_rate)
            parts: list[Path] = []
            for i in range(n):
                parts.append(clip)
                if i < n - 1:
                    parts.append(silence)
            concat_audio(parts, out, sample_rate=params.sample_rate)
        return out

    # ------------------------------------------------------------------
    def _request(self, text: str, params: TTSParams) -> bytes:
        # V3 语速换算：speed_ratio(0.5~2.0) -> speech_rate(-50~100)，0 对应 1.0x
        speech_rate = round((params.speed_ratio - 1.0) * 100)
        speech_rate = max(SPEED_RATE_MIN, min(SPEED_RATE_MAX, speech_rate))

        additions = {
            "silence_duration": min(30000, max(0, int(params.pause_ms))),
        }
        body: Dict[str, Any] = {
            "user": {"uid": "english_listening_video"},
            "req_params": {
                "text": text,
                "speaker": params.voice_type,
                "audio_params": {
                    "format": params.encoding,
                    "sample_rate": params.sample_rate,
                    "speech_rate": speech_rate,
                },
                # additions 在 V3 协议中是 jsonstring，必须序列化为字符串
                "additions": json.dumps(additions, ensure_ascii=False),
            },
        }

        headers = {
            "X-Api-Key": self.config.api_key,
            "X-Api-Resource-Id": self.config.resource_id,
            "X-Api-Request-Id": self._gen_request_id(),
            "Content-Type": "application/json",
        }

        last_exc: Optional[Exception] = None
        for attempt in range(3):
            try:
                r = self._session.post(
                    TTS_URL,
                    headers=headers,
                    data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                    stream=True,
                    timeout=60,
                )
                break
            except requests.RequestException as e:
                last_exc = e
                time.sleep(1.5 * (attempt + 1))
        else:
            raise VolcTTSError(f"火山 TTS V3 网络请求失败：{last_exc}")

        if r.status_code != 200:
            raise VolcTTSError(
                f"火山 TTS V3 调用失败：HTTP {r.status_code}, "
                f"logid={r.headers.get('X-Tt-Logid')}, body={r.text[:300]!r}"
            )

        # 流式逐行解析，聚合所有 data 分片的 base64 音频
        audio_chunks: list[bytes] = []
        last_code: Any = 0
        last_message: str = ""
        last_logid: Optional[str] = r.headers.get("X-Tt-Logid")
        raw_preview: list[str] = []

        for line in r.iter_lines(decode_unicode=True):
            if not line:
                continue
            if len(raw_preview) < 2:
                raw_preview.append(line[:160])
            try:
                chunk = json.loads(line)
            except (ValueError, TypeError):
                # 非 JSON 行忽略（极少数服务端可能混入心跳）
                continue
            if "code" in chunk:
                last_code = chunk.get("code")
            if "message" in chunk:
                last_message = chunk.get("message") or last_message
            data = chunk.get("data")
            if isinstance(data, str) and data:
                try:
                    audio_chunks.append(base64.b64decode(data))
                except Exception as e:  # pragma: no cover - 防御性
                    raise VolcTTSError(f"火山 TTS V3 返回的音频分片 base64 解码失败：{e}") from e

        if not audio_chunks:
            raise VolcTTSError(
                "火山 TTS V3 未返回任何音频数据："
                f"code={last_code!r}, message={last_message!r}, "
                f"logid={last_logid}, preview={raw_preview}"
            )

        return b"".join(audio_chunks)

    # ------------------------------------------------------------------
    @staticmethod
    def _repeat_text(text: str, read_times: int) -> str:
        n = max(1, int(read_times))
        if n == 1:
            return text
        # 重复朗读：用句点+空格连接，依赖句末自然停顿 + silence_duration
        return ". ".join([text.strip().rstrip(".") for _ in range(n)]) + "."

    @staticmethod
    def _gen_request_id() -> str:
        return f"elv-{int(time.time() * 1000)}-{uuid.uuid4().hex[:12]}"


# ----------------------------------------------------------------------
# 本地兜底音频生成（仅当火山 TTS 不可用时使用，保证录制管线可跑通）
# 生成一段带振幅包络的正弦波 WAV（非语音，但为有效音频），无任何第三方依赖。
# ----------------------------------------------------------------------
def generate_tone_wav(output_path: str | Path, duration: float = 3.0, sample_rate: int = 24000) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    n = int(duration * sample_rate)
    freq = 440.0
    frames = bytearray()
    for i in range(n):
        t = i / sample_rate
        # 简单的两音高交替 + 淡入淡出，听感不那么单调
        f = freq if (i // (sample_rate // 2)) % 2 == 0 else freq * 1.5
        env = min(1.0, t / 0.05) * min(1.0, (duration - t) / 0.1)
        env = max(0.0, env)
        val = 0.3 * env * math.sin(2 * math.pi * f * t)
        frames += struct.pack("<h", int(val * 32767))
    # WAV header
    data_size = len(frames)
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + data_size, b"WAVE",
        b"fmt ", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16,
        b"data", data_size,
    )
    out.write_bytes(header + frames)
    return out
