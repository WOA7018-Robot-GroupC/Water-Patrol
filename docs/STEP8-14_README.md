# Water-Patrol — Steps 8–14 交付包（朱星宇 / zxy）

面向 Group C 期末项目，依据 Implementation Guide v1.0 + Detailed Design v1.0 实现。
ROS Melodic / Ubuntu 18.04 / **Python 2.7**（rospy 节点），Py3 仅用于 Vosk 辅助进程。
本包**只新增文件**，不改动罗嘉驰已完成的 Step 1–7（msg/srv/action/CMakeLists.txt/package.xml/water_patrol.launch）。

## 文件 → Step 对照

| 文件 | Step | 说明 |
| --- | --- | --- |
| `scripts/vision_core.py` | 9–11 | 纯视觉算法（无 ROS 依赖）：ArUco/ROI/HSV/指针角度/手势分类、config 加载 |
| `config/vision.yaml` | 10, 11 | 全部阈值，唯一调参入口 |
| `scripts/point_reader.py` | 9, 10 | 订阅 `usb_cam/image_raw` → 发布 `station`（去抖、仅 id 变化发布） |
| `scripts/hand_detector.py` | 11 | `gesture`：palm/fist/thumbs_up，5 帧去抖 |
| `scripts/voice_listener.py` | 12 | Py2：arecord 2 秒块 + 能量阈值 → `speech_text` |
| `scripts/transcribe.py` | 12 | Py3（`~/vosk_env`）：Vosk 限定语法识别 |
| `scripts/intent_rules.py` | 13 | 纯逻辑关键词表（最长优先、词边界、无模糊匹配） |
| `scripts/intent_parser.py` | 13 | `speech_text` → `command`，并记 `event` |
| `scripts/speech_output.py` | 14 | `say` → sound_play / festival |
| `scripts/calibrate_vision.py` | 10 | 离线跑 20 张标定样本，输出 ok / reading 与正确率 |
| `scripts/test_intent_parser.py` | 13 | 14 条离线自测用例 |
| `launch/vision_speech.launch` | 8–14 | include 现有 1–7 launch 后加入全部 8–14 节点 |
| `launch/launch_lines_for_full.txt` | 19 | 给程大康合并进 full.launch 的节点行 + Q3 矩阵 |
| `tools/setup_deps.sh` | 8,12,14 | apt 依赖 + Vosk venv + 小模型下载 |
| `tools/check_env.sh` | 全部 | 只读环境自检（OK/FAIL 清单） |
| `tools/generate_aruco_tags.py` | 9 | 本地生成 0–4 号 4x4_50 标签 PNG 供打印 |
| `tools/verify_steps8-14.sh` | 全部 | 逐 Step 可复制的验证命令清单 |
| `docs/STEP8-14_GUIDE.md` | 全部 | 中文操作手册：准备事项、逐步验证、接口约定、Q3 证据 |

## 快速开始（Ubuntu 18.04 VM 内）

```bash
# 1) 把本包内容拷进已 clone 的 ~/catkin_ws/src/water_patrol/（不要覆盖 1–7 文件）
cd ~/catkin_ws/src/water_patrol
chmod +x scripts/*.py tools/*.sh tools/generate_aruco_tags.py

# 2) 一次性依赖
bash tools/setup_deps.sh
source /opt/ros/melodic/setup.bash && source devel/setup.bash
bash tools/check_env.sh                 # 全 OK 再继续

# 3) 打印标签 + 标定样本
python2 tools/generate_aruco_tags.py   # ~/water_patrol_tags/，100% 比例、6 cm、哑光纸
python2 scripts/test_intent_parser.py  # 14/14 passed
python2 scripts/calibrate_vision.py config/vision.yaml ~/calib_samples

# 4) 启动与验证
roslaunch water_patrol vision_speech.launch
bash tools/verify_steps8-14.sh         # 打印逐 Step 验证命令

# 5) 提交
git add scripts config launch tools docs
git commit -m "zxy: add steps 8-14 vision and speech nodes"
git push
```

## 三条硬约束

1. **Python 2.7 语法**（无 f-string）；`from __future__ import division` 已在涉及除法的脚本里。
2. **相对话题名**，节点必须放进 `<group ns="/water_patrol">`；服务调用带完整前缀。
3. **阈值只在 `config/vision.yaml`**，标定与评估相机距离/光照一致；40 张评估样本 Step 20 前封存。

## 账号与注册

整套 8–14 中只有 **GitHub 账号**直接被用到，且只在协作环节：Step 5 建私有仓库、
被程大康加为 collaborator、SSH key/PAT 认证、clone/push、`zxy: ...` 提交规范。
其它（ArUco 标签、Vosk 模型、apt/pip）全部免注册。详见 `docs/STEP8-14_GUIDE.md` 第 0 节。
