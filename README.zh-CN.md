# SylSnap (`syl-snap`)

**面向 AI Agent 的毫秒级逐字音画对齐与「开口起音即现」感知校准 Skill。**

[English](README.md)

---

## 解决什么问题？

直接用语音识别（包括 Whisper `word_timestamps`）生成的逐词时间戳，经常落在**元音中后段**——尤其在句尾重音词、快嘴说唱或连读处滞后可达 `0.20–0.40s`。叠加常规字幕淡入动画后，观众会明显感到“唱完了/说完了字才出来”。

**SylSnap** 是一个**完全解耦视觉风格的 Agent Skill**：
- **只管精准的听觉—视觉时间锁点**，不写死任何字体、配色、版式或个人动效风格；
- 无论你做的是**电影级短片、歌词 MV、说唱快嘴，还是卡点播报/解说**，都可以复用同一套毫秒级对齐与验收工作流，把独特视觉审美完全保留在各自项目中。

![SylSnap 起音提前校准前后对比](assets/onset-comparison.png)

## 核心工作流

1. **16 kHz 单声道音频预处理**：强制重采样为 16 kHz 单声道 PCM WAV（规避采样率错配导致的时间轴缩放）；若混音过密且有独立伴奏，可选相位/增益对齐相减辅助观察人声能量段。
2. **定稿文本引导的离线逐词时间戳**：将定稿歌词或口播稿作为 `initial_prompt` 喂给离线 `faster-whisper`（`word_timestamps=True`、`vad_filter=False`），配合 `HF_HUB_OFFLINE=1` + `local_files_only=True` 保证本机稳定极速推理。
3. **结构对称校验与重叠接缝复核**：对歌曲/结构化重复段落按周期差 `Δt` 交叉核验；对快嘴和连读难段切 6–10 秒重叠接缝音频重点抽听。
4. **「不滞后、不抢跑」分档起音感知校准（No Lag, No Early Jump）**：
   - **硬切直出 / 打字机卡点（0 淡入，如像素 MV、UI 气泡直弹）**：仅取 **`0.00–0.04s`**（0–1 帧）极微提前量锁死声母起音，严禁盲目套用 `0.10–0.15s` 导致未开口字先跳出的“抢跑感”；
   - **带淡入/上浮动效入场（淡入 `0.06–0.15s`）**：前移 **`0.06–0.12s`** 抵消淡入爬坡，使字迹完全清晰瞬间恰好落在发声起音点；
   - **仅针对实测元音尾漂移词纠偏**：仅在试听确认 ASR 确实锚定在句尾/连读元音后段时，单点前拉 `0.15–0.30s`；
   - **利落显字预算**：需干脆卡点时入场淡入压缩至 `≤ 0.06s`（1–2 帧），并强制校验无同轨重叠。
5. **单一权威时间轴多端同步导出**：由同一份毫秒级时间轴派生标准整句 `.srt`、拆词动感 `.srt`、叠底参考 `.mp4`，以及可选的透明通道 ProRes 4444 `.mov`（纯 L-通道独立模糊 + 亮灰底零黑底压力测试），且严禁覆盖原始素材或原剪辑草稿。

## 安装使用

将 [`skills/syl-snap/`](skills/syl-snap/) 复制到你使用的 AI Agent 技能目录即可：

- **Antigravity**：`~/.gemini/config/plugins/<your-plugin>/skills/syl-snap/`
- **Devin**：`%APPDATA%\Devin\skills\syl-snap\`（Windows）或 `~/.config/devin/skills/syl-snap/`
- **Claude Code / Cursor / Codex**：将 `skills/syl-snap/SKILL.md` 放入全局或项目技能目录。

## 独立最小参考脚本

即使不通过 AI Agent，也可以直接运行脱敏参考脚本（需已安装 `ffmpeg` 与 `faster-whisper`）：

```bash
pip install faster-whisper
# 硬切直出字幕（默认 --mode hard -> 0.02s 提前量，零抢跑）
python examples/syl_snap_align.py input.mp4 --script transcript.txt --mode hard --out-dir ./out
# 带淡入动效字幕（--mode fade -> 0.08s 提前量，抵消淡入爬坡）
python examples/syl_snap_align.py input.mp4 --script transcript.txt --mode fade --out-dir ./out
```

脚本会自动抽取 16 kHz 单声道 WAV、用定稿文本引导 `faster-whisper` 逐词对齐、执行起音提前感知校准，并同步输出 `timeline.json`（单一真源时间轴）与 `aligned.srt`。

## 开源协议

[MIT](LICENSE) © 2026 Mingrui Huang
