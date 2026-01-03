#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""打包核心文件到ZIP"""

import zipfile
import os

def create_core_zip():
    """创建核心文件ZIP包"""

    zip_filename = "wechat_assistant_core_files.zip"
    project_dir = os.path.dirname(os.path.abspath(__file__))

    # 核心文件列表
    core_files = [
        # 根目录
        "scanner_final_v2.py",
        "config.py",
        "config_tool.py",
        "feedback_tool.py",
        "CORE_FILES_README.md",

        # scripts目录
        "scripts/data_sources.py",
        "scripts/filters.py",
        "scripts/glm_scorer.py",
        "scripts/twitter_scorer.py",
        "scripts/twitter_hybrid.py",
        "scripts/twitter_grok.py",
    ]

    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in core_files:
            full_path = os.path.join(project_dir, file_path)
            if os.path.exists(full_path):
                zipf.write(full_path, file_path)
                print(f"[OK] Added: {file_path}")
            else:
                print(f"[ERROR] Not found: {file_path}")

    print()
    print(f"[OK] ZIP created: {zip_filename}")
    print(f"Location: {os.path.join(project_dir, zip_filename)}")
    print(f"Files: {len(core_files)}")

    # 显示文件大小
    zip_size = os.path.getsize(os.path.join(project_dir, zip_filename))
    print(f"Size: {zip_size / 1024:.2f} KB")

if __name__ == "__main__":
    create_core_zip()
