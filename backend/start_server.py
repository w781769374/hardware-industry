#!/usr/bin/env python3
"""
启动脚本 - 初始化数据库并启动服务
"""
import sys
import os

# 确保当前目录在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import db_manager
from app.models.base import Base
from app.config import get_settings

def init_database():
    """初始化数据库（同步版本）"""
    import asyncio

    print("[初始化] 正在初始化数据库...")
    db_manager.initialize()

    async def _init():
        async with db_manager.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_init())
    print("[完成] 数据库初始化完成！")

def main():
    """主函数"""
    settings = get_settings()

    print(f"[启动] {settings.app_name} 服务...")
    print(f"[环境] {settings.environment}")
    print(f"[数据库] {settings.get_database_url()}")

    # 初始化数据库
    init_database()

    print(f"\n[服务] 即将启动...")
    print(f"[文档] http://{settings.host}:{settings.port}/docs")
    print(f"[健康] http://{settings.host}:{settings.port}/health\n")

    # 启动 uvicorn
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level="info"
    )

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[停止] 服务已停止")
    except Exception as e:
        print(f"\n[错误] 启动失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
