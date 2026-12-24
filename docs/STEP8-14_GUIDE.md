# Steps 8–14 操作手册（朱星宇 / Zhu Xingyu / zxy）

依据：Group C《Water-Patrol Implementation Guide》v1.0、《Detailed Design》v1.0，
以及罗嘉驰的《Water-Patrol 开发交接》（Step 1–7 已完成）。

**范围理解**：1–7 已由罗嘉驰做好并交接（`~/catkin_ws/src/water_patrol/` 下 11 个文件、
四个自定义接口已编译可导入）。本交付包**只新增文件、不覆盖** 1–7 的任何文件；
在你已做好的 1–7 基础上，现在开始做 8–14（视觉 AI + 语音）。

---

## 0. 现在需要你「弄 / 注册」的东西

### 0.1 GitHub 账号：文档里确实直接用到了，但只在协作环节

| 位置 | 怎么用这个账号 |
| --- | --- |
| **Step 5（程大康负责）** | `git remote add origin git@github.com:<repo>/water_patrol.git`、`git push -u origin main`。这是**私有仓库**，程大康把你和罗嘉驰加为 collaborator 后，你的账号才能 clone / push。前置条件原文：「GitHub account for each member; SSH key or personal access token configured in the VM」。 |
| **Step 3 / Step 4** | 罗嘉驰把能编译的空包作为 commit #1 推上 GitHub；每人把 Q2 四张截图存到 `docs/evidence/q2_zxy_<n>.png` 并 **git commit**。 |
| **协作约定（第 9 节）** | 「每完成一步 = 一次提交 + 下次同步会演示」；提交信息格式 `zxy: <改了什么>`；程大康审阅合并、打 week1/week2 标签。 |

交接文档现状：**「罗嘉驰已加入小组 GitHub 仓库，本次成果尚未上传」「Step 5 已加入小组仓库，代码与截图待提交，尚无共享提交编号」**。
也就是说仓库已建、罗嘉驰已加入，但代码还没推上去——你要做的：

1. 没有 GitHub 账号就注册一个（免费，github.com，需要邮箱；用户名建议和 `zxy` 对得上）；
2. 把**用户名发给程大康**，让他把你加为私有仓库 collaborator（不加就 clone 不了，404/权限错误）；
3. 在 Ubuntu 虚拟机里配认证（二选一）：
   ```bash
   # SSH key（指南推荐）
   ssh-keygen -t rsa -b 4096 -C "your_github_email"
   cat ~/.ssh/id_rsa.pub        # 贴到 GitHub > Settings > SSH and GPG keys
   ssh -T git@github.com        # 应返回 Hi <username>!
   ```
   或用 Personal Access Token 走 HTTPS；
4. clone 后按 `zxy: ...` 提交本包文件，每完成一个 Step 提交一次、周四同步会演示。

> 除 GitHub 外，8–14 里**没有任何需要注册账号的服务**：
> ArUco 标签生成（chev.me/arucogen，或本包 `generate_aruco_tags.py` 本地生成）、
> Vosk 小模型下载（alphacephei.com，约 50 MB）、apt/pip 依赖安装，全部免登录。

### 0.2 先在自己电脑上复现 1–7（交接文档第 2 页，8–14 的前提）

拿到罗嘉驰的 `water_patrol` 文件夹后放进 `~/catkin_ws/src/`，每台电脑都要本地编译，
不要复制别人的 build / devel / 虚拟机快照：

```bash
source /opt/ros/melodic/setup.bash
cd ~/catkin_ws
ls src/water_patrol/package.xml       # 确认文件存在再编译
catkin_make                           # 出现 Built target water_patrol_generate_messages
source devel/setup.bash
rospack find water_patrol
python -c "from water_patrol.msg import Station, Command, RunInspectionAction; \
from water_patrol.srv import GetReading; print('Interfaces OK')"
```

导入失败先查 `python --version` 是否为 2.7、当前终端是否重新 `source devel/setup.bash`。
仅当 `rosdep resolve python-yaml` / `python-numpy` 失败时，才按交接文档补 2023 年 ROS 官方
rosdep 规则（那是本机配置，不随功能包复制）。Q2 四张截图按 `q2_zxy_<n>.png` 提交。

### 0.3 其它要提前准备（不用注册，但要动手）

- **VM 硬件**：VMware 菜单「虚拟机 > 可移动设备」把笔记本摄像头接进客户机；声卡选「使用默认主机声卡」。`ls /dev/video*`、`arecord -d 3 test.wav && aplay test.wav`、`speaker-test` 全部验证通过。罗嘉驰的内置摄像头断连，你的电脑要能出稳定视频流。
- **依赖 + Vosk**：在 VM 跑 `tools/setup_deps.sh`（apt 包、Python3 venv、Vosk 模型）。
- **打印物**：ArUco 4x4_50 标签 0–4 号、6 cm、哑光纸（或哑光胶带覆盖）；10 张指示牌（5 正常 5 异常）+ 10 张表盘图用于标定；**另 40 张打印件封存**，Step 20 前不许碰。
- **风险节点已到期**：指南要求 12 月 23 日前由程大康拍板 Vosk 是否换成 pocketsphinx。今天已是 12/24，做 Step 12 前先在群里确认这个结论，别白做。

---

## 1. 把本包放进仓库

```bash
cd ~/catkin_ws/src/water_patrol
# 把本包的 scripts/ config/ launch/ tools/ docs/ 拷进来（不要覆盖 msg/srv/action/CMakeLists.txt 等 1–7 文件）
chmod +x scripts/*.py tools/*.sh tools/generate_aruco_tags.py
catkin_make                       # 不新增 msg/srv/action，仅确认无破坏
source devel/setup.bash
bash tools/check_env.sh           # 全 OK 再开始
git add scripts config launch tools docs
git commit -m "zxy: add steps 8-14 vision and speech nodes"
git push
```

`config/vision.yaml` 是唯一的调参入口，所有阈值不在代码里硬编码。

---

## 2. 逐步执行

### Step 8 — 相机节点 + 人脸检测
依赖 `ros-melodic-usb-cam`、`ros-melodic-opencv-apps`（setup_deps.sh 已装）。
按指南用两个终端，或直接用本包的 `launch/vision_speech.launch`（已 include 1–7 的 launch，不会重复启动相机）。
预期：`rostopic hz /water_patrol/usb_cam/image_raw` 有持续帧率；`rostopic echo /water_patrol/face_detection/faces` 有人脸时出现 `faces: [x: ..., y: ...]`。
证据：`q3_zxy_image_raw.png`、`q3_zxy_face_on.png`、`q3_zxy_face_off.png`。
坑：图像发黑/花屏 → 改 `pixel_format` 为 mjpeg；`device or resource busy` → 关掉 Windows 相机应用。

### Step 9 — point_reader (1/2) ArUco
```bash
python2 tools/generate_aruco_tags.py      # 输出 ~/water_patrol_tags/，100% 比例打印、哑光纸
roslaunch water_patrol vision_speech.launch
rostopic echo /water_patrol/station
```
`scripts/point_reader.py` 用 `DICT_4X4_50`、订阅相对话题 `usb_cam/image_raw`，**连续 3 帧同 id 才确认、仅 id 变化时发布一次**（去抖），发布 `Station(id, name="point_<id>", ok, reading)`。
预期：对准任一标签 1 秒内出现对应 id；`q3_zxy_station_tag2.png`。
坑：亮面纸反光、距离不在 0.3–1 m、倾角 >45° 会检测失败；`python -c "import cv2.aruco"` 检查模块。

### Step 10 — point_reader (2/2) 颜色 + 表盘
纯视觉算法在 `scripts/vision_core.py`：标签角点定 ROI → HSV 红色两段（0–10、170–180）与绿色（40–75）统计 → `ok = 有红且无绿`；表盘取排除表圈后的最大轮廓，用矩心算 `atan2` 角度，线性映射到 `value_min..value_max`。
标定（**只用 20 张标定样本**）：
```bash
python2 scripts/calibrate_vision.py config/vision.yaml ~/calib_samples
```
直到 20 张指示牌全对、表盘读数吻合，把最终参数写回 `config/vision.yaml`。相机距离固定约 0.5 m，标定与评估光照一致。
坑：红色必须两段阈值；40 张评估样本在 Step 20 前不许动。

### Step 11 — hand_detector
`scripts/hand_detector.py`：肤色 HSV 掩膜 → 最大轮廓 → 凸包/凸缺陷 → `fist` / `palm` / `thumbs_up`；**同一标签连续 5 帧才发布、每次手势变化只发一次**（防止 PAUSED 闪烁）。
预期：`rostopic echo /water_patrol/gesture` 半秒内出正确字符串并保持稳定；每个手势录一段小视频。
坑：木桌或背景里的脸会混进肤色掩膜，背景保持纯净、必要时穿深色袖子；`skin_low/skin_high` 用自己的手在演示光线下标定。

### Step 12 — Vosk 离线语音识别
`scripts/voice_listener.py`（Py2）每 2 秒录一段 16 kHz 单声道 WAV，RMS 能量超阈值（默认 500，可用 `~energy_threshold` 调）才调 `scripts/transcribe.py`（Py3，`~/vosk_env`），语法限定为 `["start round","stop","resume","acknowledged","report","[unk]"]`。可用 `~ptt_file` 做按住说话。
验证：说 `start round`，`rostopic echo /water_patrol/speech_text` 1–2 秒内出现文本；五个词各 10 次，记录正确数（≥8/10 才算过关，否则按风险登记切 pocketsphinx）。
坑：18.04 系统 pip3 太旧装不了 vosk，必须用 venv 全路径；VM 声音延迟大，能量阈值/按住说话是必须的。

### Step 13 — intent_parser
`scripts/intent_rules.py`（纯逻辑，可离线自测）+ `scripts/intent_parser.py`（ROS 节点）：最长关键词优先、词边界匹配（`restart` 不会误触发 start），发布 `Command(verb, target="")`，同时把原文 + 解析结果发到 `event` 供视频和报告引用。
```bash
python2 scripts/test_intent_parser.py       # 14/14 passed
rostopic pub -1 /water_patrol/speech_text std_msgs/String "data: 'start round'"
rostopic echo /water_patrol/command        # verb: start
```
10 次真实语音试验逐条记录对错，供 Step 20 评估用。**不要加模糊匹配。**

### Step 14 — speech_output
`scripts/speech_output.py` 订阅 `say`，用 `SoundClient().say()` 播报；`soundplay_node.py` 是独立节点，已写进 launch。
```bash
rostopic pub -1 /water_patrol/say std_msgs/String "data: 'hello'"
```
听不到声音依次查：soundplay_node 是否运行、VM 声卡是否连接、音量。音量调一次并记下档位。festival 音色机械感可接受。

---

## 3. 与组员的接口约定（别踩）

- 所有话题用**相对名称**，节点必须放在 `<group ns="/water_patrol">` 内；调服务必须带完整前缀 `/water_patrol/get_reading`。
- `Station.id` 是 **int32**，`GetReading.point_id` 和 `Command.target` 是 **string**（`str(station.id)`）。
- 两个 `ok` 字段（Station.ok / GetReading.ok）的判定条件**仍需组内统一**：读数异常、识别失败、查询失败分别怎么表示，联调前在 README 里定下来。本包按指南实现：指示牌有红且无绿 → `ok=True`。
- 新增节点一律写进 launch（本包已给 `launch/vision_speech.launch` 和 `launch/launch_lines_for_full.txt` 供程大康 Step 19 合并），联调阶段不许手动逐个启动。
- 改接口字段必须先通知使用方，所有电脑同步后重新 `catkin_make`。

## 4. Q3 证据（Table 3 中属于 8–14 的行）

截图存 `docs/evidence/q3/`，建议命名：

| 接口 | 建议文件名 |
| --- | --- |
| `/water_patrol/usb_cam/image_raw` | `q3_zxy_image_raw.png` |
| `/water_patrol/face_detection/faces` | `q3_zxy_face_on.png` / `q3_zxy_face_off.png` |
| `/water_patrol/station` | `q3_zxy_station_tag2.png` |
| `/water_patrol/gesture` | `q3_zxy_gesture.png` |
| `/water_patrol/speech_text` | `q3_zxy_speech_text.png` |
| `/water_patrol/command` | `q3_zxy_command.png` |
| `/water_patrol/say` | `q3_zxy_say.png` |
| `/water_patrol/event` | `q3_zxy_event_log.png` |
| 节点图 | `q3_zxy_rqt_graph.png` |

## 5. 时间线

今天是 12/24，落在 **Week 2（24–30 Dec）里程碑**：
`point_reader reads tags + colours (ZXY)`、`mission_manager FSM runs with fake inputs (LJC)`、
`Vosk works or fallback chosen (ZXY/CDK)`；验收方式是周四同步会上每个模块单独演示。
每完成一个 Step = 一次 `zxy: ...` 提交 + 会上演示，没演示过的代码不合并进 main。
