import os

# ================= 配置 =================
# 忽略的文件夹 (防止输出太长)
# IGNORE_DIRS = {
#     '.git', '__pycache__', '.idea', '.vscode', 
#     'logs', 'checkpoints', 'output', 'wandb'
# }
IGNORE_DIRS = {
    '.git', '__pycache__', '.idea', '.vscode', 
    'output', 'wandb'
}
# 忽略的文件后缀
IGNORE_EXTS = {'.pyc', '.pth', '.jpg', '.png', '.pkl'}
# 扫描深度 (避免遍历太深的数据集子目录)
MAX_DEPTH = 4 

OUTPUT_FILE = "project_structure.txt"
# =======================================

def generate_tree(startpath):
    print(f"🚀 Scanning project structure from: {startpath}")
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(f"Project Root: {startpath}\n")
        f.write("="*50 + "\n")
        
        for root, dirs, files in os.walk(startpath):
            # 1. 计算当前深度
            depth = root[len(startpath):].count(os.sep)
            if depth >= MAX_DEPTH:
                # 清空dirs列表，阻止os.walk继续深入
                del dirs[:]
                continue
                
            # 2. 过滤忽略的文件夹
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
            
            # 3. 打印当前文件夹
            indent = '    ' * depth
            folder_name = os.path.basename(root)
            if depth == 0: folder_name = "." # 根目录显示为 .
            
            line = f"{indent}📂 {folder_name}/"
            print(line)
            f.write(line + "\n")
            
            # 4. 打印文件
            subindent = '    ' * (depth + 1)
            for file in sorted(files):
                if any(file.endswith(ext) for ext in IGNORE_EXTS):
                    continue
                
                f.write(f"{subindent}📄 {file}\n")

    print(f"\n✅ Structure saved to: {OUTPUT_FILE}")
    print("👉 Please upload this file to the chat.")

if __name__ == "__main__":
    # 获取当前脚本所在的目录作为起始点
    current_path = os.getcwd()
    generate_tree(current_path)