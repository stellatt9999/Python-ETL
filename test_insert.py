from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv
import subprocess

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

print("=== 测试数据插入功能 ===")

# 1. 清空表数据
print("1. 清空表数据...")
with engine.begin() as conn:
    conn.execute(text('DELETE FROM hourly_click_stats'))
    print("表数据已清空")

# 2. 检查表是否为空
import pandas as pd
df = pd.read_sql('SELECT COUNT(*) as count FROM hourly_click_stats', engine)
print(f"清空后表行数: {df.iloc[0]['count']}")

# 3. 重新运行ETL
print("2. 重新运行ETL流程...")
result = subprocess.run(['python', 'edu_etl.py'], capture_output=True, text=True)
print("ETL执行完成")

# 4. 检查插入结果
print("3. 检查插入结果...")
df = pd.read_sql('SELECT * FROM hourly_click_stats ORDER BY click_hour DESC', engine)
print(f"插入后表行数: {len(df)}")
print("插入的数据:")
print(df[['user_type', 'user_id', 'click_hour', 'click_count', 'load_date']])

if len(df) > 0:
    print("SUCCESS: 数据插入成功！")
else:
    print("FAILED: 数据插入失败！")