可以，下面就是纯 Markdown 模式的 README，直接覆盖 `README.md`。

```
# autotarget

`autotarget` 是一个化合物靶点自动预测工具包，通过浏览器自动化调用 PharmMapper 和 SwissTargetPrediction，支持批量提交、任务记录、结果下载和断点续跑。

## 功能

- 批量提交 SDF 文件
- 自动填写邮箱和化合物信息
- 自动获取 Job ID
- 自动保存任务记录
- 自动下载预测结果
- 支持断点续跑
- 支持 PharmMapper
- 预留 SwissTargetPrediction 模块

## 安装

### 创建环境

```bash
conda create -n autotarget python=3.11 -y
conda activate autotarget
```

### 安装依赖

```
pip install pandas selenium openpyxl
```

### 本地安装

```
cd /d G:\projects\qfd\autotarget
pip install -e .
```

### 安装 whl 文件

```
pip install dist/autotarget-0.1.0-py3-none-any.whl
```

## 使用示例

```
from autotarget import AutoTargetConfig, PharmMapperPredictor

config = AutoTargetConfig(
    sdf_dir=r"G:\projects\qfd\data\qfd_sdfs",
    output_dir=r"G:\projects\qfd\data\tcm_targets\pharm",
    email="your.email@example.com",
    batch_size=10,
    batch_sleep=120,
    download_sleep=60,
    headless=False,
)

pharm = PharmMapperPredictor(config)

# 提交任务
pharm.submit()

# 下载结果
pharm.download()
```

## 配置参数

| 参数 | 说明 | 默认值 |
| --- | --- | --- |
| `sdf_dir` | SDF 文件目录 | `""` |
| `output_dir` | 输出目录 | `""` |
| `email` | 提交邮箱 | `""` |
| `batch_size` | 每批提交数量 | `10` |
| `batch_sleep` | 提交批次休眠时间，秒 | `120` |
| `download_sleep` | 下载轮询休眠时间，秒 | `60` |
| `headless` | 是否使用无头浏览器 | `False` |
| `page_timeout` | 页面超时时间，秒 | `30` |
| `download_timeout` | 下载超时时间，秒 | `30` |
| `job_wait_timeout` | 等待 Job ID 超时时间，秒 | `90` |

## 输出文件

```
pharmmapper_job_ids.csv
pharmmapper_job_ids_copy.csv
```

每个化合物的预测结果会保存为对应的 CSV 文件。

提交失败时会生成：

```
error_<CID>.png
```

## 项目结构

```
autotarget/
├── pyproject.toml
├── README.md
├── LICENSE
├── examples/
│   └── demo.py
└── src/
    └── autotarget/
        ├── __init__.py
        ├── config.py
        ├── browser.py
        ├── utils.py
        ├── pharm/
        │   ├── __init__.py
        │   └── client.py
        └── swiss/
            ├── __init__.py
            └── client.py
```

## 打包

```
pip install build twine
python -m build
```

生成文件：

```
dist/
├── autotarget-0.1.0-py3-none-any.whl
└── autotarget-0.1.0.tar.gz
```

## 注意事项

- 需要安装 Microsoft Edge。
- 首次运行时，Selenium 会自动管理 EdgeDriver。
- 如出现验证码或人机验证，需要人工处理。
- 建议合理设置批次数量和休眠时间。
- 已提交和已下载的任务会自动跳过。

## 许可证

MIT License

```

保存后执行：

```bash
git add README.md
git commit -m "Update README"
git push
```

