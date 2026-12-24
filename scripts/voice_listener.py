#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 12 — voice_listener (ROS Melodic / Python 2.7, Zhu Xingyu).

Records 2-second 16 kHz mono WAV chunks with arecord. A chunk is transcribed
only when its RMS energy exceeds ~energy_threshold (or while push-to-talk is
held, see ~ptt_file), so room noise is not sent to Vosk. Vosk is Python-3-only,
therefore it runs in a helper process (scripts/transcribe.py) inside ~/vosk_env.

Publishes:
    speech_text   std_msgs/String
    event         std_msgs/String
"""
from __future__ import division

import audioop
import os
import subprocess
import wave

import rospy
from std_msgs.msg import String

HERE = os.path.dirname(os.path.abspath(__file__))
PY3 = os.path.expanduser("~/vosk_env/bin/python3")
TRANSCRIBE = os.path.join(HERE, "transcribe.py")
WAV = "/tmp/water_patrol_chunk.wav"
DEVNULL = open(os.devnull, "w")          # opened once: the loop runs every 2 s


def record(path, seconds, rate=16000):
    return subprocess.call(
        ["arecord", "-q", "-f", "S16_LE", "-r", str(rate), "-c", "1",
         "-d", str(seconds), path],
        stdout=DEVNULL, stderr=subprocess.STDOUT) == 0


def rms_of(path):
    try:
        wf = wave.open(path, "rb")
        data = wf.readframes(wf.getnframes())
        wf.close()
        return audioop.rms(data, 2) if data else 0
    except Exception:
        return 0


def transcribe(path):
    if not os.path.isfile(PY3):
        rospy.logerr_throttle(10, "Vosk venv missing: %s (run tools/setup_deps.sh)" % PY3)
        return ""
    try:
        out = subprocess.check_output([PY3, TRANSCRIBE, path],
                                      stderr=DEVNULL)
        return out.strip()
    except subprocess.CalledProcessError as exc:
        rospy.logwarn("transcribe.py failed: %s" % exc)
        return ""


def main():
    rospy.init_node("voice_listener")
    seconds = float(rospy.get_param("~chunk_seconds", 2))
    threshold = float(rospy.get_param("~energy_threshold", 500))
    ptt_file = rospy.get_param("~ptt_file", "")
    pub = rospy.Publisher("speech_text", String, queue_size=1)
    pub_event = rospy.Publisher("event", String, queue_size=10)
    rospy.loginfo("voice_listener ready | chunk=%.1fs threshold=%.0f" %
                  (seconds, threshold))
    while not rospy.is_shutdown():
        if ptt_file and not os.path.exists(os.path.expanduser(ptt_file)):
            rospy.sleep(0.2)
            continue
        if not record(WAV, seconds):
            rospy.logwarn_throttle(5, "arecord failed - check VM sound card / mic")
            rospy.sleep(0.5)
            continue
        energy = rms_of(WAV)
        if energy < threshold:
            continue
        text = transcribe(WAV)
        if not text or text == "[unk]":
            continue
        pub.publish(text)
        pub_event.publish("speech: '%s' (rms=%d)" % (text, energy))
        rospy.loginfo("speech_text: %s" % text)


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
