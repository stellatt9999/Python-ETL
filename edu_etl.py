import os
import pandas as pd
import pymysql
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")
from logger import setup_logger

# 初始化日志
logger = setup_logger()

# 加载环境变量
load_dotenv()

# 数据库连接配置
MYSQL_CONFIG = {
    'host': os.getenv('MYSQL_HOST'),
    'port': int(os.getenv('MYSQL_PORT', 3306)),
    'user': os.getenv('MYSQL_USER'),
    'password': os.getenv('MYSQL_PASSWORD'),
    'db': os.getenv('MYSQL_DB')
}

# CSV文件路径
CSV_PATH = os.getenv('CSV_FILE_PATH')
print(f"CSV文件路径: {CSV_PATH}")
current_path = os.getcwd()
print(f"当前工作路径: {current_path}")
# CSV_FILE_NAME = os.getenv('CSV_FILE_NAME')

# 数据清洗配置
VALID_USER_TYPES = os.getenv('VALID_USER_TYPES').split(',')
MIN_CLICK_TIME = pd.to_datetime(os.getenv('MIN_CLICK_TIME'))

class EduBehaviorETL:
    def __init__(self):
        # 创建数据库引擎
        #print(f"mysql+pymysql://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}/{MYSQL_CONFIG['db']}?charset=utf8mb4")
        self.engine = create_engine(
            f"mysql+pymysql://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}/{MYSQL_CONFIG['db']}?charset=utf8mb4"
        )
        # self.conn = self.engine.connect()
        logger.info(f"数据库连接已创建: {MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}/{MYSQL_CONFIG['db']}")

    def read_csv_data(self):
        """读取CSV文件数据"""
        try:
            df = pd.read_csv(
                CSV_PATH, 
                parse_dates=['click_time'],
                dtype={'user_id': str, 'user_type': str, 'click_url': str, 'device': str}
            )
            print(f"\n原始数据行数： {len(df)}")
            return df
        except Exception as e:
            print(f"读取CSV文件失败: {e}")
            raise

    def clean_data(self, df):
        """数据清洗"""
        initial_count = len(df)

        # 过滤空值行
        df = df.dropna(subset=['user_type', 'click_time'])
        
        # 过滤无效用户类型
        df = df[df['user_type'].isin(VALID_USER_TYPES)]
        
        # 过滤点击时间早于指定时间的数据
        df = df[df['click_time'] >= MIN_CLICK_TIME]

        # 过滤无效点击URL(空或非http开头)
        df = df[df['click_url'].str.startswith(('http://', 'https://'), na=False)]
        
        # 补全用户ID(缺失时按规则生成：用户类型+时间戳+随机数)
        df['user_id'] = df['user_id'].fillna(
            df['user_type'] + '_' +
            # df['click_time'].dt.strftime('%Y%m%d%H%M%S') + '_' +
            df.index.map(lambda x: str(x).zfill(3))  # lambda创建匿名函数 lambda 参数列表: 表达式
        )

        cleaned_count = len(df)
        # print(f"清洗后数据行数：{cleaned_count}， 清洗掉的行数： {initial_count - cleaned_count}")
        logger.info(f"清洗后数据行数：{cleaned_count}， 清洗掉的行数： {initial_count - cleaned_count}")

        # print(f"清洗后数据预览： \n{df}")
        logger.info(f"清洗后数据预览： \n{df}")
        #cleandata = df[['user_type', 'user_id', 'click_time', 'click_url', 'device']].values.tolist()
        #for item in cleandata[:8]:
        #    print(f"清洗后数据预览: {item}\n")

        return df
    
    def transform_data(self, df):
        """数据转换：按小时聚合点击量"""
        # 示例：添加一个新列，表示点击时间的日期部分
        df['click_date'] = df['click_time'].dt.date
        # 1.提取小时维度（YYYY-MM-DD HH:00:00）
        df['click_hour'] = df['click_time'].dt.floor('H')

        #2.按用户类型、用户ID、小时聚合
        # agg_df = df.groupby(['user_type', 'user_id', 'click_hour']).size().reset_index(name='click_count')
        agg_df = df.groupby(['user_type', 'user_id', 'click_hour']).agg(click_count=('click_time', 'count')).reset_index()
        
        #3.添加加载日期
        agg_df['load_date'] = datetime.now().date()

        tranform_count = len(agg_df)
        # print(f"\n转换后数据行数： {tranform_count}， 转换掉的行数： {len(df) - tranform_count}")
        # print(f"转换后数据预览： \n{agg_df.head()}")
        logger.info(f"转换后数据行数： {tranform_count}， 转换掉的行数： {len(df) - tranform_count}")
        logger.info(f"转换后数据预览： \n{agg_df.head()}")
        return agg_df

    def write_to_mysql(self, df):
        """将清洗后的数据加载到MySQL数据库"""
        try:
            # 使用to_sql写入，存在则更新（基于唯一索引）
            
            # 不支持唯一键，会报错
            # df.to_sql(
            #     name='hourly_click_stats', 
            #     con=self.engine, 
            #     if_exists='append', 
            #     index=False,
            #     chunksize=1000,
            #     method='multi'
            # )
            
            # 支持唯一键：处理重复数据（可选，通过ON DUPLICATE KEY UPDATE更新）
            with self.engine.begin() as conn:
                conn.execute(text("""
                    INSERT INTO hourly_click_stats (user_type, user_id, click_hour, click_count, load_date)
                    VALUES (:user_type, :user_id, :click_hour, :click_count, :load_date)
                    ON DUPLICATE KEY UPDATE
                    click_count = click_count + VALUES(click_count),
                    load_date = VALUES(load_date)
                """), df.to_dict(orient='records'))

            # print(f"成功写入MySQL，写入行数： {len(df)}")
            logger.info(f"成功写入MySQL，写入行数： {len(df)}")
        except Exception as e:
            # print(f"写入MySQL失败: {e}")
            logger.error(f"写入MySQL失败: {e}")
            raise

    def run_etl(self):
        """执行完整ETL流程"""
        # print(f"开始执行ETL流程: {datetime.now()}")
        logger.info(f"开始执行ETL流程: {datetime.now()}")
        # 1.读取数据
        raw_df = self.read_csv_data()

        # 2.清洗数据
        clean_df = self.clean_data(raw_df)

        # 3.转换数据
        transform_df = self.transform_data(clean_df)

        # 4.加载数据到MySQL
        if len(transform_df) > 0:
            self.write_to_mysql(transform_df)
        else:
            print("无有效数据可写入MySQL")
        
        # print(f"ETL流程完成: {datetime.now()}")
        logger.info(f"ETL流程完成: {datetime.now()}")

if __name__ == "__main__":
    etl = EduBehaviorETL()
    etl.run_etl()