# Water-Patrol

**WOA7018 Autonomous Robotics — Final Group Project (Group C)**
**Deadline: 15 January 2027 (upload on 14 January)**

An autonomous inspection robot for water-utility sites: it walks through a
site's inspection points, reads un-networked devices by camera (ArUco point
tags, indicator-lamp colours, gauge needles), reacts to alarms by re-planning,
finds a person and reports by voice, and hands over a round summary. Voice and
gesture are the supervision channels. Full design: `proposal/new version/GroupC_proposal_v3_new.docx`.

面向水务站点的自主巡检机器人：按巡检点自主巡检，用摄像头读取未联网设备
（ArUco 点位标签、指示灯颜色、表盘指针），告警后自主改道，找到人并语音汇报，
最后生成交班小结。语音与手势是监督通道。

## Team / 团队与分工

| Member | Share | Steps (Implementation Guide) | Extra duty |
|---|---|---|---|
| Zhu Xingyu | 40% | 8–14: vision AI + speech pipeline | — |
| Cheng Da Kang | 30% | 18–22: dashboard, integration, evaluation, video, report | Overall coordination, schedule, early technical direction / 总体协调、进度把控、前期方向 |
| Luo Jia Chi | 30% | 1–7, 15–17: ROS infrastructure + autonomy core | — |

## Working agreement / 协作约定

- One 30-minute sync meeting **every Thursday evening**, chaired by Cheng Da
  Kang; each member reports: done / next / blocked.
- 每周四晚 30 分钟同步会，Cheng Da Kang 主持；其余时间有问题**随时在微信群沟通**。
- Interface changes are decided by Cheng Da Kang and written into this README
  the same day. / 接口变更由 Cheng Da Kang 裁决，当天写入本 README。

## Environment / 环境

Each member's own **laptop with built-in camera and microphone**, running
**Ubuntu 18.04 in a VMware VM** with **ROS Melodic**. No extra hardware; a USB
webcam is the only fallback if the built-in camera cannot be passed to the VM.
/ 每人笔记本自带摄像头与麦克风 + VMware 中的 Ubuntu 18.04 虚拟机 + ROS
Melodic，无需额外硬件。

Important: **ROS Melodic runs Python 2.7** — all rospy nodes use Python 2
syntax. Vosk runs in a Python 3 venv called via `subprocess` (see Detailed
Design, Step 12).

## Repository layout / 仓库结构

```
Water-Patrol/            ← clone me into ~/catkin_ws/src/water_patrol
├── package.xml          catkin package manifest
├── CMakeLists.txt       message/service/action generation
├── msg/                 Station.msg, Command.msg
├── srv/                 GetReading.srv
├── action/              RunInspection.action
├── scripts/             all ROS nodes (Py2) — owned per member, see README table
├── launch/              water_patrol.launch, full.launch
├── config/              vision.yaml (HSV ranges, gauge mapping), site_data.json
├── docs/
│   ├── evidence/        Q2/Q3 screenshots, one folder per member
│   └── evaluation.csv   Step 20 results
└── MILESTONES.md        dated milestones and risk gates
```

## Quick start / 快速开始

```bash
cd ~/catkin_ws/src
git clone <repo-url> water_patrol
cd ~/catkin_ws && catkin_make
source ~/.bashrc
roslaunch water_patrol water_patrol.launch   # camera under /water_patrol
```

## Commit convention / 提交规范

`<initials>: <what changed>` — e.g. `zxy: add aruco detector`,
`ljc: fsm transitions for alarm re-plan`, `cdk: dashboard abort route`.
Weekly tag: `week1`, `week2`, ... created at the Thursday sync.

## Milestones / 里程碑

See [MILESTONES.md](MILESTONES.md). Key gates: Vosk fallback decision by
**23 Dec**, demo scenario frozen on **31 Dec**, evaluation runs **12–13 Jan**,
upload **14 Jan**.

## Related documents / 相关文档

- Implementation Guide / 实施指南: `guides/Water-Patrol_Implementation_Guide.docx`
- Detailed Design / 详细设计: `guides/Water-Patrol_Detailed_Design.docx`
- Proposal / 提案: `proposal/new version/GroupC_proposal_v3_new.docx`

## License

Released under the [MIT License](LICENSE). / 基于 MIT 许可证开源。
