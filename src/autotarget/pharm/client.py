from __future__ import annotations

import csv
import glob
import os
import random
import shutil
import time
from pathlib import Path
from typing import Any

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ..config import AutoTargetConfig
from ..utils import ensure_dir


class PharmMapperPredictor:
    """
    PharmMapper 自动提交与下载客户端。

    任务记录文件：
        output/pharm/pharmmapper_job_ids.csv

    提交记录字段：
        CID, FileName, JobID, SubmitTime

    下载结果：
        output/pharm/<化合物名称>.csv
    """

    def __init__(
        self,
        config: AutoTargetConfig | None = None,
        **kwargs: Any,
    ) -> None:
        self.config = config or AutoTargetConfig(**kwargs)

        if self.config.sdf_dir is None:
            raise ValueError("PharmMapper 提交任务时必须设置 sdf_dir。")

        if not self.config.output_dir:
            raise ValueError("output_dir 不能为空。")

        self.sdf_dir = Path(self.config.sdf_dir)
        self.output_dir = ensure_dir(self.config.output_dir)

        self.result_csv = self.output_dir / "pharmmapper_job_ids.csv"
        self.result_csv_copy = self.output_dir / "pharmmapper_job_ids_copy.csv"

        self.batch_size = self.config.batch_size
        self.batch_sleep = self.config.batch_sleep
        self.download_sleep = self.config.download_sleep
        self.email = self.config.email

        self.headless = self.config.headless
        self.page_timeout = self.config.page_timeout

        self._driver: webdriver.Edge | None = None

    # ------------------------------------------------------------------
    # 浏览器
    # ------------------------------------------------------------------

    def _create_driver(self) -> webdriver.Edge:
        """创建 Edge 浏览器。"""
        options = Options()
        options.add_argument("--window-size=1920,1080")

        if self.headless:
            options.add_argument("--headless=new")

        prefs = {
            "download.default_directory": str(self.output_dir.resolve()),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
        }
        options.add_experimental_option("prefs", prefs)

        driver = webdriver.Edge(options=options)
        driver.set_page_load_timeout(self.page_timeout)

        return driver

    def _close_driver(self) -> None:
        """安全关闭浏览器。"""
        if self._driver is not None:
            try:
                self._driver.quit()
            except Exception:
                pass
            finally:
                self._driver = None

    # ------------------------------------------------------------------
    # 工具函数
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_id(raw_value: Any) -> str:
        """
        清洗 CID 或 JobID。

        处理：
        - 去除空白字符
        - 去除引号
        - 去除末尾 .0
        - 尝试还原科学计数法
        """
        if pd.isna(raw_value):
            return ""

        value = str(raw_value).strip()
        value = value.replace("'", "").replace('"', "")

        if value.endswith(".0"):
            value = value[:-2]

        if "e" in value.lower():
            try:
                value = str(int(float(value)))
            except Exception:
                pass

        return value

    def _read_job_records(self) -> pd.DataFrame:
        """读取任务记录 CSV。"""
        if not self.result_csv.exists():
            return pd.DataFrame(
                columns=["CID", "FileName", "JobID", "SubmitTime"]
            )

        return pd.read_csv(
            self.result_csv,
            converters={
                "CID": self._clean_id,
                "JobID": self._clean_id,
                "FileName": lambda x: str(x).strip(),
            },
        )

    def _append_job_record(
        self,
        cid: str,
        file_name: str,
        job_id: str,
    ) -> None:
        """追加一条提交记录。"""
        new_record = pd.DataFrame(
            [
                {
                    "CID": f"\t{cid}",
                    "FileName": str(file_name),
                    "JobID": f"\t{job_id}",
                    "SubmitTime": time.strftime("%Y-%m-%d %H:%M:%S"),
                }
            ]
        )

        new_record.to_csv(
            self.result_csv,
            mode="a",
            header=not self.result_csv.exists(),
            index=False,
            quoting=csv.QUOTE_ALL,
            encoding="utf-8-sig",
        )

    def _save_error_screenshot(self, cid: str) -> None:
        """保存提交失败截图。"""
        if self._driver is None:
            return

        screenshot_path = self.output_dir / f"error_{cid}.png"

        try:
            self._driver.save_screenshot(str(screenshot_path))
        except Exception:
            pass

    @staticmethod
    def _wait_for_download(
        download_dir: str | Path,
        target_filename: str,
        timeout: int = 60,
    ) -> str | None:
        """
        等待浏览器下载完成。

        当存在 .crdownload 或 .part 文件时继续等待。
        当目标文件大小连续两次不变且大于 0 时，认为下载完成。
        """
        download_path = Path(download_dir)
        target_path = download_path / target_filename
        start_time = time.time()

        while time.time() - start_time < timeout:
            temp_files = list(
                download_path.glob("*.crdownload")
            ) + list(download_path.glob("*.part"))

            if temp_files:
                time.sleep(1)
                continue

            if target_path.exists():
                size_1 = target_path.stat().st_size
                time.sleep(0.5)
                size_2 = target_path.stat().st_size

                if size_1 == size_2 and size_1 > 0:
                    return str(target_path)

            time.sleep(1)

        return None

    # ------------------------------------------------------------------
    # 提交任务
    # ------------------------------------------------------------------

    def _submit_one_file(
        self,
        driver: webdriver.Edge,
        sdf_path: Path,
        cid: str,
    ) -> str:
        """
        提交单个 SDF 文件。

        返回 Job ID。
        """
        driver.get(
            "https://www.lilab-ecust.cn/pharmmapper/submitfile.html"
        )

        # 上传 SDF
        file_input = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "i0"))
        )
        file_input.send_keys(str(sdf_path.resolve()))

        # 填写邮箱和描述
        driver.find_element(By.ID, "i1").send_keys(self.email)
        driver.find_element(By.ID, "i2").send_keys(cid)

        # 点击 Continue
        driver.find_element(
            By.CSS_SELECTOR,
            "button[type='submit']",
        ).click()

        # 等待参数页面
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located(
                (By.XPATH, "//h3[contains(text(), 'Step 2')]")
            )
        )

        # 强制选择 Human Protein Targets Only
        human_radio = driver.find_element(By.ID, "i10")
        driver.execute_script(
            "arguments[0].click();",
            human_radio,
        )
        driver.execute_script(
            "arguments[0].checked = true;",
            human_radio,
        )
        time.sleep(1)

        # 点击 Submit
        submit_button = driver.find_element(
            By.CSS_SELECTOR,
            "button[type='btn']",
        )
        driver.execute_script(
            "arguments[0].click();",
            submit_button,
        )

        # 等待 Job ID 出现
        WebDriverWait(driver, 90).until(
            lambda d: d.find_element(By.ID, "mid").get_attribute("value") != ""
        )

        job_id = driver.find_element(By.ID, "mid").get_attribute("value")
        return self._clean_id(job_id)

    def submit(self) -> bool:
        """
        扫描并提交所有尚未记录的 SDF 文件。

        为了保持原始脚本的闭环行为，本方法会持续扫描，
        直到所有 SDF 都写入 Job ID，或用户手动中断。

        返回：
            至少成功提交一个任务时返回 True。
        """
        if not self.sdf_dir.exists():
            raise FileNotFoundError(f"SDF 目录不存在：{self.sdf_dir}")

        print("正在启动 Edge 浏览器……")
        self._driver = self._create_driver()
        success_count = 0

        try:
            while True:
                jobs_df = self._read_job_records()

                if not jobs_df.empty and "FileName" in jobs_df.columns:
                    submitted_files = set(
                        jobs_df["FileName"].dropna().astype(str).tolist()
                    )
                else:
                    submitted_files = set()

                all_sdf_files = sorted(
                    glob.glob(str(self.sdf_dir / "*.sdf"))
                )

                unsubmitted: list[str] = []

                for sdf_path in all_sdf_files:
                    file_name = os.path.basename(sdf_path)

                    if file_name not in submitted_files:
                        unsubmitted.append(sdf_path)

                if not unsubmitted:
                    print("\n所有 SDF 文件均已成功提交并获取 Job ID！")
                    break

                print(
                    "\n=========================================="
                )
                print(
                    f"开始新一轮提交：总剩余 {len(unsubmitted)} 个未提交文件"
                )
                print(
                    "=========================================="
                )

                batch_files = unsubmitted[: self.batch_size]
                round_success = 0

                for index, file_path in enumerate(batch_files, start=1):
                    file_name = os.path.basename(file_path)
                    cid = file_name.replace(".sdf", "")

                    print(
                        f"[{index}/{len(batch_files)}] "
                        f"正在提交：{cid}.sdf ... ",
                        end="",
                        flush=True,
                    )

                    try:
                        job_id = self._submit_one_file(
                            driver=self._driver,
                            sdf_path=Path(file_path),
                            cid=cid,
                        )

                        print(f"成功！Job ID: {job_id}")

                        self._append_job_record(
                            cid=cid,
                            file_name=file_name,
                            job_id=job_id,
                        )

                        round_success += 1
                        success_count += 1

                    except Exception as exc:
                        print(f"失败！错误：{str(exc)[:100]}")
                        self._save_error_screenshot(cid)

                    time.sleep(random.uniform(3.0, 6.0))

                print(
                    f"\n--- 本轮提交结束，"
                    f"成功 {round_success}/{len(batch_files)} 个 ---"
                )

                print(
                    f"强制休眠 {self.batch_sleep} 秒，"
                    "然后重新扫描补交……"
                )
                time.sleep(self.batch_sleep)

        except KeyboardInterrupt:
            print("\n用户手动中断了提交程序。")

        finally:
            self._close_driver()

        return success_count > 0

    # ------------------------------------------------------------------
    # 下载结果
    # ------------------------------------------------------------------

    def _prepare_download_copy(self) -> None:
        """
        生成下载阶段使用的 CSV 副本。

        原始脚本会在第一次下载时复制一份，
        后续下载过程中直接修改副本。
        """
        if not self.result_csv.exists():
            raise FileNotFoundError(
                f"未找到计算任务记录文件：{self.result_csv}"
            )

        if not self.result_csv_copy.exists():
            shutil.copyfile(self.result_csv, self.result_csv_copy)
            print(
                f"已从 {self.result_csv} 复制生成下载记录文件 "
                f"{self.result_csv_copy}"
            )

    def _download_one_result(
        self,
        driver: webdriver.Edge,
        cid: str,
        file_name: str,
        job_id: str,
    ) -> bool:
        """
        下载单个任务结果。

        返回：
            下载并成功重命名返回 True，否则返回 False。
        """
        target_csv_name = file_name.replace(".sdf", ".csv")
        target_path = self.output_dir / target_csv_name

        # 断点续跑：结果已经存在且非空则跳过
        if target_path.exists() and target_path.stat().st_size > 0:
            print(f"跳过已存在结果：{target_csv_name}")
            return True

        result_url = (
            f"https://www.lilab-ecust.cn/pharmmapper/results/{job_id}.html"
        )
        driver.get(result_url)

        page_text = driver.page_source

        if "Transmition progress terminated accidentally" in page_text:
            print("服务端暂未准备好，留待下一轮……")
            return False

        download_link = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//a[contains(text(), 'Results Downloading')]",
                )
            )
        )

        # 清理可能残留的同名临时文件
        for old_file in glob.glob(
            str(self.output_dir / f"{job_id}.csv*")
        ):
            try:
                os.remove(old_file)
            except OSError:
                pass

        driver.execute_script(
            "arguments[0].click();",
            download_link,
        )

        downloaded_file = self._wait_for_download(
            download_dir=self.output_dir,
            target_filename=f"{job_id}.csv",
            timeout=30,
        )

        if not downloaded_file:
            print("等待下载超时，留待下一轮。")
            return False

        if target_path.exists():
            target_path.unlink()

        shutil.move(downloaded_file, str(target_path))
        print(f"成功！已保存为：{target_csv_name}")
        return True

    def download(self) -> bool:
        """
        扫描任务记录并下载所有结果。

        未完成、下载失败或超时的任务会留到下一轮。
        """
        self._prepare_download_copy()

        print("正在启动 Edge 浏览器（静默下载模式）……")
        self._driver = self._create_driver()
        success_count = 0

        try:
            while True:
                df_jobs = pd.read_csv(
                    self.result_csv_copy,
                    converters={
                        "CID": self._clean_id,
                        "JobID": self._clean_id,
                        "FileName": str,
                    },
                )

                total = len(df_jobs)

                if total == 0:
                    print("任务记录为空，无需下载。")
                    break

                pending_count = 0
                round_success = 0

                print(
                    "\n=========================================="
                )
                print(
                    f"开始新一轮全量扫描与下载，总任务数：{total}"
                )
                print(
                    "=========================================="
                )

                for index, row in df_jobs.iterrows():
                    cid = self._clean_id(row["CID"])
                    file_name = str(row["FileName"]).strip()
                    job_id = self._clean_id(row["JobID"])

                    if not job_id or len(job_id) < 10:
                        print(
                            f"[{index + 1}/{total}] "
                            f"跳过无效 JobID：{job_id}，CID：{cid}"
                        )
                        continue

                    target_csv_name = file_name.replace(".sdf", ".csv")
                    target_path = self.output_dir / target_csv_name

                    if target_path.exists() and target_path.stat().st_size > 0:
                        continue

                    pending_count += 1

                    print(
                        f"[{index + 1}/{total}] "
                        f"正在尝试下载 CID {cid}，Job ID：{job_id} ... ",
                        end="",
                        flush=True,
                    )

                    try:
                        success = self._download_one_result(
                            driver=self._driver,
                            cid=cid,
                            file_name=file_name,
                            job_id=job_id,
                        )

                        if success:
                            round_success += 1
                            success_count += 1
                        else:
                            print("本轮未完成，留待下一轮。")

                    except TimeoutException:
                        print("页面加载超时或找不到下载链接，留待下一轮。")

                    except Exception as exc:
                        print(
                            f"失败：{str(exc)[:50]}，留待下一轮。"
                        )

                    time.sleep(2)

                print("\n--- 本轮扫描结束 ---")
                print(f"本轮成功下载：{round_success} 个")

                if pending_count == 0:
                    print("所有任务均已成功下载完毕！退出大循环。")
                    break

                print(
                    f"仍有 {pending_count - round_success} 个任务未成功下载。"
                    f"等待 {self.download_sleep} 秒后重新扫描……"
                )
                time.sleep(self.download_sleep)

        except KeyboardInterrupt:
            print("\n用户手动中断了下载程序。")

        finally:
            self._close_driver()

        return success_count > 0

    # ------------------------------------------------------------------
    # 等待与一键执行
    # ------------------------------------------------------------------

    def wait_fixed(self, wait_seconds: int | None = None) -> None:
        """
        固定等待。

        默认等待 10 分钟。
        """
        if wait_seconds is None:
            wait_seconds = self.config.fixed_wait_seconds

        print(f"等待 {wait_seconds // 60} 分钟后开始下载……")
        time.sleep(wait_seconds)

    def run(
        self,
        wait_seconds: int | None = None,
        download_after_wait: bool = True,
    ) -> bool:
        """
        提交、固定等待、下载。

        参数：
            wait_seconds: 提交后等待秒数，默认 600 秒。
            download_after_wait: 等待结束后是否自动下载。

        返回：
            下载是否至少成功一个文件。
        """
        submitted = self.submit()

        if not submitted:
            print("没有新任务提交成功，继续检查已有任务。")

        self.wait_fixed(wait_seconds=wait_seconds)

        if download_after_wait:
            return self.download()

        return False
