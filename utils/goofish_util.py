import hashlib
import http.client
import json
import time
import os
from dotenv import load_dotenv
import logging

# 加载环境变量
load_dotenv()

# 应用配置
appKey = os.getenv("GOO_FISH_KEY")
appSecret = os.getenv("GOO_FISH_SECRET")
domain = os.getenv("GOO_FISH_URL", "https://api.goofish.pro")


class XianYuAPI:
    def __init__(self, app_key=None, app_secret=None, domain_url=None):
        self.appKey = app_key or appKey
        self.appSecret = app_secret or appSecret
        self.domain = domain_url or domain

    def _request(self, url: str, data: dict):
        """内部请求方法"""
        # 将json对象转成json字符串
        body = json.dumps(data, separators=(",", ":"))

        # 时间戳秒
        timestamp = int(time.time())

        # 生成签名
        sign = self._gen_sign(body, timestamp)

        # 拼接地址
        full_url = f"{self.domain}{url}?appid={self.appKey}&timestamp={timestamp}&sign={sign}"

        # 设置请求头
        headers = {"Content-Type": "application/json"}

        # 请求接口
        conn = http.client.HTTPSConnection("api.goofish.pro")
        logging.info(f"请求接口: {full_url}")
        logging.info(f"请求体: {body}")
        logging.info(f"请求头: {headers}")
        conn.request("POST", full_url, body, headers)
        res = conn.getresponse()
        reps = res.read().decode("utf-8")

        return json.loads(reps)

    def _gen_sign(self, body_json: str, timestamp: int):
        """生成签名"""
        # 将请求报文进行md5
        m = hashlib.md5()
        m.update(body_json.encode("utf8"))
        body_md5 = m.hexdigest()

        # 拼接字符串生成签名
        s = f"{self.appKey},{body_md5},{timestamp},{self.appSecret}"

        m = hashlib.md5()
        m.update(s.encode("utf8"))
        sign = m.hexdigest()

        return sign

    def get_store_info(self, store_id):
        """查询闲鱼店铺信息
      Args:
          store_id: 店铺ID
      Returns:
          dict: 返回的店铺信息
      """
        payload = {
            "store_id": store_id
        }
        return self._request("/api/open/store/info", payload)

    def get_product_categories(self, parent_cat_id=None):
        """查询商品类目列表
      Args:
          parent_cat_id: 父类目ID，不传则获取一级类目
      Returns:
          dict: 返回的类目列表
      """
        payload = {}
        if parent_cat_id:
            payload["parent_cat_id"] = parent_cat_id
        return self._request("/api/open/product/category/list", payload)

    def get_category_attributes(self, channel_cat_id):
        """查询类目属性列表
      Args:
          channel_cat_id: 渠道类目ID
      Returns:
          dict: 返回的属性列表
      """
        payload = {
            "channel_cat_id": channel_cat_id
        }
        return self._request("/api/open/product/attribute/list", payload)

    def get_product_detail(self, product_id):
        """查询商品详情
      Args:
          product_id: 商品ID
      Returns:
          dict: 返回的商品详情
      """
        payload = {
            "product_id": product_id
        }
        return self._request("/api/open/product/detail", payload)

    def get_product_specs(self, channel_cat_id):
        """查询商品规格
      Args:
          channel_cat_id: 渠道类目ID
      Returns:
          dict: 返回的商品规格
      """
        payload = {
            "channel_cat_id": channel_cat_id
        }
        return self._request("/api/open/product/spec/list", payload)

    def create_product(self, payload):
        """创建商品
      Args:
          payload: 信息
      Returns:
          dict: 返回的创建结果
      """
        return self._request("/api/open/product/create", payload)

    def update_product(self, product_id, **kwargs):
        """更新商品信息
      Args:
          product_id: 商品ID
          **kwargs: 需要更新的商品参数
      Returns:
          dict: 返回的更新结果
      """
        payload = {
            "product_id": product_id,
            **kwargs
        }
        return self._request("/api/open/product/update", payload)

    def delete_product(self, product_id):
        """删除商品
      Args:
          product_id: 商品ID
      Returns:
          dict: 返回的删除结果
      """
        payload = {
            "product_id": product_id
        }
        return self._request("/api/open/product/delete", payload)

    def publish(self, product_id, user_name):
        """发布商品
      Args:
          product_id: 商品ID
      Returns:
          dict: 返回的发布结果
      """
        payload = {
            "product_id": product_id,
            "user_name": [user_name]
        }
        return self._request("/api/open/product/publish", payload)


# 使用示例
if __name__ == "__main__":

