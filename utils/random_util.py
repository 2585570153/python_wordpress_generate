import random
import string
from typing import List


class RandomCodeGenerator:
    """
    随机代码生成工具类
    可以生成类似'2k9b'这样的随机代码
    """

    @staticmethod
    def generate_single_code() -> str:
        """
        生成单个随机代码，格式为：数字+字母+数字+字母（如2k9b）

        Returns:
            str: 生成的随机代码
        """
        num_part = str(random.randint(1, 9))
        letter_part1 = random.choice(string.ascii_lowercase)
        num_part2 = str(random.randint(0, 9))
        letter_part2 = random.choice(string.ascii_lowercase)
        return f"{num_part}{letter_part1}{num_part2}{letter_part2}"

    @staticmethod
    def generate_multiple_codes(count: int = 10) -> List[str]:
        """
        生成多个随机代码

        Args:
            count (int): 要生成的代码数量，默认为10

        Returns:
            List[str]: 生成的随机代码列表
        """
        return [RandomCodeGenerator.generate_single_code() for _ in range(count)]

    @staticmethod
    def generate_custom_code(number_digits: int = 1,
                             letter_count: int = 1,
                             parts: int = 2) -> str:
        """
        生成自定义格式的随机代码

        Args:
            number_digits (int): 每个数字部分的位数，默认为1
            letter_count (int): 每个字母部分的字母数量，默认为1
            parts (int): 交替部分的数量（数字和字母算一个部分），默认为2
                        例如：parts=2 -> 数字+字母
                             parts=4 -> 数字+字母+数字+字母

        Returns:
            str: 生成的随机代码
        """
        code = []
        for i in range(parts):
            if i % 2 == 0:  # 数字部分
                min_num = 10 ** (number_digits - 1)
                max_num = (10 ** number_digits) - 1
                num = random.randint(min_num, max_num) if number_digits > 1 else random.randint(0, 9)
                code.append(str(num))
            else:  # 字母部分
                letters = ''.join(random.choice(string.ascii_lowercase) for _ in range(letter_count))
                code.append(letters)
        return ''.join(code)


# 提供模块级别的快捷函数
def generate_code() -> str:
    """快捷函数：生成单个随机代码"""
    return RandomCodeGenerator.generate_single_code()


def generate_codes(count: int) -> List[str]:
    """快捷函数：生成多个随机代码"""
    return RandomCodeGenerator.generate_multiple_codes(count)