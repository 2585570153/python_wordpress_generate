from publisher.base_publisher import BasePublisher

class JavaPublisher(BasePublisher):
    def __init__(self, price_int=None):
        super().__init__(project_type=1, parent_file_id=10357017, aliyun_file_id='67e797ad1756314029ab4aadbf95218acdd99ae1', price_int=price_int)