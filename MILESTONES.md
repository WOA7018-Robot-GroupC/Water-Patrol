# Milestones / 里程碑

Review at every Thursday sync; update the status column there.
每周四同步会更新状态列。

| # | Window | Deliverable | Owner | Status |
|---|---|---|---|---|
| 1 | by 2026-12-23 | Steps 1–7: VM + ROS + catkin + package + msg/srv/action + camera launch; Q2 evidence committed; **Vosk risk-gate trial done** | Luo Jia Chi (infra) + Zhu Xingyu (Vosk trial) | ☐ |
| 2 | by 2026-12-27 | Steps 8–14: face / ArUco / indicator+gauge / gesture / Vosk / intent / TTS working individually | Zhu Xingyu | ☐ |
| 3 | by 2026-12-31 | Steps 15–18: FSM + telemetry/alarm/base simulator + dashboard; **demo scenario frozen — bug fixes only after this date** | Luo Jia Chi + Cheng Da Kang | ☐ |
| 4 | by 2027-01-03 | Step 19: full.launch integration, interface test matrix complete (Q3 evidence) | all, Cheng Da Kang chairs | ☐ |
| 5 | 2027-01-12/13 | Step 20: evaluation runs → docs/evaluation.csv | all, Cheng Da Kang records | ☐ |
| 6 | by 2027-01-14 | Steps 21–22: video, final report, code zip tagged `final`, uploaded | Cheng Da Kang assembles, all review | ☐ |
| 7 | 2027-01-15 | Course deadline — nothing is uploaded on this day | — | — |

Risk gates (owned by Cheng Da Kang, decisions written into README the same day):

- **23 Dec** — Vosk unreliable (< 8/10 per command word) → switch to
  `ros-melodic-pocketsphinx`.
- **VM too slow for the demo** → close heavy nodes; record the video on the
  host Windows, not inside the VM.
- **Built-in camera invisible in the VM** → single USB webcam fallback.
