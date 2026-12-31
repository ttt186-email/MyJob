import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import base64

import time
from selenium.webdriver.chrome.options import Options

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def create_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    # ================= 新增的提速防卡死绝招 =================
    
    # 绝招 1：设置加载策略为 'eager'
    # 意思是：只要网页的文字和结构出来了就不等了，不傻等图片和广告加载
    options.page_load_strategy = 'eager'

    # 绝招 2：禁用图片加载，大幅提升老电脑和慢网络的加载速度
    prefs = {
        "profile.managed_default_content_settings.images": 2, # 2 代表禁止加载图片
        "profile.default_content_setting_values.notifications": 2 # 禁止弹窗通知
    }
    options.add_experimental_option("prefs", prefs)
    
    # ========================================================

    driver = webdriver.Chrome(options=options)
    
    # 把页面加载超时时间稍微拉长一点，比如 30 秒
    driver.set_page_load_timeout(30)
    
    return driver

def fetch_html_with_requests(url, timeout=10):
    """
    使用 requests 获取网页 HTML 内容
    适合静态网页，不执行 JavaScript
    """
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        return response.text

    except requests.exceptions.RequestException as e:
        print("读取网页失败：", e)
        return None
    
def fetch_html_with_selenium(url, wait_seconds=3):
    """
    使用 Selenium 获取网页 HTML 内容
    适合动态网页，可以执行 JavaScript
    """
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = None

    try:
        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(20)

        driver.get(url)
        time.sleep(wait_seconds)

        return driver.page_source

    except Exception as e:
        print("读取网页失败：", e)
        return None

    finally:
        if driver is not None:
            driver.quit()
            
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from bs4 import BeautifulSoup

def extract_visible_text(html_content):
    """
    从完整的 HTML 中提取浏览器中可见的纯文本内容
    :param html_content: 完整的 HTML 字符串
    :return: 干净的纯文本字符串
    """
    # 1. 把 HTML 字符串交给 BeautifulSoup 解析
    soup = BeautifulSoup(html_content, 'html.parser')

    # 2. 剔除浏览器里“看不见”的代码
    # 比如 JS 脚本 (script) 和 CSS 样式 (style)，这些不是正文
    for element in soup(["script", "style", "noscript"]):
        element.extract()  # 从 HTML 结构中彻底移除它们

    # 3. 提取纯文本
    # separator='\n'：让不同的段落、标题之间自动换行，不至于全挤在一堆
    # strip=True：自动去掉每行开头和结尾多余的空格和空行
    visible_text = soup.get_text(separator='\n', strip=True)

    return visible_text

def process_page_1(url):
    """
    网页一：
    1. 使用 Selenium 等待元素加载
    2. 提取链接 href
    3. 使用 requests 请求新链接
    4. 解析 HTML
    5. 提取 xcblog-v2ray-box 里面的所有 p 内容
    """

    # =========================
    # 第一步：使用 Selenium 打开网页
    # =========================
    driver = create_driver()

    try:
        driver.get(url)

        # 第一个网页里要等待的 a 标签
        css_selector = (
            "body > div.w3l-grids-block-5.w3l-grids-block-6.py-5 > div > div "
            "> div.col-md-9 > div > div:nth-child(1) > div "
            "> div.grids5-info.position-relative > a"
        )

        # 等待元素出现
        element = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, css_selector)
            )
        )

        # 获取链接
        href = element.get_attribute("href")

        print("提取到的链接：", href)

    except Exception as e:
        print("Selenium 提取链接失败：", e)
        return []

    finally:
        # 无论成功还是失败，都关闭浏览器
        driver.quit()

    # =========================
    # 第二步：判断 href 是否存在
    # =========================
    if not href:
        print("没有获取到 href 链接")
        return []

    # =========================
    # 第三步：使用 requests 请求新网页
    # =========================
    html = fetch_html_with_selenium(href)
    # print(11, html)

    if html is None:
        print("使用 requests 获取网页内容失败")
        return []

    # =========================
    # 第四步：使用 BeautifulSoup 解析 HTML
    # =========================
    soup = BeautifulSoup(html, "html.parser")

    # 你给的目标元素定位
    box_selector = (
        "body > section > div > div > div.col-md-9 > div > div.xcblog-v2ray-box"
    )

    # 先尝试完整 CSS 路径
    content_box = soup.select_one(box_selector)

    # 如果完整路径找不到，就用 class 名兜底
    if content_box is None:
        content_box = soup.select_one("div.xcblog-v2ray-box")

    # 如果还是找不到，说明页面结构变了或者内容没加载
    if content_box is None:
        print("没有找到目标元素：div.xcblog-v2ray-box")
        return []

    # =========================
    # 第五步：提取里面每一个 p 的内容
    # =========================
    
    # 1. 用一个列表来收集每一段解码后的文本（修复了字符串不能 append 的问题）
    paragraph_list = []  
    
    for p in content_box.find_all("p"):
        # 获取 p 标签里的文字（这里假设 p 标签里装的是一个网页链接）
        url = p.get_text().strip()
        
        if not url:
            continue  # 如果是空的就跳过
            
        # 2. 用 selenium 获取该链接的网页 HTML
        raw_html = fetch_html_with_selenium(url)
        if not raw_html:
            continue
            
        # 3. 提取网页中的可见纯文本
        clean_text = extract_visible_text(raw_html)

        # 打印结果（调试用）

        # 4. 去掉多余空格和换行
        # ⚠️ 注意：这里用 "".join() 而不是 " ".join()。
        # 因为如果它是 Base64 字符串，中间绝对不能有空格，否则解码会失败！
        clean_text = "".join(clean_text.split())

        if clean_text:
            # 5. 判断是否是 Base64 编码，并尝试解码
            decoded_text = clean_text  # 先默认它是普通文本
            
            try:
                # 尝试进行 Base64 解码
                decoded_bytes = base64.b64decode(clean_text)
                # 将解码后的字节转换为正常的 utf-8 字符串格式
                decoded_text = decoded_bytes.decode('utf-8')
                print("✅ 成功解码 Base64:", decoded_text[:50] + "...") # 只打印前50个字符防刷屏
            except Exception:
                # 如果解码报错，说明它不是 Base64 编码，或者格式不对，保持原样
                print("❌ 不是 Base64 编码或解码失败，保留原文本。")
                
            # 6. 将解码后的正常文本收集到列表中
            paragraph_list.append(decoded_text)

    # =========================
    # 第六步：拼接与最终编码
    # =========================
    
    # 7. 将所有的字符串都拼接在一起
    final_text = "".join(paragraph_list)
    # print("=== 拼接后的最终明文 ===")
    # print(final_text)
    
    # 8. 最后将得到的拼接字符串再进行 Base64 编码
    try:
        # base64.b64encode 需要传入 bytes（字节），所以要先 encode('utf-8')
        # 编码完成后，再用 decode('utf-8') 把它变回普通的字符串格式
        final_base64 = base64.b64encode(final_text.encode('utf-8')).decode('utf-8')
        
        # print("=== 最终 Base64 编码后的结果 ===")
        # print(final_base64)
        
        # 返回最终编码后的字符串
        return final_base64
        
    except Exception as e:
        print("最终 Base64 编码失败:", e)
        # 如果编码失败，退而求其次返回明文
        return final_text
    
def process_page_2(url):
    """网页二：使用 requests 获取 HTML，并按网页二的结构处理。"""
    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=15,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # 示例选择器：请根据网页二的实际 HTML 结构修改
    element = soup.select_one("article a")

    if element is None or not element.get("href"):
        raise ValueError("网页二中没有找到匹配的链接，请检查选择器。")

    # 将相对链接转换为绝对链接；response.url 是重定向后的地址
    return urljoin(response.url, element["href"])


def main():
    page_one_url = "https://v2raynode.github.io/free-nodes/"
    page_two_url = "https://github.com/free-nodes/v2rayfree"

    try:
        final_text = process_page_1(page_one_url)
        # print("网页一提取到的 href:", final_text)
        with open("scripts/v2.txt", "w", encoding="utf-8") as f:
            f.write(final_text)

    except Exception as exc:
        print("网页一处理失败:", exc)

    # try:
    #     href = process_page_2(page_two_url)
    #     print("网页二提取到的 href:", href)
    # except Exception as exc:
    #     print("网页二处理失败:", exc)


if __name__ == "__main__":
    main()