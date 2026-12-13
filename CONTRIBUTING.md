# 贡献指南 · 行星日报

## 反馈问题

提 issue 时请附：日报日期 / 栏目名、复现步骤、相关日志、期望行为。数据源失效是最常见的问题，请给出具体 URL 与发生时间。

## 提交 PR

1. Fork 后基于 `main` 建分支。
2. 新增或修改数据源时，同步更新 `backend/source_pages.py` / `backend/modules_config.py` 及 `tests/` 下对应测试。
3. 本地验证：在仓库根目录跑 `bash ci/sanity.sh`（Python 3.11+；包含编译、JSON、shell 语法与全部离线回归测试），CI 使用同一入口。只跑单个测试文件可用 `python3 -m unittest discover -s tests -p 'test_x.py'`。
4. PR 描述里写清改动的数据源、影响栏目与验证方式。

## 约定

- 不提交任何密钥、SMTP 凭据或个人数据目录产物（见 `.gitignore`）。
- 不把抓取时间冒充新闻发布时间；不可达来源要记日志并跳过。
- AI 生成内容需可本地降级，不能让页面空掉。
- 测试必须离线：不访问网络、不读写用户数据目录、不依赖真实当天日期（用 `patch` 固定时间）。
- 提交信息用简短的一句话，中英文均可。

