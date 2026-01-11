import csv
import time
import random
import pyautogui
import os
import logging
import pygame
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# --- 文件路径配置 ---
VERIFY_IMAGE_PATH = r"D:\LeStoreDownload\studygo\人机验证.png"
ALERT_SOUND_PATH = r"D:\LeStoreDownload\studygo\芸风墨客 - 哈基米.mp3"

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 全局变量，用于跟踪 mixer 是否已初始化
mixer_initialized = False


def init_pygame_mixer():
    """初始化pygame的混音器，用于播放声音"""
    global mixer_initialized
    try:
        if not mixer_initialized:
            pygame.mixer.init()
            mixer_initialized = True
            logging.info("Pygame mixer 初始化成功")
        return True
    except pygame.error as e:
        logging.error(f"初始化声音播放模块失败: {e}")
        return False


def check_image_on_screen(image_path):
    """检查图像是否在屏幕上出现，返回布尔值 (不使用 confidence)"""
    try:
        if not os.path.exists(image_path):
            logging.warning(f"图像文件不存在: {image_path}")
            return False
        # 不使用 confidence 参数，依赖 pyautogui 的默认匹配方式
        location = pyautogui.locateOnScreen(image_path)
        return location is not None
    except Exception as e:
        logging.warning(f"检查图像 '{os.path.basename(image_path)}' 时出错: {e}")
        return False


def play_alert_sound():
    """播放提示音"""
    # 确保 mixer 已初始化
    if not init_pygame_mixer():
        logging.error("无法播放提示音：mixer 初始化失败")
        return

    logging.info("检测到'人机验证'提示，准备播放提示音...")
    try:
        # 检查声音文件是否存在
        if not os.path.exists(ALERT_SOUND_PATH):
            logging.error(f"声音文件不存在: {ALERT_SOUND_PATH}")
            return

        sound = pygame.mixer.Sound(ALERT_SOUND_PATH)
        sound.play()
        logging.info("提示音开始播放...")
        # 等待声音播放完毕
        pygame.time.wait(int(sound.get_length() * 1000))  # 转换为毫秒
        logging.info("提示音播放完毕。")
    except pygame.error as e:
        logging.error(f"播放提示音失败: {e}")
    except Exception as e:
        logging.error(f"播放提示音时发生未知错误: {e}")


def wait_for_manual_verification():
    """
    等待人工验证完成
    检测到验证后，会持续监控直到验证消失
    """
    print("检测到人机验证，请手动完成验证...")
    print("程序将等待您完成验证，完成后会自动继续...")

    # 播放提示音
    play_alert_sound()

    # 持续监控验证状态，直到验证消失
    max_wait_time = 300  # 最大等待时间5分钟
    check_interval = 5  # 每5秒检查一次
    start_time = time.time()

    while time.time() - start_time < max_wait_time:
        # 检查验证是否还存在
        is_verify_present = check_image_on_screen(VERIFY_IMAGE_PATH)

        if not is_verify_present:
            print("验证已完成，继续爬取...")
            # 等待一小段时间确保页面加载完成
            time.sleep(3)
            return True

        # 如果验证仍然存在，等待一段时间再检查
        print(f"等待验证完成... ({int(time.time() - start_time)}秒)")
        time.sleep(check_interval)

    print("等待验证超时，尝试继续爬取...")
    return False


def handle_verification():
    """
    处理验证的提示函数
    检测到人机验证后，等待用户手动完成
    """
    # 检查是否有人机验证
    is_verify_present = check_image_on_screen(VERIFY_IMAGE_PATH)

    if is_verify_present:
        return wait_for_manual_verification()

    return True  # 没有验证，直接继续


def extract_house_details(driver):
    """
    从详情页提取房屋详细信息
    """
    details = {}

    try:
        # 提取基本信息 - 使用您提供的HTML结构
        base_info_elements = driver.find_elements(By.CSS_SELECTOR, ".base .content ul li")
        for li in base_info_elements:
            try:
                label = li.find_element(By.CSS_SELECTOR, ".label").text.strip()
                # 获取整个li的文本，然后去掉label部分
                full_text = li.text.strip()
                value = full_text.replace(label, "").strip()
                details[label] = value
            except NoSuchElementException:
                continue
    except NoSuchElementException:
        pass

    try:
        # 提取交易信息
        transaction_elements = driver.find_elements(By.CSS_SELECTOR, ".transaction .content ul li")
        for li in transaction_elements:
            try:
                label = li.find_element(By.CSS_SELECTOR, ".label").text.strip()
                # 获取整个li的文本，然后去掉label部分
                full_text = li.text.strip()
                value = full_text.replace(label, "").strip()
                details[label] = value
            except NoSuchElementException:
                continue
    except NoSuchElementException:
        pass

    return details


# 设置Chrome浏览器选项
options = webdriver.ChromeOptions()
options.add_argument(
    '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36')
options.add_argument('--disable-blink-features=AutomationControlled')
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)

# 初始化浏览器驱动
driver = webdriver.Chrome(options=options)
driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
driver.maximize_window()  # 最大化窗口

# 检查必要的文件是否存在
missing_files = []
if not os.path.exists(VERIFY_IMAGE_PATH):
    missing_files.append(VERIFY_IMAGE_PATH)
if not os.path.exists(ALERT_SOUND_PATH):
    missing_files.append(ALERT_SOUND_PATH)

if missing_files:
    logging.error(f"缺少必要的文件，请确保以下文件存在: {', '.join(missing_files)}")
    exit(1)

# 预初始化 pygame mixer
init_pygame_mixer()

# 打开CSV文件
with open('二手房.csv', mode='a', encoding='utf-8', newline='') as f:
    # 定义表头 - 添加所有可能的字段
    fieldnames = [
        '标题', '小区', '区域', '总价', '单价',
        # 基本信息
        '房屋户型', '所在楼层', '建筑面积', '户型结构', '套内面积',
        '建筑类型', '房屋朝向', '建筑结构', '装修情况', '梯户比例',
        '供暖方式', '配备电梯', '楼层高度',
        # 交易信息
        '挂牌时间', '交易权属', '上次交易', '房屋用途', '房屋年限',
        '产权所属', '抵押信息', '房本备件',
        # 其他信息
        '详情页', '交通出行', '周边配套'
    ]
    csv_writer = csv.DictWriter(f, fieldnames=fieldnames)

    # 如果文件为空，写入表头
    if f.tell() == 0:
        csv_writer.writeheader()

    # 爬取页数
    for page in range(1, 23):
        print(f'正在爬取第{page}页列表...')

        # 获取列表页
        list_url = f'https://xa.lianjia.com/ershoufang/lianhu/pg{page}/'

        try:
            driver.get(list_url)

            # 等待页面加载
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".sellListContent"))
            )

            # 检测并处理人机验证
            handle_verification()

        except TimeoutException:
            # 如果超时，尝试处理验证
            print(f'第{page}页加载超时，尝试检测验证...')
            handle_verification()

            # 重新等待页面加载
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".sellListContent"))
                )
            except TimeoutException:
                print(f'第{page}页重新加载后仍然超时，跳过此页')
                continue

        # 获取所有房源的链接
        house_elements = driver.find_elements(By.CSS_SELECTOR, ".sellListContent li .title a")
        house_links = [elem.get_attribute('href') for elem in house_elements]

        print(f'第{page}页找到{len(house_links)}个房源')

        # 遍历每个房源的详情页
        for i, href in enumerate(house_links):
            print(f'正在爬取第{page}页第{i + 1}个房源详情...')

            try:
                # 在新标签页中打开详情页
                driver.execute_script("window.open('');")
                driver.switch_to.window(driver.window_handles[1])
                driver.get(href)

                # 等待详情页加载
                try:
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".overview"))
                    )
                except TimeoutException:
                    # 如果超时，尝试处理验证
                    print(f'详情页加载超时，尝试检测验证...')
                    handle_verification()

                    # 重新等待页面加载
                    try:
                        WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, ".overview"))
                        )
                    except TimeoutException:
                        print(f'详情页重新加载后仍然超时，跳过此房源')
                        driver.close()
                        driver.switch_to.window(driver.window_handles[0])
                        continue

                # 检测并处理人机验证
                handle_verification()

                # 从详情页提取所有信息

                # 标题
                try:
                    title = driver.find_element(By.CSS_SELECTOR, ".title .main").text
                except NoSuchElementException:
                    title = '未知'

                # 小区和区域信息
                try:
                    community = driver.find_element(By.CSS_SELECTOR, ".communityName .info").text
                except NoSuchElementException:
                    community = '未知'

                try:
                    area_elements = driver.find_elements(By.CSS_SELECTOR, ".areaName .info a")
                    area = ' '.join([elem.text for elem in area_elements])
                except NoSuchElementException:
                    area = '未知'

                # 总价和单价
                try:
                    total_price = driver.find_element(By.CSS_SELECTOR, ".total").text
                except NoSuchElementException:
                    total_price = '未知'

                try:
                    unit_price = driver.find_element(By.CSS_SELECTOR, ".unitPriceValue").text
                except NoSuchElementException:
                    unit_price = '未知'

                # 提取房屋详细信息
                house_details = extract_house_details(driver)

                # 交通出行信息
                transport_info = '未知'
                try:
                    # 尝试多种选择器定位交通出行信息
                    transport_selectors = [
                        '//div[@class="baseattribute clear"][div[@class="name" and contains(text(), "交通出行")]]/div[@class="content"]',
                        '//div[contains(text(), "交通出行")]/following-sibling::div',
                        '//div[contains(@class, "transport")]'
                    ]

                    for selector in transport_selectors:
                        try:
                            transport_element = driver.find_element(By.XPATH, selector)
                            if transport_element.text.strip():
                                transport_info = transport_element.text.strip()
                                break
                        except NoSuchElementException:
                            continue
                except Exception:
                    transport_info = '未知'

                # 周边配套信息
                surrounding_info = '未知'
                try:
                    # 尝试多种选择器定位周边配套信息
                    surrounding_selectors = [
                        '//div[@class="baseattribute clear"][div[@class="name" and contains(text(), "周边配套")]]/div[@class="content"]',
                        '//div[contains(text(), "周边配套")]/following-sibling::div',
                        '//div[contains(@class, "surrounding")]'
                    ]

                    for selector in surrounding_selectors:
                        try:
                            surrounding_element = driver.find_element(By.XPATH, selector)
                            if surrounding_element.text.strip():
                                surrounding_info = surrounding_element.text.strip()
                                break
                        except NoSuchElementException:
                            continue
                except Exception:
                    surrounding_info = '未知'

                # 构建数据字典 - 包含所有可能的字段
                house_data = {
                    '标题': title,
                    '小区': community,
                    '区域': area,
                    '总价': total_price,
                    '单价': unit_price,
                    # 基本信息
                    '房屋户型': house_details.get('房屋户型', '未知'),
                    '所在楼层': house_details.get('所在楼层', '未知'),
                    '建筑面积': house_details.get('建筑面积', '未知'),
                    '户型结构': house_details.get('户型结构', '未知'),
                    '套内面积': house_details.get('套内面积', '未知'),
                    '建筑类型': house_details.get('建筑类型', '未知'),
                    '房屋朝向': house_details.get('房屋朝向', '未知'),
                    '建筑结构': house_details.get('建筑结构', '未知'),
                    '装修情况': house_details.get('装修情况', '未知'),
                    '梯户比例': house_details.get('梯户比例', '未知'),
                    '供暖方式': house_details.get('供暖方式', '未知'),
                    '配备电梯': house_details.get('配备电梯', '未知'),
                    '楼层高度': house_details.get('楼层高度', '未知'),
                    # 交易信息
                    '挂牌时间': house_details.get('挂牌时间', '未知'),
                    '交易权属': house_details.get('交易权属', '未知'),
                    '上次交易': house_details.get('上次交易', '未知'),
                    '房屋用途': house_details.get('房屋用途', '未知'),
                    '房屋年限': house_details.get('房屋年限', '未知'),
                    '产权所属': house_details.get('产权所属', '未知'),
                    '抵押信息': house_details.get('抵押信息', '未知'),
                    '房本备件': house_details.get('房本备件', '未知'),
                    # 其他信息
                    '详情页': href,
                    '交通出行': transport_info,
                    '周边配套': surrounding_info
                }

                # 写入CSV
                csv_writer.writerow(house_data)
                print(f'成功爬取: {title}')

                # 关闭当前标签页，切换回列表页
                driver.close()
                driver.switch_to.window(driver.window_handles[0])

                # 随机延时，避免请求过快
                time.sleep(random.uniform(3, 8))

            except Exception as e:
                print(f'处理详情页时发生错误: {href}, 错误: {e}')
                # 确保关闭当前标签页并切换回列表页
                try:
                    driver.close()
                    driver.switch_to.window(driver.window_handles[0])
                except:
                    # 如果出错，重新打开浏览器
                    print("浏览器会话异常，重新初始化...")
                    driver.quit()
                    driver = webdriver.Chrome(options=options)
                    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                    driver.maximize_window()
                    # 重新初始化 pygame mixer
                    init_pygame_mixer()
                    # 重新打开当前列表页
                    driver.get(list_url)
                    try:
                        WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, ".sellListContent"))
                        )
                    except TimeoutException:
                        print("重新初始化后列表页加载失败，跳过此页")
                        break
                continue

        # 翻页前等待
        if page < 100:
            # 预检查下一页
            next_page_url = f'https://xa.lianjia.com/ershoufang/lianhu/pg{page + 1}/'
            driver.get(next_page_url)

            # 检测并处理人机验证
            handle_verification()

            # 回到当前页继续爬取
            driver.get(list_url)

# 关闭浏览器
driver.quit()
print('所有数据爬取完成！')