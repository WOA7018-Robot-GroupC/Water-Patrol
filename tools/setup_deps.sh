#!/bin/bash
# Water-Patrol Steps 8-14 one-shot dependency installer (run inside Ubuntu 18.04 VM).
# No GitHub account or login is needed for anything in this script.
set -e

echo "== apt packages =="
sudo apt update
sudo apt install -y \
    ros-melodic-usb-cam \
    ros-melodic-opencv-apps \
    ros-melodic-sound-play \
    festival \
    python-yaml \
    python3-venv python3-pip \
    portaudio19-dev flac v4l-utils

echo "== Python 3 venv for Vosk (18.04 system pip3 is too old) =="
if [ ! -x "$HOME/vosk_env/bin/python3" ]; then
    python3 -m venv "$HOME/vosk_env"
fi
"$HOME/vosk_env/bin/pip" install --upgrade "pip<22"
"$HOME/vosk_env/bin/pip" install vosk

echo "== Vosk small English model (~50 MB, no account needed) =="
if [ ! -d "$HOME/models/vosk-model-small-en-us-0.15" ]; then
    wget -O /tmp/vosk-model-small-en-us-0.15.zip \
        https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
    unzip -o /tmp/vosk-model-small-en-us-0.15.zip -d "$HOME/models"
else
    echo "model already present"
fi

echo "== done =="
echo "Next: tools/check_env.sh, then tools/generate_aruco_tags.py"
