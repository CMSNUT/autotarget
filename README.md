# autotarget

`autotarget` 是一个用于自动化获取化合物结构并进行靶点预测的 Python 工具包。

它支持从 CID 文件出发，分别完成 PubChem 结构获取、PharmMapper 提交和 SwissTargetPrediction 提交，并保存任务记录与预测结果。

---

## 1. 功能概览

`autotarget` 提供以下独立功能：

1. **CID 文件读取与校验**
   - 支持纯 CID。
   - 支持 `CID,名称`。
   - 支持逗号、制表符和分号分隔。
   - 支持空行和注释。
   - 自动去除重复 CID。
   - 自动生成缺失名称。

2. **PubChem SMILES 获取**
   - 根据 CID 获取 Canonical SMILES。
   - 结果保存为 CSV。
   - 可直接用于 SwissTargetPrediction。

3. **PubChem SDF 获取**
   - 根据 CID 下载 SDF 文件。
   - 优先下载 3D 结构。
   - 3D 结构不可用时回退到 2D 结构。
   - 已存在的 `{cid}.sdf` 自动跳过。

4. **PharmMapper 自动化**
   - 上传 SDF 文件。
   - 填写邮箱和任务描述。
   - 选择人类蛋白预测。
   - 提取并保存 Job ID。
   - 固定等待 10 分钟后下载结果。
   - 结果按照 SDF 文件名重命名。

5. **SwissTargetPrediction 自动化**
   - 读取 SMILES 记录。
   - 提交 SwissTargetPrediction。
   - 保存 Job ID 和任务状态。
   - 等待任务完成并下载结果。

6. **命令行支持**
   - 支持 `autotarget --help`。
   - 每个子命令均支持独立帮助。
   - 可通过命令行完成 CID 读取、结构获取和预测提交。

7. **Python API 支持**
   - 所有核心功能均可作为独立函数或客户端类调用。
   - 适合嵌入自动化分析流程、Jupyter Notebook 或批量处理脚本。

---

## 2. 目录结构

推荐项目结构如下：

```text
autotarget/
├── pyproject.toml
├── README.md
├── examples/
│   ├── data/
│   │   ├── cids.txt
│   │   ├── cid_smiles.csv
│   │   ├── sdfs/
│   │   └── results/
│   │       ├── pharm/
│   │       └── swiss/
│   ├── demo_cid.py
│   ├── demo_cid_structures.py
│   ├── demo_pharm.py
│   └── demo_swiss.py
└── src/
    └── autotarget/
        ├── __init__.py
        ├── __main__.py
        ├── cli.py
        ├── utils.py
        ├── pubchem.py
        ├── cid/
        │   ├── __init__.py
        │   ├── smiles.py
        │   └── sdf.py
        ├── pharm/
        │   ├── __init__.py
        │   ├── client.py
        │   ├── submission.py
        │   ├── records.py
        │   └── download.py
        └── swiss/
            ├── __init__.py
            ├── client.py
            ├── submission.py
            ├── records.py
            └── download.py
```

各模块职责如下：

```text
autotarget.utils
    CID 文件读取、校验和格式化。

autotarget.pubchem
    PubChem REST API 封装，用于获取 SMILES、IUPAC 名称和 SDF。

autotarget.cid.smiles
    批量从 CID 获取 SMILES。

autotarget.cid.sdf
    批量从 CID 获取 SDF。

autotarget.pharm.submission
    PharmMapper 页面提交和 Job ID 提取。

autotarget.pharm.records
    PharmMapper 提交记录管理。

autotarget.pharm.download
    PharmMapper 等待、下载和结果重命名。

autotarget.pharm.client
    PharmMapper 完整流程协调。

autotarget.swiss.submission
    SwissTargetPrediction 页面提交和 Job ID 提取。

autotarget.swiss.records
    Swiss 提交记录管理。

autotarget.swiss.download
    Swiss 等待、下载和结果整理。

autotarget.swiss.client
    Swiss 完整流程协调。

autotarget.cli
    命令行参数解析和命令执行。
```

---

## 3. 环境要求

建议使用 Python 3.10 或更高版本。

依赖如下：

```toml
dependencies = [
    "pandas",
    "requests",
    "selenium",
    "openpyxl",
]
```

其中：

- `requests`：访问 PubChem REST API。
- `pandas`：读取、保存和处理 SMILES 与提交记录。
- `selenium`：自动化操作 PharmMapper 和 SwissTargetPrediction 网页。
- `openpyxl`：读取和写入 Excel 文件。

使用浏览器自动化功能时，还需要安装与当前浏览器版本匹配的 WebDriver。推荐使用 Chrome 或 Edge，并确保浏览器能够正常启动。

---

## 4. 安装

### 4.1 创建 Conda 环境

```bash
conda create -n autotarget python=3.11 -y
conda activate autotarget
```

### 4.2 安装项目

在项目根目录执行：

```bash
python -m pip install -e .
```

如果只需要安装运行依赖，也可以执行：

```bash
python -m pip install pandas requests selenium openpyxl
```

### 4.3 验证安装

```bash
autotarget --help
```

如果出现以下内容，说明命令行入口安装成功：

```text
usage: autotarget [-h] {cid,smiles,sdf,pharm,swiss} ...
```

也可以使用模块方式运行：

```bash
python -m autotarget --help
```

---

## 5. CID 文件格式

CID 文件默认每行一条记录。

示例：

```text
# 每行一个 CID
6850,ethanol
241,benzene
1000,caffeine
```

支持以下格式：

```text
6850
6850,ethanol
6850    ethanol
6850;ethanol
```

规则如下：

- 空行会被忽略。
- 以 `#` 开头的行会被忽略。
- 支持逗号、制表符和分号分隔。
- 字段首尾空格会被自动去除。
- 非数字 CID 会被跳过。
- 重复 CID 会被跳过。
- 未提供名称时，名称自动生成：

```text
CID_6850
```

---

## 6. 命令行使用

安装完成后，可以使用 `autotarget` 命令。

### 6.1 查看总帮助

```bash
autotarget --help
```

### 6.2 查看子命令帮助

```bash
autotarget cid --help
autotarget smiles --help
autotarget sdf --help
autotarget pharm --help
autotarget swiss --help
```

### 6.3 读取 CID 文件

```bash
autotarget cid \
  -i examples/data/cids.txt
```

输出示例：

```text
共读取 3 条 CID 记录：
--------------------------------------------------
 1. CID=6850      name=ethanol
 2. CID=241       name=benzene
 3. CID=1000      name=caffeine
```

### 6.4 获取 SMILES

```bash
autotarget smiles \
  -i examples/data/cids.txt \
  -o examples/data/cid_smiles.csv
```

可选参数：

```bash
--timeout 60
```

生成的 CSV 默认字段为：

```text
cid,name,smiles,smiles_type,status,error
```

程序会跳过已经成功获取的 CID，并合并旧结果。

### 6.5 获取 SDF

```bash
autotarget sdf \
  -i examples/data/cids.txt \
  -d examples/data/sdfs
```

生成文件：

```text
examples/data/sdfs/6850.sdf
examples/data/sdfs/241.sdf
examples/data/sdfs/1000.sdf
```

如果目标文件已经存在，例如：

```text
examples/data/sdfs/6850.sdf
```

则该 CID 会被跳过，不会重复下载。

### 6.6 提交 PharmMapper

可以传入单个 SDF 文件：

```bash
autotarget pharm \
  -i examples/data/sdfs/6850.sdf \
  -o examples/data/results/pharm \
  --job-csv examples/data/results/pharm/pharmmapper_job_ids.csv \
  --email your_email@example.com
```

也可以传入整个 SDF 目录：

```bash
autotarget pharm \
  -i examples/data/sdfs \
  -o examples/data/results/pharm \
  --job-csv examples/data/results/pharm/pharmmapper_job_ids.csv \
  --email your_email@example.com
```

常用参数：

```bash
--description "autotarget PharmMapper prediction"
--wait-seconds 600
--no-download
--headless
--timeout 30
```

说明：

- 默认等待 `600` 秒，即 10 分钟。
- 默认等待结束后下载结果。
- 使用 `--no-download` 时只提交，不下载。
- 使用 `--headless` 时不显示浏览器窗口。
- PharmMapper 结果页使用 `https://www.lilab-ecust.cn/pharmmapper/results/{job_id}.html`。
- 结果文件按照 SDF 文件名重命名，例如：

```text
6850.sdf → 6850.csv
```

### 6.7 提交 SwissTargetPrediction

```bash
autotarget swiss \
  -i examples/data/cid_smiles.csv \
  -o examples/data/results/swiss \
  --job-csv examples/data/results/swiss/swiss_job_ids.csv
```

常用参数：

```bash
--organism "Homo sapiens"
--wait-seconds 600
--no-download
--headless
--timeout 30
```

输入 CSV 至少需要包含：

```text
cid,name,smiles
```

结果文件通常按照 CID 和名称命名，例如：

```text
6850_ethanol.csv
241_benzene.csv
```

---

## 7. Python API 使用

除命令行外，也可以直接调用 Python 函数和客户端类。

### 7.1 读取 CID

```python
from pathlib import Path

from autotarget.utils import read_cid_file

records = read_cid_file(
    Path("examples/data/cids.txt")
)

for cid, name in records:
    print(cid, name)
```

返回值类型：

```python
list[tuple[str, str]]
```

### 7.2 获取 SMILES

```python
from pathlib import Path

from autotarget.cid import fetch_smiles_from_cid_file

smiles_df = fetch_smiles_from_cid_file(
    cid_file=Path("examples/data/cids.txt"),
    smiles_file=Path("examples/data/cid_smiles.csv"),
    timeout=60,
)

print(smiles_df)
```

### 7.3 获取 SDF

```python
from pathlib import Path

from autotarget.cid import fetch_sdf_from_cid_file

sdf_files = fetch_sdf_from_cid_file(
    cid_file=Path("examples/data/cids.txt"),
    sdf_dir=Path("examples/data/sdfs"),
    timeout=60,
)

for sdf_file in sdf_files:
    print(sdf_file)
```

已存在的 `{cid}.sdf` 会自动跳过。

### 7.4 PharmMapper

```python
from pathlib import Path

from autotarget.cid import fetch_sdf_from_cid_file
from autotarget.pharm import PharmMapperClient

project_root = Path(__file__).resolve().parents[1]

cid_file = project_root / "examples" / "data" / "cids.txt"
sdf_dir = project_root / "examples" / "data" / "sdfs"
result_dir = project_root / "examples" / "data" / "results" / "pharm"
job_csv = result_dir / "pharmmapper_job_ids.csv"

result_dir.mkdir(parents=True, exist_ok=True)

sdf_files = fetch_sdf_from_cid_file(
    cid_file=cid_file,
    sdf_dir=sdf_dir,
)

client = PharmMapperClient(
    download_dir=result_dir,
    job_csv=job_csv,
    email="your_email@example.com",
    description="autotarget PharmMapper prediction",
    wait_seconds=10 * 60,
    download_after_wait=True,
    headless=False,
    timeout=30,
)

result_files = client.run(sdf_files)

for result_file in result_files:
    print(result_file)
```

`run()` 的参数类型为：

```python
Sequence[str | Path]
```

因此可以直接传入：

```python
list[Path]
```

不会出现 `list[Path]` 与 `list[str | Path]` 的不变性类型错误。

### 7.5 SwissTargetPrediction

```python
from pathlib import Path

from autotarget.cid import fetch_smiles_from_cid_file
from autotarget.swiss import SwissClient

project_root = Path(__file__).resolve().parents[1]

cid_file = project_root / "examples" / "data" / "cids.txt"
smiles_file = project_root / "examples" / "data" / "cid_smiles.csv"
result_dir = project_root / "examples" / "data" / "results" / "swiss"
job_csv = result_dir / "swiss_job_ids.csv"

result_dir.mkdir(parents=True, exist_ok=True)

smiles_df = fetch_smiles_from_cid_file(
    cid_file=cid_file,
    smiles_file=smiles_file,
)

client = SwissClient(
    download_dir=result_dir,
    job_csv=job_csv,
    organism="Homo sapiens",
    wait_seconds=10 * 60,
    download_after_wait=True,
    headless=False,
    timeout=30,
)

result_files = client.run(
    smiles_df.to_dict(orient="records"),
    smiles_file=smiles_file,
)

for result_file in result_files:
    print(result_file)
```

---

## 8. 独立 Demo

项目提供四个独立示例。

### 8.1 CID 读取

```bash
python examples/demo_cid.py
```

仅读取并打印 CID 文件，不访问网络。

### 8.2 获取 SMILES 和 SDF

```bash
python examples/demo_cid_structures.py
```

分别调用 PubChem 获取 SMILES 和 SDF。

### 8.3 PharmMapper

```bash
python examples/demo_pharm.py
```

从 CID 文件获取 SDF，然后提交 PharmMapper 并下载结果。

### 8.4 SwissTargetPrediction

```bash
python examples/demo_swiss.py
```

从 CID 文件获取 SMILES，然后提交 SwissTargetPrediction 并下载结果。

---

## 9. 推荐工作流

完整流程可以按以下顺序执行：

```bash
# 1. 检查 CID 文件
autotarget cid -i examples/data/cids.txt

# 2. 获取 SMILES
autotarget smiles \
  -i examples/data/cids.txt \
  -o examples/data/cid_smiles.csv

# 3. 获取 SDF
autotarget sdf \
  -i examples/data/cids.txt \
  -d examples/data/sdfs

# 4. 提交 PharmMapper
autotarget pharm \
  -i examples/data/sdfs \
  -o examples/data/results/pharm \
  --job-csv examples/data/results/pharm/pharmmapper_job_ids.csv \
  --email your_email@example.com

# 5. 提交 SwissTargetPrediction
autotarget swiss \
  -i examples/data/cid_smiles.csv \
  -o examples/data/results/swiss \
  --job-csv examples/data/results/swiss/swiss_job_ids.csv
```

也可以只运行其中一个步骤。

---

## 10. 输出文件

推荐输出目录如下：

```text
examples/data/
├── cids.txt
├── cid_smiles.csv
├── sdfs/
│   ├── 6850.sdf
│   ├── 241.sdf
│   └── 1000.sdf
└── results/
    ├── pharm/
    │   ├── pharmmapper_job_ids.csv
    │   ├── 6850.csv
    │   ├── 241.csv
    │   └── 1000.csv
    └── swiss/
        ├── swiss_job_ids.csv
        ├── 6850_ethanol.csv
        ├── 241_benzene.csv
        └── 1000_caffeine.csv
```

---

## 11. 提交记录

PharmMapper 和 SwissTargetPrediction 均会保存任务记录。

PharmMapper 记录文件示例：

```text
sdf_file,job_id,email,status,result_file,created_at,updated_at
```

Swiss 记录文件示例：

```text
cid,name,smiles,job_id,status,result_file,created_at,updated_at
```

记录文件用于：

- 保存 Job ID。
- 跟踪提交状态。
- 记录结果文件路径。
- 避免重复提交。
- 支持后续查询和结果下载。

---

## 12. 模块 API 说明

### 12.1 `read_cid_file`

```python
def read_cid_file(
    cid_file: str | Path,
) -> list[tuple[str, str]]:
```

读取 CID 文件并返回 `(cid, name)` 列表。

### 12.2 `PubChemClient`

```python
class PubChemClient:
    def __init__(self, timeout: int = 60) -> None:
        ...
```

主要方法：

```python
def get_smiles(self, cid: str) -> str:
    ...

def get_iupac_name(self, cid: str) -> str:
    ...

def download_sdf(
    self,
    cid: str,
    output_dir: str | Path,
    filename: str | None = None,
) -> Path:
    ...
```

### 12.3 `fetch_smiles_from_cid_file`

```python
def fetch_smiles_from_cid_file(
    cid_file: str | Path,
    smiles_file: str | Path,
    *,
    timeout: int = 60,
) -> pd.DataFrame:
```

返回包含 `cid`、`name`、`smiles` 的 DataFrame。

### 12.4 `fetch_sdf_from_cid_file`

```python
def fetch_sdf_from_cid_file(
    cid_file: str | Path,
    sdf_dir: str | Path,
    *,
    timeout: int = 60,
) -> list[Path]:
```

返回本次处理的 SDF 文件路径列表。已存在的 `{cid}.sdf` 会跳过。

### 12.5 `PharmMapperClient`

```python
class PharmMapperClient:
    def __init__(
        self,
        download_dir: str | Path,
        job_csv: str | Path,
        *,
        email: str,
        description: str = "autotarget PharmMapper prediction",
        wait_seconds: int = 10 * 60,
        download_after_wait: bool = True,
        headless: bool = False,
        timeout: int = 30,
    ) -> None:
        ...

    def run(
        self,
        sdf_files: Sequence[str | Path],
    ) -> list[Path]:
        ...
```

### 12.6 `SwissClient`

```python
class SwissClient:
    def __init__(
        self,
        download_dir: str | Path,
        job_csv: str | Path,
        *,
        organism: str = "Homo sapiens",
        wait_seconds: int = 10 * 60,
        download_after_wait: bool = True,
        headless: bool = False,
        timeout: int = 30,
    ) -> None:
        ...

    def run(
        self,
        records: Sequence[dict[str, Any]],
        *,
        smiles_file: str | Path | None = None,
    ) -> list[Path]:
        ...
```

---

## 13. 常见问题

### 13.1 提示找不到 CID 文件

检查路径是否正确：

```bash
autotarget cid -i examples/data/cids.txt
```

如果使用相对路径，应确认当前工作目录。

### 13.2 某个 CID 下载失败

PubChem 请求可能受到网络、限流或化合物结构缺失影响。程序会输出对应错误，可稍后单独重试该 CID。

### 13.3 SDF 已存在

如果目标文件为：

```text
sdfs/6850.sdf
```

程序会跳过该 CID。若需要重新下载，请先删除对应 SDF 文件。

### 13.4 PharmMapper 等待时间

当前默认固定等待 10 分钟：

```python
wait_seconds=10 * 60
```

命令行中可以修改：

```bash
--wait-seconds 600
```

PharmMapper 结果页地址为：

```text
https://www.lilab-ecust.cn/pharmmapper/results/{job_id}.html
```

### 13.5 浏览器无法启动

请检查：

- Chrome 或 Edge 是否已安装。
- WebDriver 版本是否与浏览器匹配。
- 是否允许程序启动浏览器。
- 可先使用非无头模式运行。

不传 `--headless` 即可显示浏览器窗口。

### 13.6 网页选择器失效

PharmMapper 或 SwissTargetPrediction 页面结构更新后，需要同步修改：

- 上传控件选择器。
- 邮箱输入框选择器。
- 描述输入框选择器。
- 提交按钮选择器。
- Job ID 提取规则。
- 下载按钮选择器。

---

## 14. 注意事项

- PharmMapper 和 SwissTargetPrediction 均为网页服务，使用前应遵守对应网站的使用条款。
- 不建议短时间内提交大量任务，以免触发网站限制。
- 首次运行建议使用非无头模式，便于观察页面操作和错误信息。
- 提交记录 CSV 建议纳入版本管理，以便恢复任务状态。
- 结果文件和 SDF 文件建议使用独立目录保存。
- 若网站页面结构发生变化，需要更新对应提交和下载模块。

---

## 15. 快速开始

```bash
# 安装
python -m pip install -e .

# 查看帮助
autotarget --help

# 读取 CID
autotarget cid -i examples/data/cids.txt

# 获取 SMILES
autotarget smiles -i examples/data/cids.txt -o examples/data/cid_smiles.csv

# 获取 SDF
autotarget sdf -i examples/data/cids.txt -d examples/data/sdfs

# PharmMapper
autotarget pharm -i examples/data/sdfs -o examples/data/results/pharm --job-csv examples/data/results/pharm/pharmmapper_job_ids.csv --email your_email@example.com

# SwissTargetPrediction
autotarget swiss -i examples/data/cid_smiles.csv -o examples/data/results/swiss --job-csv examples/data/results/swiss/swiss_job_ids.csv
```
