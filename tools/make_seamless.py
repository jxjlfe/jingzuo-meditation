#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把真实环境音做成首尾内容连续的无缝循环文件。

原理：输出长度 L-F。输出的开头 F 秒 = 原音频尾部 F 秒(渐弱) + 原音频开头 F 秒(渐强)；
输出剩余部分 = 原音频[F : L-F]。
于是 输出末尾 = 原音频[L-F]，输出开头 = 原音频[L-F]，循环点内容连续；
输出内部 F 秒处 = 原音频[F]，与后半段衔接也连续。等功率(cos/sin)交叉淡化保证音量不凹陷。
"""
import os
import subprocess
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "audio", "src")
OUT = os.path.join(ROOT, "audio", "out", "bg")
TMP = "/tmp/jz_seamless"
FADE_SEC = 5.0
VOL = 0.82
MIN_SEC = 170.0  # 短素材先自我交叉拼接延长到此长度，减少循环频率

# (来源编号, 输出名, 目标最小时长秒；None 表示用全局 MIN_SEC)
MAP = [
    ("1247", "rain", None),
    ("1249", "softrain", None),
    ("2472", "forest", None),
    ("61", "stream", None),
    ("1189", "sea", None),
    ("1789", "night", None),
]


def read_wav(path):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    data = np.frombuffer(raw, dtype=np.int16).reshape(-1, ch)
    return data, sr, ch, sw


def write_wav(path, data, sr, ch, sw):
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(sw)
        w.setframerate(sr)
        w.writeframes(np.asarray(data, dtype=np.int16).tobytes())


def make_seamless(data, sr, fade_sec):
    F = int(sr * fade_sec)
    L = len(data)
    if L < F * 3:
        F = L // 4
    tail = data[L - F:].astype(np.float32)
    head = data[:F].astype(np.float32)
    body = data[F:L - F].astype(np.float32)

    t = np.linspace(0.0, np.pi / 2.0, F, dtype=np.float32)
    w_out = np.cos(t)
    w_in = np.sin(t)
    if data.ndim == 2:
        w_out = w_out[:, None]
        w_in = w_in[:, None]

    mix = tail * w_out + head * w_in
    return np.concatenate([mix, body], axis=0)


def extend_and_seamless(data, sr, fade_sec, min_sec):
    """短素材先自我延长到 min_sec，再做首尾无缝。
    循环单元 unit 本身首尾内容连续，重复拼接后接缝也连续；
    最后整体再做一次无缝，确保最终文件首尾相接。"""
    unit = make_seamless(data, sr, fade_sec)
    target = int(sr * min_sec)
    if len(unit) < target:
        reps = int(np.ceil(target / float(len(unit))))
        unit = np.concatenate([unit] * reps, axis=0)
    return make_seamless(unit, sr, fade_sec)


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    for item in MAP:
        src_id, name, target_min = item
        wav_in = os.path.join(TMP, name + "_in.wav")
        wav_out = os.path.join(TMP, name + "_out.wav")
        dst = os.path.join(OUT, name + ".mp3")
        subprocess.run([
            "ffmpeg", "-nostdin", "-y", "-v", "error",
            "-i", os.path.join(SRC, src_id + ".mp3"),
            "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", wav_in,
        ], check=True)

        data, sr, ch, sw = read_wav(wav_in)
        target = target_min if target_min else MIN_SEC
        result = extend_and_seamless(data, sr, FADE_SEC, target) * VOL
        write_wav(wav_out, result, sr, ch, sw)

        subprocess.run([
            "ffmpeg", "-nostdin", "-y", "-v", "error",
            "-i", wav_out,
            "-c:a", "libmp3lame", "-b:a", "96k", "-ar", "44100", "-ac", "2",
            dst,
        ], check=True)
        print("%-10s %6.1fs -> %6.1fs  %s" % (
            name, len(data) / sr, len(result) / sr,
            os.path.basename(dst)))


if __name__ == "__main__":
    main()
