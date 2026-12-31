下面是适配当前 `autotarget` 包的完整 `README.md`，可直接覆盖原文件。

```markdown
# autotarget

`autotarget` 是一个用于化合物靶点自动预测的 Python 包。它通过浏览器自动化调用：

- **PharmMapper**：批量提交 SDF 文件并下载预测结果
- **SwissTargetPrediction**：读取 SMILES 文件并执行靶点预测

该包适合在本地研究流程中批量处理化合物结构，并自动保存任务记录和预测结果。

## 功能特性

### PharmMapper

- 自动扫描 SDF 目录
- 自动上传 SDF 文件
- 自动填写邮箱和化合物描述
- 自动选择 Human Protein Targets Only
- 自动提交任务并获取 Job ID
- 使用 CSV 保存任务记录
- 支持断点续跑
- 自动下载预测结果
- 已下载结果自动跳过
- 任务未完成时自动进入下一轮扫描
- 支持提交后固定等待
- 支持失败截图和错误日志

### SwissTargetPrediction

- 读取 `.txt` 格式的 SMILES 文件
- 支持 `名称,SMILES` 格式
- 支持仅包含 SMILES 的格式
- 提供批量预测接口

> SwissTargetPrediction 的网页提交和结果下载逻辑仍需根据当前网站页面元素补充。

## 项目结构

```text
autotarget/
├── examples/
│   ├── data/
│   │   ├── sdfs/
│   │   │   ├── example_001.sdf
│   │   │   └── example_002.sdf
│   │   └── smiles.txt
│   ├── demo_pharm.py
│   └── demo_swiss.py
├── src/
│   └── autotarget/
│       ├── __init__.py
│       ├── config.py
│       ├── browser.py
│       ├── utils.py
│       ├── pharm/
│       │   └── client.py
│       └── swiss/
│           └── client.py
├── pyproject.toml
├── README.md
├── LICENSE
└── .gitignore
```

## 环境要求

- Python 3.10 或更高版本
- Conda 或其他 Python 虚拟环境
- Microsoft Edge 浏览器
- 可访问 PharmMapper 和 SwissTargetPrediction 网站的网络环境

## 安装

### 1. 创建并激活 Conda 环境

```bash
conda create -n autotarget python=3.11 -y
conda activate autotarget
```

### 2. 进入项目目录

```bash
cd G:\projects\python_pkgs\autotarget
```

### 3. 安装项目

开发模式安装：

```bash
python -m pip install -e .
```

验证安装：

```bash
python -c "import autotarget; print(autotarget.__file__)"
```

如果输出类似下面的路径，说明安装成功：

```text
G:\projects\python_pkgs\autotarget\src\autotarget\__init__.py
```

## 配置示例数据

### SDF 文件

将需要提交给 PharmMapper 的 SDF 文件放入：

```text
examples/data/sdfs/
```

例如：

```text
example_001.sdf
example_002.sdf
```

### SMILES 文件

SwissTargetPrediction 使用的 SMILES 文件位于：

```text
examples/data/smiles.txt
```

支持两种格式。

带化合物名称：

```text
example_001,CCO
example_002,c1ccccc1
```

仅包含 SMILES：

```text
CCO
c1ccccc1
```

## PharmMapper 使用方法

### 基础运行

修改 `examples/demo_pharm.py` 中的邮箱和路径：

```python
config = AutoTargetConfig(
    sdf_dir=SDF_DIR,
    output_dir=OUTPUT_DIR,
    email="your.email@example.com",
    batch_size=10,
    batch_sleep=120,
    download_sleep=60,
    fixed_wait_seconds=10 * 60,
    headless=False,
)
```

然后运行：

```bash
python examples/demo_pharm.py
```

### 提交、等待和下载

```python
from pathlib import Path

from autotarget import AutoTargetConfig, PharmMapperPredictor

BASE_DIR = Path(__file__).resolve().parent

config = AutoTargetConfig(
    sdf_dir=BASE_DIR / "data" / "sdfs",
    output_dir=BASE_DIR / "output" / "pharm",
    email="your.email@example.com",
    batch_size=10,
    batch_sleep=120,
    download_sleep=60,
    fixed_wait_seconds=10 * 60,
    headless=False,
)

pharm = PharmMapperPredictor(config)

pharm.run(
    wait_seconds=10 * 60,
    download_after_wait=True,
)
```

### 仅提交任务

```python
pharm.submit()
```

### 仅下载结果

```python
pharm.download()
```

### 固定等待后下载

```python
pharm.wait_fixed(wait_seconds=10 * 60)
pharm.download()
```

## PharmMapper 输出文件

默认输出目录为：

```text
examples/output/pharm/
```

主要文件包括：

```text
pharmmapper_job_ids.csv
pharmmapper_job_ids_copy.csv
example_001.csv
example_002.csv
error_example_001.png
```

### 任务记录文件

`pharmmapper_job_ids.csv` 保存提交记录：

```csv
CID,FileName,JobID,SubmitTime
example_001,example_001.sdf,123456,2027-01-01 10:00:00
```

字段说明：

| 字段 | 含义 |
|---|---|
| `CID` | 化合物名称或编号 |
| `FileName` | 原始 SDF 文件名 |
| `JobID` | PharmMapper 返回的任务编号 |
| `SubmitTime` | 提交时间 |

### 断点续跑

程序会自动判断：

- 已经存在于 `pharmmapper_job_ids.csv` 中的文件不会重复提交。
- 已经生成的结果 CSV 不会重复下载。
- 未完成或下载失败的任务会在后续轮次中继续处理。

## SwissTargetPrediction 使用方法

### 读取 SMILES 文件

```python
from pathlib import Path

from autotarget import AutoTargetConfig, SwissTargetPredictor

BASE_DIR = Path(__file__).resolve().parent

config = AutoTargetConfig(
    output_dir=BASE_DIR / "output" / "swiss",
    headless=False,
)

swiss = SwissTargetPredictor(config)

records = swiss.read_smiles_file(
    BASE_DIR / "data" / "smiles.txt"
)

print(records)
```

输出格式为：

```python
[
    ("example_001", "CCO"),
    ("example_002", "c1ccccc1"),
]
```

### 批量预测

```python
swiss.predict_from_smiles_file(
    BASE_DIR / "data" / "smiles.txt"
)
```

当前 SwissTargetPrediction 的网页提交逻辑需要根据网站实际元素继续完善。

## 配置参数

`AutoTargetConfig` 支持以下参数：

| 参数 | 默认值 | 说明 |
|---|---:|---|
| `sdf_dir` | `None` | SDF 文件目录 |
| `output_dir` | `"output"` | 输出目录 |
| `email` | `""` | PharmMapper 提交邮箱 |
| `batch_size` | `10` | 每轮提交的最大文件数 |
| `batch_sleep` | `120` | 每轮提交后的等待时间，单位为秒 |
| `download_sleep` | `60` | 下载轮询间隔，单位为秒 |
| `fixed_wait_seconds` | `600` | 固定等待时间，单位为秒 |
| `headless` | `False` | 是否使用无头浏览器 |
| `page_timeout` | `30` | 页面加载超时时间 |
| `edge_driver_path` | `None` | Edge WebDriver 路径 |
| `edge_binary_path` | `None` | Edge 浏览器可执行文件路径 |

## 打包与分发

### 构建 wheel 和源码包

```bash
python -m pip install build
python -m build
```

构建完成后，产物位于：

```text
dist/
```

### 本地安装构建产物

```bash
python -m pip install dist/autotarget-0.1.0-py3-none-any.whl
```

### 上传到 PyPI

```bash
python -m pip install twine
python -m twine upload dist/*
```

## 注意事项

- PharmMapper 和 SwissTargetPrediction 的网页结构可能发生变化。
- 如果页面元素 ID、XPath 或下载链接发生变化，需要同步修改客户端代码。
- 建议不要短时间内提交大量任务，以免触发网站限制。
- 运行过程中不要手动关闭浏览器，否则可能导致当前任务中断。
- 下载结果时，程序会等待 `.crdownload` 或 `.part` 临时文件消失。
- 任务记录 CSV 建议纳入备份，避免重复提交。
- `examples/output/` 中生成的结果文件不建议提交到 Git。

## 免责声明

本项目仅用于科研学习和自动化流程整理。请遵守 PharmMapper、SwissTargetPrediction 等网站的使用条款、访问频率限制和数据使用要求。

## License

本项目采用 MIT License，详见 `LICENSE` 文件。
```

## 建议同时检查 `.gitignore`

确保运行结果不会被提交：

```gitignore
__pycache__/
*.py[cod]
*.egg-info/
.eggs/
build/
dist/

.venv/
venv/
env/

.vscode/
.idea/

examples/output/
output/
*.log

*.tmp
*.bak
```

然后提交到 GitHub：

```bash
git add README.md .gitignore
git commit -m "docs: rewrite README"
git push
```