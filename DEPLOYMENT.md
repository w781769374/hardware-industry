# 部署指南

## 系统要求

- Docker 20.10+
- Docker Compose 2.0+
- 至少 4GB 内存
- 至少 20GB 磁盘空间

## 快速开始

### 1. 克隆项目

```bash
git clone <repository-url>
cd hardware-erp
```

### 2. 配置环境变量

```bash
# 复制生产环境配置模板
cp .env.prod.example .env.prod

# 编辑配置文件，修改必要的参数
nano .env.prod
```

### 3. 启动服务

```bash
# 使用生产环境配置启动
docker-compose -f docker-compose.prod.yml up -d

# 查看服务状态
docker-compose -f docker-compose.prod.yml ps

# 查看日志
docker-compose -f docker-compose.prod.yml logs -f
```

### 4. 数据库初始化

```bash
# 运行数据库迁移
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head

# 创建超级管理员（可选）
docker-compose -f docker-compose.prod.yml exec backend python -m app.scripts.create_admin
```

### 5. 访问应用

- 前端应用: http://your-domain.com
- API文档: http://your-domain.com/docs
- 健康检查: http://your-domain.com/health

## 开发环境

对于开发环境，使用默认的 docker-compose.yml:

```bash
# 启动开发环境
docker-compose up -d

# 查看日志
docker-compose logs -f backend
```

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| APP_NAME | 应用名称 | 五金进销存系统 |
| VERSION | 应用版本 | 1.0.0 |
| DEBUG | 调试模式 | false |
| SECRET_KEY | JWT密钥 | 必须修改 |
| DATABASE_URL | 数据库连接 | 自动生成 |
| BACKEND_PORT | 后端端口 | 8000 |
| FRONTEND_PORT | 前端端口 | 3000 |
| NGINX_PORT | Nginx端口 | 80 |
| REDIS_PORT | Redis端口 | 6379 |

### 端口映射

| 服务 | 容器端口 | 主机端口 | 说明 |
|------|----------|----------|------|
| PostgreSQL | 5432 | 5432 | 数据库 |
| Backend API | 8000 | 8000 | 后端API |
| Frontend | 3000 | 3000 | 前端应用 |
| Nginx | 80/443 | 80/443 | 反向代理 |
| Redis | 6379 | 6379 | 缓存 |

## 备份与恢复

### 数据库备份

```bash
# 创建备份
docker-compose -f docker-compose.prod.yml exec db pg_dump -U hardware_user hardware_erp > backup_$(date +%Y%m%d_%H%M%S).sql

# 恢复备份
docker-compose -f docker-compose.prod.yml exec -T db psql -U hardware_user -d hardware_erp < backup_file.sql
```

### 文件备份

```bash
# 备份上传的文件
tar -czf media_backup_$(date +%Y%m%d_%H%M%S).tar.gz ./backend/media/
```

## 监控与日志

### 查看日志

```bash
# 查看所有服务日志
docker-compose -f docker-compose.prod.yml logs -f

# 查看特定服务日志
docker-compose -f docker-compose.prod.yml logs -f backend
docker-compose -f docker-compose.prod.yml logs -f frontend
docker-compose -f docker-compose.prod.yml logs -f nginx
```

### 监控指标

- 应用健康检查: http://your-domain.com/health
- 数据库连接状态
- 系统资源使用情况

## 安全建议

1. **修改默认密码**: 立即修改所有默认密码
2. **启用HTTPS**: 配置SSL证书
3. **防火墙配置**: 只开放必要的端口
4. **定期备份**: 设置自动备份计划
5. **监控告警**: 配置系统监控和告警
6. **日志审计**: 定期检查系统日志

## 故障排查

### 常见问题

1. **数据库连接失败**
   - 检查数据库服务是否运行
   - 验证数据库连接参数
   - 查看数据库日志

2. **API无法访问**
   - 检查后端服务状态
   - 验证端口配置
   - 查看后端日志

3. **前端加载失败**
   - 检查前端服务状态
   - 验证Nginx配置
   - 查看前端日志

### 调试命令

```bash
# 查看服务状态
docker-compose -f docker-compose.prod.yml ps

# 查看服务日志
docker-compose -f docker-compose.prod.yml logs <service_name>

# 进入容器调试
docker-compose -f docker-compose.prod.yml exec <service_name> /bin/sh

# 检查网络连接
docker-compose -f docker-compose.prod.yml exec backend ping db
```

## 更新与维护

### 更新应用

```bash
# 拉取最新代码
git pull origin main

# 重新构建镜像
docker-compose -f docker-compose.prod.yml build

# 重启服务
docker-compose -f docker-compose.prod.yml up -d

# 运行数据库迁移
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

### 系统维护

```bash
# 清理未使用的镜像
docker image prune -f

# 清理未使用的卷
docker volume prune -f

# 查看系统资源
docker system df
```

## 支持

如有问题，请查看项目文档或提交Issue。