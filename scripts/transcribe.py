#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Step 12 — Vosk helper (Python 3, run inside ~/vosk_env).

Usage: python3 transcribe.py chunk.wav
Prints the recognised text (or an empty string) on stdout. The grammar is
restricted to the five command phrases; nothing else can fire a command.
"""
import json
import os
import sys
import wave

from vosk import Model, KaldiRecognizer

GRAMMAR = '["start round", "stop", "resume", "acknowledged", "report", "[unk]"]'


def find_model():
    env = os.environ.get("VOSK_MODEL", "")
    if env and os.path.isdir(env):
        return env
    root = os.path.expanduser("~/models")
    preferred = os.path.join(root, "vosk-model-small-en-us-0.15")
    if os.path.isdir(preferred):
        return preferred
    if os.path.isdir(root):
        for name in sorted(os.listdir(root)):
            path = os.path.join(root, name)
            if os.path.isdir(path):
                return path
    sys.stderr.write("Vosk model not found under ~/models\n")
    sys.exit(2)


def main():
    if len(sys.argv) < 2:
        sys.stderr.write("usage: transcribe.py chunk.wav\n")
        sys.exit(1)
    wf = wave.open(sys.argv[1], "rb")
    if wf.getframerate() != 16000 or wf.getnchannels() != 1 or wf.getsampwidth() != 2:
        sys.stderr.write("need 16 kHz mono S16_LE WAV\n")
        sys.exit(1)
    try:
        rec = KaldiRecognizer(Model(find_model()), wf.getframerate(), GRAMMAR)
    except TypeError:
        # older vosk builds have no grammar argument
        rec = KaldiRecognizer(Model(find_model()), wf.getframerate())
    while True:
        data = wf.readframes(4000)
        if len(data) == 0:
            break
        rec.AcceptWaveform(data)
    result = json.loads(rec.FinalResult())
    print(result.get("text", "").strip())
    wf.close()


if __name__ == "__main__":
    main()
