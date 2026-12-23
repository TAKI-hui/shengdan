# 🎄 Particle Christmas Tree（粒子圣诞树）

一个用 **Python + pygame** 写的粒子圣诞树，带开场动画、点击转场和可交互的星星祝福。

> 全部图形由代码实时计算生成，没有使用任何外部图片素材。

## 效果预览

**开场：粒子圣诞老人 + 驯鹿雪橇从左侧飞入，停在画面中央**

![开场](docs/preview_intro_sleigh.png)

**圣诞树 + 手写体 "Merry Christmas"**

![圣诞树](docs/preview_tree_text.png)

**点击树顶星星：弹出大量祝福语**

![祝福语](docs/preview_wishes.png)

## 流程

```
粒子圣诞老人驾驶雪橇飞入  →  停在画面中央  →  点击屏幕
        ↓
雪橇炸成金色粒子 + 暖色闪白  →  圣诞树自下而上汇聚
        ↓
树顶星星亮起  →  淡入 "Merry Christmas"  →  点击树顶星星
        ↓
星星脉冲 + 金色火星 + 大量中英文祝福语铺满画面
```

## 特性

- 🎅 **粒子雪橇**：圣诞老人、两头带鹿角的驯鹿、雪橇、礼物盒全部由粒子构成，腿部按正弦相位奔跑
- ✨ **点击转场**：雪橇化作粒子飞散 → 柔和闪白 → 圣诞树重新汇聚
- 🎄 **粒子圣诞树**：螺旋灯带 + 核心光点 + 地面串灯 + 飘雪 + 脉冲星星
- ⭐ **可点击的星星**：命中检测 + 鼠标手型 + 星星放大脉冲
- 🎵 **圣诞音乐**：纯代码合成《We Wish You a Merry Christmas》（音乐盒音色 + 雪橇铃铛），无限循环，M 键开关
- 💬 **祝福语**：27 句中英文祝福随机布局（预置槽位、防重复），缓慢上飘淡出
- 🎮 **交互**：旋转、缩放、暂停、截图、换种子、显示 FPS
- 🤖 **自动演示**：`--demo` 自动走完整个流程，配合 `--shots` 批量截图 / 录屏

## 运行环境

- Python 3.8+
- pygame 2.x

## 安装与运行

```bash
pip install -r requirements.txt
python particle_christmas_tree.py
```

## 操作

| 操作 | 作用 |
|---|---|
| 鼠标左键（开场） | 触发转场，进入圣诞树 |
| 鼠标左键（树场景） | 点击树顶的星星 → 弹出祝福语 |
| 鼠标拖动 | 旋转视角 |
| 滚轮 | 缩放 |
| 空格 | 暂停 / 继续 |
| S | 保存截图 `christmas_tree.png` |
| F | 显示 / 隐藏 FPS |
| M | 开关背景音乐 |
| R | 换一个随机种子重新生成树 |
| ← → | 手动旋转 |
| B | 直接触发一次祝福（调试） |
| ESC | 退出 |

## 命令行参数

```bash
python particle_christmas_tree.py                    # 正常播放
python particle_christmas_tree.py --skip-intro       # 跳过开场，直接看树
python particle_christmas_tree.py --demo             # 自动演示（自动点击）
python particle_christmas_tree.py --width 1920 --height 1080
python particle_christmas_tree.py --seed 123 --density 1.4
python particle_christmas_tree.py --no-rotate
python particle_christmas_tree.py --no-music    # 关闭音乐
```

### 无窗口渲染 / 批量截图

```bash
python particle_christmas_tree.py --headless --demo \
    --shots "3.8,8.9,11.4" --shot-dir shots
```

| 参数 | 说明 |
|---|---|
| `--width` / `--height` | 窗口尺寸，默认 1280×720 |
| `--fps` | 帧率，默认 60 |
| `--seed` | 随机种子（决定树的形态） |
| `--density` | 粒子密度倍率，默认 1.0 |
| `--frames N` | 渲染 N 帧后退出（0 = 一直运行） |
| `--save shot.png` | 退出前保存画面 |
| `--headless` | 无窗口渲染（SDL dummy 驱动） |
| `--skip-intro` | 跳过开场动画 |
| `--demo` | 自动演示：自动点击进入圣诞树并点击星星 |
| `--shots "t1,t2,..."` | 在这些时间点（秒）保存截图 |
| `--shot-dir dir` | 截图输出目录 |

## 项目结构

```
.
├── particle_christmas_tree.py   # 主程序（Python 版）
├── requirements.txt
├── LICENSE
├── README.md
├── docs/                        # 预览图
│   ├── preview_intro_sleigh.png
│   ├── preview_tree_text.png
│   └── preview_wishes.png
└── web/
    └── index.html               # 网页版（单文件 canvas，无依赖）
```

## 实现要点

1. **粒子精灵缓存**：按半径（19 档）× 颜色（7 色）× 亮度（8 级）预生成光晕精灵，绘制时批量 `blits(..., BLEND_RGB_ADD)`，一帧上万粒子也不卡。
2. **错峰出生**：树的各层粒子按高度排定出生时间，形成"自下而上生长"的效果。
3. **发光文字**：文字先渲染成位图，做两层不同半径的高斯模糊，再以加法混合叠回，得到柔和的暖色辉光。
4. **祝福语布局**：屏幕预置 24 个槽位，分配时避开当前活跃文本，防止同屏重复；文字按生命周期淡入淡出并缓慢上浮。
5. **雪橇粒子化**：圣诞老人、驯鹿、雪橇由多边形采样点云构成，驯鹿四条腿用两段骨骼+正弦相位模拟奔跑。
6. **转场**：点击瞬间对雪橇粒子采样，赋予径向速度使其爆散，同时叠加暖色闪白，随后重建树并重放出生动画。

## Web 版

`web/index.html` 是一个纯前端单文件版本（Canvas 2D，无任何依赖），双击即可在浏览器打开。

网页版与 Python 版流程一致：粒子圣诞老人雪橇开场 → 点击转场 → 圣诞树 + Merry Christmas → 点击树顶星星弹出祝福语；背景音乐由 WebAudio 实时合成（首次点击后开始播放，按 M 静音）。

如果启用了 GitHub Pages（Settings → Pages → Branch 选 main，目录选 /docs），
同一份页面会被发布到 https://<用户名>.github.io/<仓库名>/（docs/index.html 是它的副本）。

## License

MIT License，详见 [LICENSE](LICENSE)。
