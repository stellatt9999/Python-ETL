import pandas as pd
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv

load_dotenv()

MYSQL_CONFIG = {
    'host': os.getenv('MYSQL_HOST'),
    'port': int(os.getenv('MYSQL_PORT', 3306)),
    'user': os.getenv('MYSQL_USER'),
    'password': os.getenv('MYSQL_PASSWORD'),
    'db': os.getenv('MYSQL_DB')
}

engine = create_engine(
    f'mysql+pymysql://{MYSQL_CONFIG["user"]}:{MYSQL_CONFIG["password"]}@{MYSQL_CONFIG["host"]}:{MYSQL_CONFIG["port"]}/{MYSQL_CONFIG["db"]}?charset=utf8mb4'
)

try:
    # 查询表中的数据
    df = pd.read_sql('SELECT * FROM hourly_click_stats ORDER BY click_hour DESC LIMIT 10', engine)
    print('MySQL表中的最新数据：')
    print(df)
    print(f'总行数: {len(df)}')
    
    if len(df) == 0:
        print('表中没有数据，可能是插入失败')
    else:
        print('数据已成功插入表中')
        
except Exception as e:
    print(f'查询失败: {e}')