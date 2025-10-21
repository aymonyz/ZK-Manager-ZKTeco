from zk import ZK
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ZKDevice:
    def __init__(self, ip, port=4370, timeout=30):
        self.ip = ip
        self.port = port
        self.timeout = timeout
        self.zk = None
        
    def __enter__(self):
        self.connect()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
        
    def connect(self):
        try:
            self.zk = ZK(self.ip, port=self.port, timeout=self.timeout)
            conn = self.zk.connect()
            conn.disable_device()
            logger.info(f"Connected to device at {self.ip}")
            return conn
        except Exception as e:
            logger.error(f"Connection failed: {str(e)}")
            raise
            
    def disconnect(self):
        if self.zk and self.zk.helper.test_ping():
            self.zk.enable_device()
            self.zk.disconnect()
            logger.info("Device disconnected")