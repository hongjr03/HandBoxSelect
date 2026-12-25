# Hand Box Select（小丑牌手牌框选模组）

[English](README.md) | [中文说明](README_ZH.md)

让你像在桌面框选文件一样丝滑地批量选择《小丑牌》（Balatro）手牌！  
本模组支持 **纯 Lovely 独立运行**（零 Steamodded 依赖），同时兼容 **Steamodded 1.0+**（安装 Steamodded 后可在 `Mods` 菜单直接切换各项开关，界面自动跟随游戏语言显示中/英文）。

![Hand Box Select 演示](assets/demo.gif)

---

## 和「划选（Swipe）」有什么区别？

市面上常见的多选模组大多采用「扫过即触发」的划选方式，一旦扫过头就得再点取消。**Hand Box Select** 是真正的矩形区间框选：

- **拉多了随时缩回**：选中集合实时绑定当前选框范围，框多了一缩立刻落牌。
- **视觉反馈直观**：半透明圆角选框、模式变色（**蓝色**添加 / **红色**取消 / **金色**替换或达上限）以及 `当前/上限` 胶囊计数角标。
- **整笔撤销**：左键框选途中按 `Esc` 或点击右键即可取消并恢复起手前状态。
- **抗重叠与抗抖动**：精确计算重叠卡牌的露出条带，并将纵向判定包络锁定为静息与抬起位置的并集，防止卡牌抬起后闪烁抖动。
- **不破坏原版规则**：保护 **天蓝铃铛（Cerulean Bell）** 强制选中的牌；短按右键仍保持原版「取消全选」；自动避开商店、暂停、弹窗及结算动画状态。

---

## 操作方式

| 操作 | 效果 |
| :--- | :--- |
| **空白处左键拖拽** | 拉框选择经过的手牌 |
| **任意位置右键拖拽** | 即使鼠标直接在手牌上起手也可以直接框选 |
| **短按右键** | 保留原版行为：取消选中全部手牌 |
| **Shift + 左键拖拽** | 在手牌上起手也能框选，不触发拖动换位（短按仍正常选/取消单张牌） |
| **智能反选（默认）** | 若框到的牌在起手前**全部已选中**，自动切为「红色取消选中」；否则为「蓝色添加」 |
| **Ctrl + 拖拽** | 「金色替换模式」：只选中本次框到的牌（自动保留天蓝铃铛强制选中的牌） |
| **Alt + 拖拽** | 强制「红色取消选中」模式 |
| **Esc / 左键拖拽中按右键** | 取消本次框选并恢复起手前状态 |

### 适用场景
- `选牌出牌 (SELECTING_HAND)`、`塔罗包 (TAROT_PACK)`、`幻灵包 (SPECTRAL_PACK)`、`模组卡包 (SMODS_BOOSTER_OPENED)`。

---

## 与 Handy 的兼容说明

如果你同时安装了 **[Handy (HandyBalatro)](https://github.com/SleepyG11/HandyBalatro)**，请在 `Mods → Handy` 中关闭 **`Hand selection`** 选项，避免两个模组同时争抢鼠标拖拽输入。关闭后短按右键仍会保留原版取消全选。

---

## 安装方法

1. **安装 [Lovely Injector](https://github.com/ethangreen-dev/lovely-injector/releases)**（仅需一次）：
   - 下载 Windows 版压缩包，将其中的 `winmm.dll`（Lovely `v0.10.0+`；旧版为 `version.dll`）解压到 Balatro 游戏根目录（与 `Balatro.exe` 同级）。
2. **安装本模组**：
   - **手动 / GitHub / NexusMods**：将 `HandBoxSelect` 文件夹解压到：
     ```text
     %APPDATA%\Balatro\Mods\HandBoxSelect\
     ```
     （确保 `lovely.toml`、`box_select.lua`、`config.lua`、`main.lua`、`mod.json` 直接位于 `Mods\HandBoxSelect\` 下，不要多套一层文件夹。）
   - **Thunderstore**：直接使用 Mod 管理器一键安装。
3. **启动游戏即可使用**。

---

## 自定义配置

- **纯 Lovely 用户**：直接编辑 `HandBoxSelect\config.lua`（可调整拖拽阈值、实时预览、计数角标、音效、选框线条与颜色等）。
- **Steamodded 1.0+ 用户**：游戏内打开 `Mods → Hand Box Select → Config` 即可切换各项开关。

---

## 许可证

[MIT](LICENSE)
