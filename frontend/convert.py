import re
import os

# 目标文件路径
file_path = 'src/utils/d3homeData.js'
output_path = 'src/utils/d3homeData.ts'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. 自动添加类型定义导入（假设你刚才创建了类型）
header = 'export type D3ChordData = [string, string[]];\n\n'

# 2. 正则替换：匹配 [数字, [内容]] 里的数字部分
# 寻找类似 [1, 或 [-1, 的结构，将其改为 ["1", 或 ["-1",
processed = re.sub(r'\[(-?\d+),', r'["\1",', content)

# 3. 给导出的变量加上类型注解
processed = re.sub(r'export const (\w+) =', r'export const \1: D3ChordData[] =', processed)

# 写入新文件
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(header + processed)

print(f"转换完成！已生成: {output_path}")
