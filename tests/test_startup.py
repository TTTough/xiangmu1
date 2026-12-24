"""演化回归：导入模块不应创建或补种默认演示库。"""
import subprocess
import sys
from pathlib import Path


def test_import_leaves_default_database_untouched(tmp_path):
    # 新解释器模拟 pytest 收集。即使旧代码执行初始化，也只会访问临时路径。
    database = tmp_path / "demo.db"
    subprocess.run(
        [
            sys.executable, "-c",
            "import sys, config; config.Config.DATABASE = sys.argv[1]; import app",
            str(database),
        ],
        cwd=Path(__file__).resolve().parents[1] / "src",
        check=True,
    )
    assert not database.exists()
