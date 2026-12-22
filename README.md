# Dome 九宫格拼图

一个用 Python 和 Pygame 编写的 3×3 九宫格拼图小游戏。既可以直接玩彩色色块，也可以导入自己的图片，把图片切成九块，在还原过程中找回被隐藏的最后一块。

![游戏界面预览](docs/preview.png)

## 下载

- **Windows x64 可执行版**：[DomePuzzle-v1.0.0-Windows-x64.zip](https://github.com/sj6688/dome-puzzle/releases/download/v1.0.0/DomePuzzle-v1.0.0-Windows-x64.zip)
- **校验文件**：[DomePuzzle-v1.0.0-Windows-x64.zip.sha256](https://github.com/sj6688/dome-puzzle/releases/download/v1.0.0/DomePuzzle-v1.0.0-Windows-x64.zip.sha256)

解压后双击 `DomePuzzle.exe` 即可游玩。也可以按照下面的“快速开始”直接运行源码。

## 功能

- **3×3 九宫格**：八个图块、一个空位，使用方向键移动图块。
- **自定义图片**：通过按钮或 `I` 键选择本地图片，自动居中裁剪为正方形并切成九块。
- **保证可解**：随机隐藏一块后，只通过与空位交换来洗牌，因此每次生成的棋盘都有解。
- **完成检测**：其余图块全部回到正确位置后，自动补上缺失图块并显示完成提示。
- **重新开始**：按 `R` 键或点击按钮，用当前图片重新洗牌；导入新图片后自动开始新一局。
- **中文路径支持**：先用 NumPy 读取图片字节，再用 OpenCV 解码，可读取含中文字符的路径。

## 运行环境

- Windows 10/11（已在 Windows 上验证）
- Python 3.10 或更高版本（开发环境为 Python 3.13）
- Tk 8.6（Windows 版 Python 一般自带；用于打开图片选择窗口）

## 快速开始

```powershell
# 在项目根目录创建并激活虚拟环境
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 安装依赖并启动
python -m pip install -r requirements.txt
python dome.py
```

macOS / Linux 的虚拟环境激活命令为 `source .venv/bin/activate`；如果系统缺少 Tk，需要另外安装（例如 Debian/Ubuntu 上的 `python3-tk`）。本项目主要在 Windows 上测试，非 Windows 系统下中文字体可能回退为默认字体。

## 操作说明

| 操作 | 按键 / 位置 | 说明 |
| --- | --- | --- |
| 导入图片 | `I` 或左上角“导入图片”按钮 | 支持的格式：PNG、JPG、JPEG、BMP、GIF、TIF、TIFF |
| 开始 / 重置 | `R` 或“开始 / 重置”按钮 | 使用当前图片重新洗牌并随机隐藏一块 |
| 移动图块 | `←` `→` `↑` `↓` | 让与空位相邻的图块移入空位 |

## 玩法说明

1. 启动后默认使用九种颜色作为图块，其中一块被隐藏为空位。
2. 按方向键移动图块，目标是把每种颜色 / 每个图块放回它最初的位置。
3. 当除空位外的八个图块都回到正确位置时，游戏会把之前隐藏的图块补回，显示“完成！游戏结束。”。
4. 点击“导入图片”可以换成自己的照片。请尽量选择细节丰富、主体明显的正方形图片，拼图效果更好。

## 项目结构

```text
.
├─ dome.py                  # 游戏入口：界面、移动规则、洗牌与完成检测
├─ DomePuzzle.spec          # PyInstaller 打包配置
├─ requirements.txt         # 运行依赖
├─ requirements-build.txt   # 打包 Windows 可执行文件的依赖
├─ .gitignore               # 忽略虚拟环境、构建产物等
├─ docs/
│  └─ preview.png           # 游戏界面预览
└─ legacy/
   └─ dome.py.bak           # 最早的三个方块移动原型（仅作留存）
```

## 打包 Windows 可执行文件

发布压缩包中的 `DomePuzzle.exe` 由 PyInstaller 生成，双击即可运行，不需要另外安装 Python。若要从源码重新打包：

```powershell
python -m pip install -r requirements-build.txt
pyinstaller --noconfirm --clean DomePuzzle.spec
```

生成的可执行文件位于 `dist\DomePuzzle.exe`，属于单文件窗口程序。首次启动时单文件程序需要先解压运行库，可能会比直接运行源码慢几秒。

## 许可证

当前未指定开源许可证。
