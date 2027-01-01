import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import base64
import os
from selenium.common.exceptions import TimeoutException

import time
from selenium.webdriver.chrome.options import Options
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup


def create_driver():
    """终极减负版：专门针对老电脑和复杂网页优化"""
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    # ================= 终极减负参数（让老电脑起飞） =================
    options.add_argument("--disable-extensions")             # 禁用所有扩展
    options.add_argument("--disable-background-networking")  # 禁用后台网络请求
    options.add_argument("--disable-sync")                   # 禁用账号同步
    options.add_argument("--mute-audio")                     # 静音（防止音频脚本卡死）
    options.add_argument("--disable-backgrounding-occluded-windows")
    options.add_argument("--disable-renderer-backgrounding") # 防止渲染器在后台被降速
    
    # 核心策略：只要网页骨架(DOM)出来了就行，绝不傻等图片和广告
    options.page_load_strategy = 'eager'

    # 彻底禁用图片加载，大幅降低 CPU 和内存占用
    prefs = {
        "profile.managed_default_content_settings.images": 2, 
        "profile.default_content_setting_values.notifications": 2 
    }
    options.add_experimental_option("prefs", prefs)
    # ================================================================

    driver = webdriver.Chrome(options=options)
    
    # ⚠️ 关键：把超时时间拉长到 60 秒！防止它 8 秒就报错放弃
    driver.set_page_load_timeout(60)
    driver.set_script_timeout(60)
    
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
    """终极防弹衣版：就算浏览器喊超时，也要把内容抢救回来"""
    driver = None

    try:
        driver = create_driver()

        try:
            # 尝试打开网页
            driver.get(url)
        except TimeoutException:
            # 【防弹衣生效】：如果报了 timeout 错误，不要慌，也不要 return None！
            # 因为设置了 eager 模式，我们要的文字大概率已经加载出来了。
            print("⚠️ 网页加载超时（渲染器卡住了），正在强行抢救已加载的内容...")
            pass  # 忽略超时错误，继续往下走
            
        except Exception as e:
            # 如果是浏览器直接崩溃闪退等严重错误，才返回 None
            print(f"❌ 浏览器发生严重崩溃: {e}")
            return None

        # 稍微等几秒，让 JS 再跑一会儿
        time.sleep(wait_seconds)

        # 强行获取当前已经渲染出来的网页源码
        return driver.page_source

    except Exception as e:
        print("彻底读取网页失败:", e)
        return None

    finally:
        if driver is not None:
            try:
                driver.quit()
            except:
                pass # 确保浏览器进程被彻底杀死
            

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
    3. 使用 requests/selenium 请求新链接
    4. 解析 HTML
    5. 提取 xcblog-v2ray-box 里面的所有 p 内容，并拼接返回明文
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
        return ""

    finally:
        # 无论成功还是失败，都关闭浏览器
        driver.quit()

    # =========================
    # 第二步：判断 href 是否存在
    # =========================
    if not href:
        print("没有获取到 href 链接")
        return ""

    # =========================
    # 第三步：获取新网页的 HTML
    # =========================
    html = fetch_html_with_selenium(href)

    if html is None:
        print("获取网页内容失败")
        return ""

    # =========================
    # 第四步：使用 BeautifulSoup 解析 HTML
    # =========================
    soup = BeautifulSoup(html, "html.parser")

    # 目标元素定位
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
        return ""

    # =========================
    # 第五步：提取里面每一个 p 的内容
    # =========================
    
    # 用一个列表来收集每一段提取到的纯文本
    paragraph_list = []  
    
    for p in content_box.find_all("p"):
        # 获取 p 标签里的文字（这里假设 p 标签里装的是一个网页链接）
        target_url = p.get_text().strip()
        
        if not target_url:
            continue  # 如果是空的就跳过
            
        # 用 selenium 获取该链接的网页 HTML
        raw_html = fetch_html_with_selenium(target_url)
        if not raw_html:
            continue
            
        # 提取网页中的可见纯文本（这个函数已经帮我们过滤了 JS/CSS 并保留了换行）
        clean_text = extract_visible_text(raw_html)

        # 只要文本不为空，就直接收集起来
        # ⚠️ 注意：这里不再做任何去空格或 Base64 解码的操作，保留原汁原味的明文
        if clean_text:
            paragraph_list.append(clean_text)

    # =========================
    # 第六步：拼接所有文本
    # =========================
    
    # 将所有的字符串都拼接在一起，中间用换行符隔开
    final_text = "\n".join(paragraph_list)
    
    # 直接返回正常的明文数据，不进行任何编码
    return final_text
    
def process_page_2(url):
    """网页二：使用 requests 获取 HTML，并按网页二的结构处理。"""
    
    # =========================
    # 1. 读取首页并提取 href
    # =========================
    html = fetch_html_with_requests(url)
    if html is None:
        print("网页二首页读取失败")
        return None

    soup = BeautifulSoup(html, "html.parser")

    css_selector = (
        "body > main > div.content-wrap > div > div.posts-row.ajaxpager > "
        ".posts:nth-child(3) > div.item-body.flex.xx.flex1.jsb > h2 > a"
    )

    element = soup.select_one(css_selector)
    
    # 备用选择器
    if element is None:
        fallback_selector = "div.posts-row.ajaxpager > *:nth-child(3) div.item-body h2 a"
        element = soup.select_one(fallback_selector)

    if element is None:
        print("没有找到目标元素，请检查选择器是否正确")
        return None

    href = element.get("href")

    # =========================
    # 2. 根据 href 读取详情页
    # =========================
    if href:
        print("网页二提取到的详情页链接：", href)
        
        detail_html = fetch_html_with_requests(href)
        if not detail_html:
            print("详情页读取失败")
            return None
            
        detail_soup = BeautifulSoup(detail_html, "html.parser")
        
        # =========================
        # 3. 定位 p 标签，提取 .txt 链接
        # =========================
        txt_url = None
        
        # 遍历所有的 p 标签
        for p in detail_soup.find_all("p"):
            text = p.get_text().strip()
            # 使用正则表达式精准提取 http/https 开头，.txt 结尾的链接
            # 这样就算 p 标签里有其他文字，也能把链接完美抠出来
            match = re.search(r'https?://[^\s<>"]+\.txt', text)
            if match:
                txt_url = match.group(0)
                break
                
        if not txt_url:
            print("⚠️ 没有在详情页的 p 标签中找到 .txt 文件的链接")
            return None
            
        print("✅ 提取到的 txt 文件链接：", txt_url)
        
        # =========================
        # 4. 读取 txt 文件里的全部内容
        # =========================
        try:
            # 直接用 requests 读取 txt 文件
            response = requests.get(txt_url, timeout=15)
            response.raise_for_status()
            response.encoding = 'utf-8' # 强制 utf-8 防止乱码
            
            raw_txt_content = response.text.strip()
            
            # 剔除所有空格和换行（如果是 Base64，中间绝对不能有空格）
            clean_txt_content = "".join(raw_txt_content.split())
            
            print("✅ 成功读取 txt 文件内容！")
            
            # =========================
            # 5. 判断并处理 Base64 编码
            # =========================
            final_content = clean_txt_content
            try:
                # 尝试 Base64 解码
                decoded_bytes = base64.b64decode(clean_txt_content)
                final_content = decoded_bytes.decode('utf-8')
                print("✅ txt 内容是 Base64 编码，已成功解码为明文节点。")
            except Exception:
                print("ℹ️ txt 内容不是 Base64 编码（或解码失败），保留原文本。")
                
            # 返回最终结果（这里返回的是解码后的明文）
            # 如果你需要像网页一那样，最后再整体 Base64 编码一次，可以取消下面两行的注释：
            # final_content = base64.b64encode(final_content.encode('utf-8')).decode('utf-8')
            
            return final_content
            
        except requests.exceptions.RequestException as e:
            print("❌ 读取 txt 文件失败:", e)
            return None

    else:
        print("找到了目标元素，但该元素没有 href 属性")
        return None

def main():
    page_one_url = "https://v2raynode.github.io/free-nodes/"
    page_two_url = "https://www.mibei77.com/category/jiedian"
    # page_3_url = 'https://www.mibei77.com/category/jiedian'
    
    final_text1 = ""
    final_text2 = ""

    # 处理网页一
    # try:
    #     result1 = process_page_1(page_one_url)

    #     if result1:
    #         final_text1 = str(result1).strip()
    #         print("✅ 网页一处理成功")
    #     else:
    #         print("⚠️ 网页一返回内容为空")

    # except Exception as exc:
    #     print("❌ 网页一处理失败:", exc)

    # 处理网页二
    try:
        result2 = process_page_2(page_two_url)

        if result2:
            final_text2 = str(result2).strip()
            print("✅ 网页二处理成功")
        else:
            print("⚠️ 网页二返回内容为空")

    except Exception as exc:
        print("❌ 网页二处理失败:", exc)

    # 拼接有效内容
    parts = []

    if final_text1:
        parts.append(final_text1)

    if final_text2:
        parts.append(final_text2)

    if not parts:
        print("⚠️ 没有获取到任何有效内容")
        final_base64 = ""

    else:
        # 中间一个回车
        combined = "\n".join(parts)

        # 如果你希望中间空一行，可以改成：
        # combined = "\n\n".join(parts)

        print("=== 拼接后的最终明文 ===")
        print(combined)

        # 最后统一进行 Base64 编码
        final_base64 = base64.b64encode(
            combined.encode("utf-8")
        ).decode("utf-8")

        print("=== 最终 Base64 编码结果 ===")
        print(final_base64)

        # 保存最终编码结果
        os.makedirs("scripts", exist_ok=True)

        with open("scripts/v2.txt", "w", encoding="utf-8", newline="\n") as f:
            f.write(final_base64)

        print("✅ 最终结果已保存到 scripts/v2.txt")

if __name__ == "__main__":
    main()