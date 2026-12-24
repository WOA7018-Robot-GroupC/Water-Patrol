# Steps 15–17 操作手册（自主核心 / 原 Luo Jia Chi 分工）

本包按《Water-Patrol Implementation Guide》v1.0 与《Detailed Design》实现 **Step 15、16、17**。
指南中这三步的负责人是 **Luo Jia Chi（罗嘉驰）**，本次与 8–14 一起交付，代码风格、命名空间与提交前缀沿用 `zxy:`，不改动 1–7 的任何文件。

## 1. 交付文件

| Step | 文件 | 作用 |
| --- | --- | --- |
| 15 | `scripts/mission_manager.py` | FSM + `mission` action server + `abort` 服务，发布 state / event / say / cmd_vel |
| 15 | `scripts/mission_core.py` | 纯 Python 状态机核心（无 rospy），可在 Windows 上离线自测 |
| 16 | `scripts/telemetry_bridge.py` | 扮演已建成 Web 平台，提供 `get_reading` 服务，读 `config/site_data.json` |
| 16 | `scripts/alarm_simulator.py` | 每轮在 TRAVELLING 后 ~20 s 发**一条** `alarm` |
| 17 | `scripts/base_simulator.py` | 10 Hz 积分 `cmd_vel`，到站发 `nav_status: arrived:<id>` |
| 配套 | `launch/autonomy.launch` | include 现有 1–7 launch 一次 + 4 个节点 |
| 配套 | `CMakeLists.txt` | 取消 4 个节点的 `catkin_install_python` 注释（Step 18 的 web_dashboard 仍留给程大康） |
| 配套 | `tools/verify_steps15-17.sh` | 逐项验证命令清单（VM 里复制粘贴） |
| 配套 | `tools/mission_fsm_selftest.py` | 离线 FSM 自测，44 项 |
| 配套 | `launch/launch_lines_for_full.txt` | 给程大康 Step 19 合并 `full.launch` 的节点行 |

## 2. 接口对齐（Detailed Design Table 2）

均为相对话题名，launch 里放在 `<group ns="/water_patrol">` 下：

| 接口 | 类型 | 方向 |
| --- | --- | --- |
| `command` | `water_patrol/Command` | intent_parser → mission_manager |
| `station` | `water_patrol/Station` | point_reader → mission_manager |
| `gesture` | `std_msgs/String` | hand_detector → mission_manager |
| `alarm` | `std_msgs/String` | alarm_simulator → mission_manager |
| `nav_status` | `std_msgs/String` | base_simulator → mission_manager |
| `state` / `event` / `say` | `std_msgs/String` | mission_manager → dashboard / speech_output |
| `cmd_vel` | `geometry_msgs/Twist` | mission_manager → base_simulator |
| `get_reading` | `water_patrol/GetReading` | mission_manager → telemetry_bridge（服务） |
| `abort` | `std_srvs/Trigger` | dashboard → mission_manager（服务） |
| `mission` | `water_patrol/RunInspectionAction` | 用户 → mission_manager（动作） |

`config/site_data.json`（罗嘉驰 Step 6 已建）的 `id` 是字符串 `"1".."5"`，`Station.id` 是 `int32`，`GetReading.point_id` 是 `string`；代码内部统一 `str()` 比较，避免类型不一致。

## 3. 状态转移表（与 Detailed Design Step 15 一致）

| 当前 | 事件 | 下一状态 |
| --- | --- | --- |
| IDLE | `start` | TRAVELLING（载入 site_data 全部点位） |
| TRAVELLING / ALERTING | `nav_status arrived` | INSPECTING |
| INSPECTING | 记录一条 Station 且队列非空 | TRAVELLING |
| INSPECTING | 最后一点 | REPORTING → 延时 1 s → IDLE |
| TRAVELLING / INSPECTING | `alarm` | ALERTING（告警点插到队首） |
| ALERTING | `ack` | TRAVELLING（无剩余点则 REPORTING） |
| 任意 | `stop` / 手势 `palm` | PAUSED |
| PAUSED | `resume` | 原状态 |
| 任意 | `abort` 服务 | IDLE |

其它细节：`report` 动词可直接进 REPORTING；手势 `thumbs_up` 映射为 `ack`；重复动词 0.5 s 内忽略；每次转移都发布 `state` 和一条 `event`；`say` 发布 `next: <name>` / `inspect: <name>` / `alarm at <name>` / `report: ...`；动作结果 `"N points, M alarms, K ok"`。

**交叉核对**：INSPECTING 收到 Station 时调用 `get_reading` 服务，把平台值与摄像头读数一起写进 event，差值 >0.01 记 `(mismatch)`；服务不可用时只告警不阻塞 FSM。

## 4. 在 VM 里怎么跑

前提：Ubuntu 18.04 + ROS Melodic、`catkin_make` 通过、`source devel/setup.bash`、四个接口 import 出 `Interfaces OK`（1–7 交接文档第 2 页）。

```bash
cd ~/catkin_ws/src/water_patrol
chmod +x scripts/*.py tools/*.sh
roslaunch water_patrol autonomy.launch             # 单独跑 15–17（含相机）
roslaunch water_patrol autonomy.launch include_camera:=false   # 已跑 vision_speech.launch 时用
```

**相机只能启动一次**：`autonomy.launch` 和 `vision_speech.launch` 都 include 了 `water_patrol.launch`。同时跑两个就会重复起 `usb_cam`。程大康 Step 19 做 `full.launch` 时应只 include 一次，再从 `launch/launch_lines_for_full.txt` 复制全部 `<node>` 行。

参数（launch 内已给默认值）：

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `~site_file` | `$(find water_patrol)/config/site_data.json` | 点位数据 |
| `~travel_speed` | 0.2 | TRAVELLING 时 cmd_vel.linear.x (m/s) |
| `~strict_arrival` | false | true 时只接受 id 与当前目标一致的 arrived |
| `~service_timeout` | 0.5 | get_reading 调用超时（秒） |
| `~alarm_delay` / `~alarm_text` | 20 / `gate hoist stuck` | 演示告警 |
| `~per_round` / `~once` | true / false | 每轮一条；`once=true` 改为启动后只发一次 |
| `~time_scale` | 5 | 演示倍速，**视频里要注明** |
| `~loop` | false | 走完 5 站是否循环（评估 20 轮时可开） |

## 5. 逐项验证

完整命令见 `tools/verify_steps15-17.sh`（`bash tools/verify_steps15-17.sh` 打印，逐条粘贴）。核心几步：

```bash
# FSM：只用手动 pub 走完整轮
rostopic pub -1 /water_patrol/command water_patrol/Command "verb: 'start' target: ''"
rostopic pub -1 /water_patrol/nav_status std_msgs/String "data: 'arrived:1'"
rostopic pub -1 /water_patrol/station water_patrol/Station "id: 1 name: 'pressure gauge' reading: 0.62 ok: true"
# 期望 state: IDLE -> TRAVELLING -> INSPECTING -> ... -> REPORTING -> IDLE

# 服务（必须带完整命名空间）
rosservice call /water_patrol/get_reading "point_id: '1'"     # value: 0.62, ok: True
rosservice call /water_patrol/abort                           # success: True, FSM -> IDLE

# 告警改道（接真实视觉节点之前先测）
rostopic pub -1 /water_patrol/alarm std_msgs/String "data: 'gate hoist stuck'"
# 期望 ALERTING，队列头为 gate hoist (id 3)

# 底座闭环
rostopic pub -r 10 /water_patrol/cmd_vel geometry_msgs/Twist \
  "linear: {x: 0.2, y: 0.0, z: 0.0} angular: {x: 0.0, y: 0.0, z: 0.0}"
rostopic echo /water_patrol/nav_status                         # moving -> arrived:1 ... arrived:5
```

**离线自测**（本机 Windows 就能跑，无需 ROS）：

```bash
python tools/mission_fsm_selftest.py     # 44 passed, 0 failed
```

## 6. Q3 证据（存 `docs/evidence/q3/`）

`q3_zxy_state.png`、`q3_zxy_event.png`、`q3_zxy_say.png`、`q3_zxy_cmd_vel.png`、`q3_zxy_nav_status.png`、`q3_zxy_get_reading.png`、`q3_zxy_alarm.png`、`q3_zxy_mission_action.png`、`q3_zxy_rqt_graph.png`。
按指南 Step 19，接口测试矩阵（Table 3）的填写与归档由程大康统筹；Step 20 的准确率数据在 1 月 12–13 日全员一起跑。

## 7. 常见坑

- **服务漏命名空间**：`rosservice call get_reading` 会失败，必须 `/water_patrol/get_reading`。
- **告警多发**：`alarm_simulator` 默认 `per_round=true`，每轮只发一条；PAUSED 会取消待发定时器。
- **Python 2 整数除法**：`base_simulator.py` 已 `from __future__ import division`。
- **两个 launch 同时 include 相机**：用 `include_camera:=false` 或等 Step 19 的 `full.launch`。
- **cmd_vel 要持续发**：`mission_manager` 10 Hz 发 Twist，非行进状态发 `linear.x=0`，让 base_simulator 停下；手动 pub 要用 `-r 10`。
- **事件重复**：0.5 s 内同一 verb 会被忽略，避免 `start` 连发两次重开一轮。
