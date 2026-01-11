import logging
import sys
from typing import Optional

class LoggerConfig:
    """日志配置类"""

    @staticmethod
    def setup_logger(name: str = "emotional_writer", level: str = "INFO") -> logging.Logger:
        """
        设置并返回logger实例

        Args:
            name: logger名称
            level: 日志级别

        Returns:
            配置好的logger实例
        """
        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, level.upper()))

        # 避免重复处理器
        if not logger.handlers:
            # 控制台处理器
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(getattr(logging, level.upper()))

            # 文件处理器（可选）
            file_handler = logging.FileHandler("emotional_writer.log")
            file_handler.setLevel(logging.DEBUG)

            # 格式化器
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(formatter)
            file_handler.setFormatter(formatter)

            logger.addHandler(console_handler)
            logger.addHandler(file_handler)

        return logger

# 全局logger实例
logger = LoggerConfig.setup_logger()