# rcs-ego

RCS/AGV 客户端程序（Ego500 机器人）。

## 运行

需要 `config.json` 配置文件（含 RCS 服务器地址、机器人 ID 与密钥），放在可执行文件或脚本同目录。

### 直接运行（需要 Python 3）

```bash
pip install -r requirements.txt
python main.py
```

### Linux 单文件可执行程序（无需 Python 环境）

由 GitHub Actions 在 Ubuntu 22.04 上通过 PyInstaller 自动打包。

1. 到仓库 Actions 页面找到 **Build Linux Binary** 工作流，手动 `Run workflow`（或 push 代码触发）；
2. 构建完成后，从该次运行的 **Artifacts** 下载 `rcs-ego-linux-amd64`；
3. 解压得到可执行文件 `rcs-ego`，将它与 `config.json` 放在同一目录：

```bash
chmod +x rcs-ego
./rcs-ego
```

### Docker 方式

```bash
docker build -t rcs-ego .
docker run -v $PWD/config.json:/usr/src/app/config.json rcs-ego
```

## 目录结构

- `main.py`：程序入口
- `client.py`：RCS 客户端（STOMP over WebSocket）
- `Ego500.py` / `Ego500Simulator.py`：真实机器人与仿真机器人控制
- `stomp_ws/`：轻量 STOMP/WebSocket 实现
- `.github/workflows/build-linux.yml`：Linux 打包流水线
