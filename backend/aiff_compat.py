#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AIFF 头信息读取（纯标准库，无 aifc 依赖）。

Python 3.13 起移除了标准库 ``aifc``（PEP 594），而播报脚本只需要从
AIFF/AIFC 头里读出帧率与帧数来估算音频时长，无需系统工具或第三方库。
本模块只解析 FORM / COMM / SSND 三个基本块，采样率按 IEEE 754 80 位
扩展浮点解析；不能识别时抛 ValueError，由调用方降级到默认超时。

``write_aiff`` 提供一个极小的未压缩 AIFF 写入器，供离线回归测试造样本。
"""

from __future__ import annotations

import math
import struct
from pathlib import Path


def _extended_to_float(raw: bytes) -> float:
    """把 80 位扩展浮点（1 符号 + 15 指数 + 64 有效位）转成 float。"""
    if len(raw) != 10:
        raise ValueError("AIFF 采样率字段长度异常")
    exponent = int.from_bytes(raw[:2], "big") & 0x7FFF
    mantissa = int.from_bytes(raw[2:], "big")
    if not exponent:
        return 0.0
    return mantissa * (2.0 ** (exponent - 16383 - 63))


def _float_to_extended(value: float) -> bytes:
    if value <= 0 or not math.isfinite(value):
        raise ValueError("AIFF 采样率必须为正数")
    exponent = math.floor(math.log2(value))
    mantissa = round(value * (2.0 ** (63 - exponent)))
    while mantissa >= 1 << 64:
        mantissa //= 2
        exponent += 1
    while mantissa < 1 << 63:
        mantissa *= 2
        exponent -= 1
    biased = exponent + 16383
    if not 0 < biased < 0x7FFF:
        raise ValueError("AIFF 采样率超出可表示范围")
    return struct.pack(">H", biased) + mantissa.to_bytes(8, "big")


def _chunk(cid: bytes, data: bytes) -> bytes:
    # AIFF 块按偶数字节对齐
    return cid + struct.pack(">I", len(data)) + data + (b"\0" if len(data) & 1 else b"")


def read_info(path) -> dict:
    """返回 channels / sampwidth / framerate / nframes / duration。"""
    with open(path, "rb") as fh:
        head = fh.read(12)
        if len(head) < 12 or head[:4] != b"FORM" or head[8:] not in (b"AIFF", b"AIFC"):
            raise ValueError("不是 AIFF/AIFC 文件")
        end = 8 + struct.unpack(">I", head[4:8])[0]
        comm = None
        while fh.tell() < end:
            header = fh.read(8)
            if len(header) < 8:
                break
            cid, size = struct.unpack(">4sI", header)
            start = fh.tell()
            if cid == b"COMM":
                raw = fh.read(min(size, 18))
                if len(raw) < 18:
                    raise ValueError("AIFF COMM 块不完整")
                channels, nframes, bits = struct.unpack(">HIH", raw[:8])
                comm = {"channels": channels, "sampwidth": bits // 8,
                        "framerate": _extended_to_float(raw[8:18]), "nframes": nframes}
            fh.seek(start + size + (size & 1))
    if not comm or not comm["framerate"] or comm["nframes"] <= 0:
        raise ValueError("AIFF 缺少有效的 COMM 信息")
    comm["duration"] = comm["nframes"] / comm["framerate"]
    return comm


def duration(path) -> float:
    """AIFF 音频时长（秒）。"""
    return read_info(path)["duration"]


def write_aiff(path, frames: bytes, *, channels: int = 1,
               sampwidth: int = 2, framerate: float = 44100) -> None:
    """写未压缩 AIFF（大端整数样本），用于离线测试造样本。"""
    if sampwidth not in (1, 2, 3, 4) or channels < 1:
        raise ValueError("不支持的声道数或采样宽度")
    per_frame = channels * sampwidth
    nframes = len(frames) // per_frame
    comm = struct.pack(">HIH", channels, nframes, sampwidth * 8) + _float_to_extended(framerate)
    ssnd = struct.pack(">II", 0, 0) + frames[:nframes * per_frame]
    body = b"AIFF" + _chunk(b"COMM", comm) + _chunk(b"SSND", ssnd)
    Path(path).write_bytes(b"FORM" + struct.pack(">I", len(body)) + body)
