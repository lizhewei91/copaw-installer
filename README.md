# CoPaw Installer

基于 [CoPaw](https://github.com/agentscope-ai/CoPaw) 0.0.3 版本构建的 Windows 一键安装包与图形化管理工具。

---

## 目录

- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [CoPaw-SetUp.exe 安装程序](#copaw-setupexe-安装程序)
- [CoPaw Manager 管理界面](#copaw-manager-管理界面)
- [开发指南](#开发指南)
- [构建说明](#构建说明)
- [测试](#测试)

---

## 项目结构

```
copaw-installer/
├── source/
│   └── CoPaw-0.0.3/            # CoPaw 原始源码（不修改）
│
├── copaw_manager/              # 管理界面应用
│   ├── core/
│   │   ├── config.py           # 配置管理
│   │   ├── service.py          # 服务启停与日志
│   │   └── health.py           # 健康检测
│   └── ui/
│       └── main_window.py      # 主窗口 UI
│
├── installer/                  # 安装程序应用
│   ├── core/
│   │   ├── detect.py           # 检测已安装状态
│   │   ├── installer.py        # 安装逻辑
│   │   ├── uninstaller.py      # 卸载逻辑
│   │   └── shortcuts.py        # 快捷方式管理
│   └── ui/
│       └── installer_window.py # 安装向导 UI
│
├── build/
│   ├── manager.spec            # PyInstaller 打包配置（管理器）
│   ├── setup.spec              # PyInstaller 打包配置（安装包）
│   ├── build_all.ps1           # 一键构建脚本
│   └── build_manager_only.ps1  # 仅构建管理器
│
├── dist/
│   ├── CoPaw-SetUp.exe         # 最终安装包（单文件）
│   └── copaw-manager/          # 管理器可执行文件目录
│
├── tests/
│   └── test_phase4_integration.py  # 集成测试
│
├── copaw_manager_run.py        # 管理器入口（PyInstaller 用）
├── copaw_setup_run.py          # 安装包入口（PyInstaller 用）
└── assets/
    └── copaw.ico               # 应用图标（可选）
```

---

## 快速开始

### 用户安装

1. 下载 `dist/CoPaw-SetUp.exe`
2. 双击运行，按向导完成安装
3. 安装完成后，桌面出现 **CoPaw Manager** 快捷方式
4. 通过管理界面启动服务，然后前往 CoPaw 控制台配置 LLM 提供商

### 开发者本地运行

```bash
# 克隆或进入项目目录
cd copaw-installer

# 安装依赖
pip install customtkinter psutil requests

# 运行管理界面
python copaw_manager_run.py

# 运行安装程序
python copaw_setup_run.py
```

---

## CoPaw-SetUp.exe 安装程序

### 安装流程

```
启动
  │
  ▼
检测已安装？
  │               │
已安装           未安装
  │               │
  ▼               ▼
已安装页面      欢迎页面
（提供卸载）       │
                   ▼
              安装选项页
              · 自定义安装路径
              · 是否创建桌面快捷方式
                   │
                   ▼
              安装进度页
              · 实时进度条
              · 详细步骤日志
                   │
                   ▼
              完成页面
              · 立即启动管理界面
```

### 安装步骤说明

| 步骤 | 内容 |
|------|------|
| 1 | 检查系统环境，创建安装目录 |
| 2 | 安装/检测 `uv` 包管理器 |
| 3 | 创建 Python 3.12 虚拟环境 |
| 4 | 安装 CoPaw 及全部依赖（从本地源码或 PyPI）|
| 5 | 执行 `copaw init --defaults --accept-security` 初始化 |
| 6 | 部署 copaw-manager.exe 到安装目录 |
| 7 | 创建桌面 / 开始菜单快捷方式 |
| 8 | 写入注册表，记录安装信息 |

### 已安装时的行为

检测到已安装后，安装程序将：
- 显示当前安装路径和版本
- 提供 **启动管理界面** 按钮
- 提供 **一键卸载** 按钮，卸载内容包括：
  - 停止正在运行的 copaw 服务
  - 删除 Python 虚拟环境（`{install_dir}/venv`）
  - 删除 CoPaw 应用数据（`%APPDATA%\CoPaw\`）
  - 删除桌面 / 开始菜单快捷方式
  - 清除注册表安装记录
  - 从用户 PATH 中移除 CoPaw bin 目录

---

## CoPaw Manager 管理界面

### 界面预览

```
┌─────────────────────────────────────────────────────────┐
│  🐾  CoPaw Manager                        ● 运行中      │
├─────────────────────────────────────────────────────────┤
│  [▶ 启动服务]  [■ 停止服务]  [⚡ 健康检测]  [🌐 控制台] │
│                              http://127.0.0.1:8088       │
├─────────────────────────────────────────────────────────┤
│  [📋 服务日志]   [❤ 健康检测]                            │
│                                                          │
│  2024-01-15 10:30:01  INFO  CoPaw started               │
│  2024-01-15 10:30:02  INFO  API listening :8088         │
│  2024-01-15 10:30:05  INFO  Agent initialized           │
│                                                          │
│  [清空]                             [自动滚动 ✓]        │
└─────────────────────────────────────────────────────────┘
```

### 四大功能

#### 1. 启动服务

点击 **▶ 启动服务** 按钮，管理器将：
- 调用 `{install_dir}/venv/Scripts/copaw.exe app --host 127.0.0.1 --port 8088`
- 将进程 PID 写入 `%APPDATA%\CoPaw\copaw.pid`，支持跨进程状态跟踪
- 将服务输出实时显示在日志面板中

#### 2. 停止服务

点击 **■ 停止服务** 按钮，管理器将：
- 向服务进程发送 `SIGTERM`，等待最多 8 秒
- 超时则强制 `SIGKILL`
- 通过 PID 文件确保进程被完全终止

#### 3. 查看服务日志

**服务日志** 标签页实时显示 copaw 服务的 stdout / stderr 输出：
- 每条日志自动附加时间戳
- 支持 **自动滚动**（可关闭）
- 支持 **清空日志**
- 默认保留最近 2000 行，防止内存过大

#### 4. 健康检测

**健康检测** 标签页通过 HTTP 请求检测服务状态：
- 检测地址：`GET http://127.0.0.1:8088/api/version`
- 显示：服务状态 / CoPaw 版本 / 响应时间 / 检测时间
- 支持手动点击检测，或开启 **每 10 秒自动检测**

### 配置文件

管理器配置存储于 `%APPDATA%\CoPaw\manager_config.json`：

```json
{
  "install_dir": "C:\\Users\\用户名\\.copaw",
  "host": "127.0.0.1",
  "port": 8088,
  "auto_start": false,
  "log_max_lines": 2000
}
```

---

## 开发指南

### 环境要求

| 组件 | 版本要求 |
|------|---------|
| Python | 3.10+ |
| customtkinter | >= 5.2.0 |
| psutil | >= 5.9.0 |
| requests | >= 2.28.0 |
| PyInstaller | >= 6.0（仅构建时需要）|

### 安装开发依赖

```bash
pip install customtkinter psutil requests pyinstaller
```

### 模块说明

#### `copaw_manager/core/config.py`

管理器配置读写，支持从 JSON 文件持久化，提供以下属性：

```python
cfg = get_config()
cfg.install_dir    # Path: CoPaw 安装目录
cfg.host           # str: 服务监听地址
cfg.port           # int: 服务监听端口
cfg.auto_start     # bool: 是否自动启动服务
cfg.get_copaw_exe()       # -> Path
cfg.get_service_url()     # -> "http://host:port"
```

#### `copaw_manager/core/service.py`

服务生命周期管理：

```python
svc = CopawService(config)
svc.start()          # 启动服务，返回 bool
svc.stop()           # 停止服务，返回 bool
svc.is_running()     # 返回 bool
svc.get_status()     # 返回 ServiceStatus 常量
svc.get_new_logs()   # 返回自上次调用以来的新日志列表
```

#### `copaw_manager/core/health.py`

健康检测：

```python
result = check_health("127.0.0.1", 8088, timeout=5.0)
result.ok           # bool
result.status_code  # int | None
result.response_ms  # float
result.version      # str | None
result.message      # str（人类可读的状态描述）
```

#### `installer/core/detect.py`

安装检测（注册表 → JSON 文件 → 默认路径，三重检测）：

```python
is_installed()           # -> bool
get_install_info()       # -> dict | None
write_install_info(dir, version)  # 写入安装记录
delete_install_info()    # 清除安装记录
```

---

## 构建说明

### 前置条件

- Windows 10/11 x64
- Python 3.10+（已安装 pip）
- PowerShell 5.1+

### 一键构建

```powershell
# 在项目根目录执行
cd build
.\build_all.ps1
```

构建完成后：
- `dist/copaw-manager/copaw-manager.exe`（管理器，约 6 MB）
- `dist/CoPaw-SetUp.exe`（安装包单文件，约 44 MB，含管理器和 CoPaw 源码）

### 分步构建

```powershell
# Step 1: 构建管理器
pyinstaller build/manager.spec --distpath dist --workpath build/work --noconfirm --clean

# Step 2: 构建安装包（会自动打包 Step 1 的产物）
pyinstaller build/setup.spec --distpath dist --workpath build/work --noconfirm --clean
```

> **注意**：必须先构建管理器，再构建安装包。安装包会将 `dist/copaw-manager/` 整个目录打包进去，安装时自动释放到目标目录。

### 添加应用图标

将 ICO 格式图标文件放置于 `assets/copaw.ico`，构建时会自动使用。

---

## 测试

### 运行集成测试

```bash
python tests/test_phase4_integration.py
```

测试覆盖全部四个阶段，共 14 个测试用例：

| 阶段 | 测试项 | 说明 |
|------|--------|------|
| Phase 1 | Config 默认值与 URL | 配置模块基础功能 |
| Phase 1 | 服务状态检测 | 未安装/已停止状态识别 |
| Phase 1 | 健康检测（离线）| 连接失败时的返回结构 |
| Phase 1 | 服务日志队列 | 日志入队与出队 |
| Phase 1 | 管理器 UI 生命周期 | 窗口创建与销毁 |
| Phase 2 | 安装状态检测 | 未安装场景 |
| Phase 2 | 快捷方式路径 | 桌面 / 开始菜单路径解析 |
| Phase 2 | 安装步骤定义 | 步骤数量与权重合法性 |
| Phase 2 | 安装信息读写 | JSON + 注册表往返写入 |
| Phase 2 | 安装器 UI 生命周期 | 向导窗口创建与销毁 |
| Phase 3 | manager.exe 存在且有大小 | 构建产物验证 |
| Phase 3 | CoPaw-SetUp.exe 存在且有大小 | 构建产物验证 |
| Phase 3 | manager.exe 启动不崩溃 | 运行时稳定性 |
| Phase 3 | CoPaw-SetUp.exe 启动不崩溃 | 运行时稳定性 |

---

## 技术选型说明

| 组件 | 选型 | 原因 |
|------|------|------|
| GUI 框架 | customtkinter | 现代外观，无 Qt 授权问题，PyInstaller 兼容好 |
| 进程管理 | subprocess + psutil | 跨进程 PID 追踪，可靠的进程终止 |
| HTTP 检测 | requests | 简单可靠，超时控制精确 |
| 打包工具 | PyInstaller | 生成单文件/单目录 exe，无需目标机器安装 Python |
| 包管理器 | uv | Rust 实现，安装速度比 pip 快 10x+ |
| Python 版本 | 3.12 | CoPaw 支持范围内最新稳定版 |

---

## License

本项目基于 CoPaw 源码（Apache 2.0）构建，遵循相同协议。
