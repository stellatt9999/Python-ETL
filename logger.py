import os
import logging
import logging.handlers
from datetime import datetime, timedelta

# 日志配置
def setup_logger():
    """配置日志系统：控制台输出+文件轮转输出"""
    # 日志保存路径
    log_dir = os.path.join(os.path.dirname(__file__), 'logs')
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # 日志文件名（按日期）
    log_file = os.path.join(log_dir, f"edu_etl_{datetime.now().strftime('%Y%m%d')}.log")

    # 日志格式
    log_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 初始化logger
    logger = logging.getLogger('airflow.task')
    logger.setLevel(logging.DEBUG) # 根日志级别

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)  # 控制台只输出INFO及以上级别日志
    console_handler.setFormatter(log_format)

    # 文件轮转处理器
    file_handler = logging.handlers.RotatingFileHandler(
        log_file, 
        maxBytes=50*1024*1024,  #50MB
        backupCount=5, 
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)  # 文件输出DEBUG及以上级别日志
    file_handler.setFormatter(log_format)

    # 避免重复添加处理器
    if not logger.handlers:
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)
    return logger

