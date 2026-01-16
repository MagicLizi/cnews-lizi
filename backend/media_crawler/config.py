# 声明：本代码仅供学习和研究目的使用。使用者应遵守以下原则：
# 1. 不得用于任何商业用途。
# 2. 使用时应遵守目标平台的使用条款和robots.txt规则。
# 3. 不得进行大规模爬取或对平台造成运营干扰。
# 4. 应合理控制请求频率，避免给目标平台带来不必要的负担。
# 5. 不得用于任何非法或不当的用途。
#
# 详细许可条款请参阅项目根目录下的LICENSE文件。
# 使用本代码即表示您同意遵守上述原则和LICENSE中的所有条款。

"""
MindSpider 简化配置文件
为 CNews 项目适配的配置
"""

# 是否启用子评论爬取
ENABLE_GET_SUB_COMMENTS = True

# 最大爬取笔记数量
CRAWLER_MAX_NOTES_COUNT = 100

# 爬取间隔（秒）
CRAWL_INTERVAL = 1.5

# 请求超时时间（秒）
REQUEST_TIMEOUT = 60

# 是否启用代理
ENABLE_IP_PROXY = False

# 代理配置（当 ENABLE_IP_PROXY 为 True 时使用）
IP_PROXY_PROVIDER = None  # 代理提供商

# 是否保存媒体文件
SAVE_MEDIA = False

# 浏览器相关配置
HEADLESS = True  # 是否无头模式
USER_DATA_DIR = None  # 用户数据目录
