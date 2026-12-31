from __future__ import annotations

from pathlib import Path
from typing import Any

from selenium import webdriver
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.support.ui import WebDriverWait


def create_edge_driver(
    download_dir: str | Path,
    headless: bool = False,
    page_timeout: int = 60,
    implicit_wait: int = 10,
    driver_path: str | Path | None = None,
    binary_path: str | Path | None = None,
) -> webdriver.Edge:
    """
    创建并配置 Edge WebDriver。

    参数：
        download_dir: 浏览器下载目录。
        headless: 是否使用无头模式。
        page_timeout: 页面加载超时时间。
        implicit_wait: 隐式等待时间。
        driver_path: msedgedriver 路径。
        binary_path: Edge 浏览器可执行文件路径。

    返回：
        已配置好的 Edge WebDriver。
    """
    download_path = Path(download_dir)
    download_path.mkdir(parents=True, exist_ok=True)

    options = EdgeOptions()

    if headless:
        options.add_argument("--headless=new")

    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-popup-blocking")

    if binary_path is not None:
        options.binary_location = str(binary_path)

    prefs = {
        "download.default_directory": str(download_path.resolve()),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
        "plugins.always_open_pdf_externally": True,
    }

    options.add_experimental_option("prefs", prefs)

    if driver_path is not None:
        service = EdgeService(executable_path=str(driver_path))
        driver = webdriver.Edge(service=service, options=options)
    else:
        driver = webdriver.Edge(options=options)

    driver.set_page_load_timeout(page_timeout)
    driver.implicitly_wait(implicit_wait)

    return driver


def create_wait(
    driver: webdriver.Edge,
    timeout: int = 30,
) -> WebDriverWait:
    """创建显式等待对象。"""
    return WebDriverWait(driver, timeout)


def safe_quit(driver: Any) -> None:
    """安全关闭浏览器，避免重复退出时报错。"""
    try:
        if driver is not None:
            driver.quit()
    except Exception:
        pass
